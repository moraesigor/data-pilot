# Data Pilot

Painel de vendas do desafio da DIO. O menu **Painel** mostra os indicadores e os gráficos de receita. No menu **Conversa**, o modelo escolhe uma função do Python para responder à pergunta. Os dois menus usam o filtro de categoria da barra lateral.

## Como rodar

Use Python 3.11 ou superior e o [uv](https://docs.astral.sh/uv/getting-started/installation/). No PowerShell, abra a pasta com o `pyproject.toml` e execute os comandos.

```powershell
uv sync --locked
uv run --locked python main.py
uv run --locked streamlit run src/app.py
```

Para usar a conversa, crie uma [chave do OpenRouter](https://openrouter.ai/settings/keys), copie `.env.example` para `.env` e preencha `OPENROUTER_API_KEY`. O modelo padrão é `openrouter/free`. Se o aplicativo estiver aberto, reinicie o Streamlit. Mantenha o `.env` apenas no seu computador.

## Dados

`data/sales.csv` foi criado a partir do `dados.txt` do desafio. O pré-processamento converte as datas, padroniza os status, remove linhas duplicadas e calcula a receita multiplicando a quantidade pelo preço unitário. O resultado é salvo em `data_processed/sales_clean.csv` com ponto e vírgula como separador e vírgula decimal. A base tratada tem 29 linhas. O pedido `PED-0017` tinha data inválida e foi excluído na limpeza.

A receita e os demais indicadores de venda consideram os pedidos concluídos. A taxa de cancelamento usa os pedidos cancelados divididos por todos os pedidos válidos no filtro. O gráfico mensal soma a receita dos pedidos concluídos em cada mês.

## Ferramentas da conversa

| Função | Pergunta de exemplo |
| --- | --- |
| `receita_total` | Qual foi a receita total? |
| `total_pedidos` | Quantos pedidos foram concluídos? |
| `ticket_medio` | Qual foi o ticket médio? |
| `clientes_unicos` | Quantos clientes únicos compraram? |
| `taxa_cancelamento` | Qual foi a taxa de cancelamento? |
| `receita_media_cliente` | Qual é a receita média por cliente? |
| `top_cidades` | Quais são as cinco cidades com maior receita? |

A receita média por cliente foi adicionada ao painel e à conversa. Ela divide a receita dos pedidos concluídos pelo número de clientes distintos que fizeram esses pedidos. Com todas as categorias, são R$ 64.515,93 de receita para 24 clientes. A média é R$ 2.688,16. O painel também mostra as cinco cidades com maior receita.

## Painel

![Painel de vendas](docs/painel.png)

## Conversa

![Consulta de receita média por cliente](docs/conversa.png)