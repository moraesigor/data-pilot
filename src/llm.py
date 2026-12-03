import json
import os

import requests

from src import metrics


ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
INSTRUCOES = (
    "Você é o assistente do painel Data Pilot. Responda em português do Brasil. "
    "Para perguntas sobre os dados, escolha e chame as ferramentas necessárias. "
    "As ferramentas já usam a categoria ativa. Se pedirem outra categoria, "
    "peça para alterar o filtro e perguntar novamente. "
    "Depois da chamada, explique em até duas frases o que a métrica mede. "
    "O painel exibirá os resultados exatos abaixo da explicação. "
    "Na explicação, evite citar números, repetir resultados ou fazer cálculos. "
    "Se nenhuma ferramenta cobrir a pergunta, explique quais métricas estão disponíveis."
)

METRICAS = {
    "receita_total": ("Receita total", "Soma da receita dos pedidos concluídos.", metrics.receita_total, metrics.em_reais),
    "total_pedidos": ("Pedidos concluídos", "Quantidade de pedidos concluídos distintos.", metrics.total_pedidos, str),
    "ticket_medio": ("Ticket médio", "Receita total dividida pelo número de pedidos concluídos.", metrics.ticket_medio, metrics.em_reais),
    "clientes_unicos": ("Clientes únicos", "Quantidade de clientes distintos com pedidos concluídos.", metrics.clientes_unicos, str),
    "taxa_cancelamento": ("Taxa de cancelamento", "Pedidos cancelados divididos pelo total de pedidos válidos.", metrics.taxa_cancelamento, lambda valor: f"{metrics.formatar_numero(valor)}%"),
    "receita_media_cliente": ("Receita média por cliente", "Receita total dividida pelo número de clientes distintos nos pedidos concluídos.", metrics.receita_media_cliente, metrics.em_reais),
}


def descrever_ferramenta(nome, descricao, propriedades=None):
    return {
        "type": "function",
        "function": {
            "name": nome,
            "description": descricao,
            "parameters": {
                "type": "object",
                "properties": propriedades or {},
                "additionalProperties": False,
            },
        },
    }


FERRAMENTAS = [
    descrever_ferramenta(nome, descricao) for nome, (_, descricao, _, _) in METRICAS.items()
]
FERRAMENTAS.append(
    descrever_ferramenta(
        "top_cidades",
        "Ranking de cidades por receita de pedidos concluídos. O padrão é cinco cidades.",
        {"limite": {"type": "integer", "minimum": 1, "maximum": 10}},
    )
)


def executar_ferramenta(nome, argumentos, vendas):
    if not isinstance(argumentos, dict):
        raise ValueError("Os parâmetros devem ser um objeto JSON.")

    if nome in METRICAS and not argumentos:
        titulo, _, calcular, formatar = METRICAS[nome]
        return {"metrica": titulo, "valor": formatar(calcular(vendas))}

    if nome == "top_cidades" and set(argumentos) <= {"limite"}:
        limite = argumentos.get("limite", 5)
        if type(limite) is int and 1 <= limite <= 10:
            ranking = metrics.top_cidades(vendas, limite)
            return {
                "metrica": "Cidades por receita",
                "itens": [
                    {"cidade": linha.cidade, "receita": metrics.em_reais(linha.receita)}
                    for linha in ranking.itertuples(index=False)
                ],
            }

    raise ValueError("Ferramenta ou parâmetros inválidos.")


def responder(pergunta, vendas, categoria, historico):
    chave = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not chave:
        raise RuntimeError("Preencha OPENROUTER_API_KEY no arquivo .env.")

    modelo = os.getenv("OPENROUTER_MODEL", "").strip() or "openrouter/free"
    mensagens = [
        {"role": "system", "content": f"{INSTRUCOES}\nCategoria ativa: {categoria}."},
        *historico[-8:],
        {"role": "user", "content": pergunta},
    ]
    resultados = []

    for _ in range(4):
        try:
            resposta = requests.post(
                ENDPOINT,
                headers={"Authorization": f"Bearer {chave}", "X-Title": "Data Pilot"},
                json={
                    "model": modelo,
                    "messages": mensagens,
                    "tools": FERRAMENTAS,
                    "tool_choice": "auto",
                    "provider": {"require_parameters": True},
                },
                timeout=45,
            )
            resposta.raise_for_status()
            corpo = resposta.json()
            mensagem = corpo["choices"][0]["message"]
        except requests.HTTPError as erro:
            status = erro.response.status_code
            if status in (401, 403):
                raise RuntimeError("Confira a chave do OpenRouter no .env.") from erro
            if status == 429:
                raise RuntimeError("O modelo está com limite de uso. Tente novamente em instantes.") from erro
            if resultados:
                return "Resultados calculados para a categoria ativa.", resultados
            raise RuntimeError(f"O OpenRouter retornou um erro ({status}). Tente novamente.") from erro
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as erro:
            if resultados:
                return "Resultados calculados para a categoria ativa.", resultados
            raise RuntimeError("A resposta do OpenRouter não chegou completa. Tente novamente.") from erro

        chamadas = mensagem.get("tool_calls") or []
        if not chamadas:
            explicacao = (mensagem.get("content") or "").strip()
            if resultados and (not explicacao or any(c.isdigit() for c in explicacao)):
                explicacao = "Resultados calculados para a categoria ativa."
            if not resultados and (not explicacao or any(c.isdigit() for c in explicacao)):
                explicacao = "Não consegui calcular essa consulta. Tente perguntar por uma métrica do painel."
            return explicacao, resultados

        resolvido = corpo.get("model", "")
        if modelo == "openrouter/free" and resolvido.endswith(":free"):
            modelo = resolvido

        mensagens.append({
            chave: mensagem[chave]
            for chave in ("role", "content", "tool_calls", "reasoning_details")
            if chave in mensagem
        })
        for chamada in chamadas:
            funcao = chamada["function"]
            try:
                argumentos = json.loads(funcao.get("arguments") or "{}")
                resultado = executar_ferramenta(funcao["name"], argumentos, vendas)
                if resultado not in resultados:
                    resultados.append(resultado)
            except (ValueError, KeyError, TypeError) as erro:
                resultado = {"erro": str(erro)}
            mensagens.append({
                "role": "tool",
                "tool_call_id": chamada["id"],
                "content": json.dumps(resultado, ensure_ascii=False),
            })

    return "Consulte os resultados calculados abaixo." if resultados else "Tente uma pergunta mais específica.", resultados
