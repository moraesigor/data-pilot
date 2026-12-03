import os
from pathlib import Path
import sys

import plotly.express as px
import streamlit as st
from dotenv import load_dotenv


RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from src import llm, metrics
from src.preprocess import ARQUIVO_LIMPO, ler_vendas


load_dotenv(RAIZ / ".env")
st.set_page_config(page_title="Data Pilot", layout="wide")
AZUL = "#156F82"
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


@st.cache_data
def carregar_vendas(versao):
    return ler_vendas()


def mostrar_painel(vendas):
    st.header("Painel de vendas")
    if vendas.empty:
        st.info("Não há vendas para exibir neste recorte.")
        return

    cards = st.columns(3)
    cards[0].metric("Receita total", metrics.em_reais(metrics.receita_total(vendas)))
    cards[1].metric("Pedidos concluídos", metrics.total_pedidos(vendas))
    cards[2].metric("Ticket médio", metrics.em_reais(metrics.ticket_medio(vendas)))

    cards = st.columns(3)
    cards[0].metric("Clientes únicos", metrics.clientes_unicos(vendas))
    cards[1].metric("Receita média por cliente", metrics.em_reais(metrics.receita_media_cliente(vendas)))
    taxa = metrics.formatar_numero(metrics.taxa_cancelamento(vendas))
    cards[2].metric("Taxa de cancelamento", f"{taxa}%")

    mensal = metrics.receita_mensal(vendas)
    mensal["periodo"] = mensal["mes"].apply(lambda data: f"{MESES[data.month - 1]}/{data.year}")
    mensal["valor"] = mensal["receita"].apply(metrics.em_reais)
    grafico = px.bar(
        mensal, x="periodo", y="receita", custom_data=["valor"],
        labels={"periodo": "Mês", "receita": "Receita (R$)"},
        color_discrete_sequence=[AZUL],
    )
    grafico.update_traces(hovertemplate="%{x}<br>%{customdata[0]}<extra></extra>")
    grafico.update_layout(height=320, margin=dict(l=12, r=20, t=12, b=12))
    st.subheader("Receita por mês")
    st.plotly_chart(grafico, width="stretch", config={"displayModeBar": False})

    cidades = metrics.top_cidades(vendas)
    if cidades.empty:
        st.info("Nenhum pedido concluído para montar o ranking de cidades.")
        return
    cidades["valor"] = cidades["receita"].apply(metrics.em_reais)
    grafico = px.bar(
        cidades, x="receita", y="cidade", orientation="h", custom_data=["valor"],
        labels={"cidade": "Cidade", "receita": "Receita (R$)"},
        color_discrete_sequence=[AZUL],
    )
    grafico.update_yaxes(autorange="reversed")
    grafico.update_traces(hovertemplate="%{y}<br>%{customdata[0]}<extra></extra>")
    grafico.update_layout(height=280, margin=dict(l=12, r=20, t=12, b=12))
    st.subheader("Top 5 cidades por receita")
    st.plotly_chart(grafico, width="stretch", config={"displayModeBar": False})


def mostrar_resultados(resultados):
    for resultado in resultados:
        if "valor" in resultado:
            st.write(f"**{resultado['metrica']}** · {resultado['valor']}")
        else:
            st.write(f"**{resultado['metrica']}**")
            if not resultado["itens"]:
                st.write("Nenhum pedido concluído para este filtro.")
            for item in resultado["itens"]:
                st.write(f"{item['cidade']} · {item['receita']}")


def mostrar_conversa(vendas, categoria):
    st.header("Conversa com os dados")
    st.caption(f"Categoria ativa: {categoria}")
    if not os.getenv("OPENROUTER_API_KEY", "").strip():
        st.info("Configure OPENROUTER_API_KEY no arquivo .env para ativar o chat.")
        return

    conversas = st.session_state.setdefault("conversas", {})
    conversa = conversas.setdefault(categoria, [])
    if not conversa:
        st.markdown("Experimente perguntar **Qual é a receita média por cliente?**")

    for pergunta, texto, resultados in conversa:
        with st.chat_message("user"):
            st.write(pergunta)
        with st.chat_message("assistant"):
            st.markdown(texto)
            mostrar_resultados(resultados)

    pergunta = st.chat_input("Faça uma pergunta sobre as vendas")
    if not pergunta or not pergunta.strip():
        return
    pergunta = pergunta.strip()

    with st.chat_message("user"):
        st.write(pergunta)
    with st.chat_message("assistant"):
        historico = []
        for anterior, resposta, resultados in conversa:
            historico.append({"role": "user", "content": anterior})
            historico.append({"role": "assistant", "content": f"{resposta}\n{resultados}"})
        try:
            with st.spinner("Consultando as vendas..."):
                texto, resultados = llm.responder(pergunta, vendas, categoria, historico)
        except RuntimeError as erro:
            st.warning(str(erro))
            return
        st.markdown(texto)
        mostrar_resultados(resultados)
    conversa.append((pergunta, texto, resultados))


versao = ARQUIVO_LIMPO.stat().st_mtime_ns if ARQUIVO_LIMPO.exists() else None
vendas = carregar_vendas(versao)

st.sidebar.title("Data Pilot")
pagina = st.sidebar.radio("Menu", ["Painel", "Conversa"])
categorias = sorted(vendas["categoria"].dropna().unique())
categoria = st.sidebar.selectbox(
    "Categoria", [None, *categorias], format_func=lambda item: item or "Todas as categorias",
)
st.sidebar.caption(f"{len(vendas)} registros válidos na base")
recorte = vendas if categoria is None else vendas.loc[vendas["categoria"].eq(categoria)]

if pagina == "Painel":
    mostrar_painel(recorte)
else:
    mostrar_conversa(recorte, categoria or "Todas as categorias")
