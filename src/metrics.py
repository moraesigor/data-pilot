import pandas as pd


def concluidas(vendas):
    return vendas.loc[vendas["status"].eq("concluido")]


def receita_total(vendas):
    return round(float(concluidas(vendas)["receita"].sum()), 2)


def total_pedidos(vendas):
    return int(concluidas(vendas)["pedido_id"].nunique())


def clientes_unicos(vendas):
    return int(concluidas(vendas)["cliente_id"].nunique())


def ticket_medio(vendas):
    pedidos = total_pedidos(vendas)
    return round(receita_total(vendas) / pedidos, 2) if pedidos else 0.0


def receita_media_cliente(vendas):
    clientes = clientes_unicos(vendas)
    return round(receita_total(vendas) / clientes, 2) if clientes else 0.0


def taxa_cancelamento(vendas):
    total = vendas["pedido_id"].nunique()
    cancelados = vendas.loc[vendas["status"].eq("cancelado"), "pedido_id"].nunique()
    return round(100 * cancelados / total, 2) if total else 0.0


def receita_mensal(vendas):
    if vendas.empty:
        return pd.DataFrame(columns=["mes", "receita"])

    meses = pd.period_range(vendas["data"].min(), vendas["data"].max(), freq="M")
    feitas = concluidas(vendas)
    por_mes = feitas.groupby(feitas["data"].dt.to_period("M"))["receita"].sum()
    valores = por_mes.reindex(meses, fill_value=0).round(2)
    return pd.DataFrame({"mes": meses.to_timestamp(), "receita": valores.to_numpy()})


def top_cidades(vendas, limite=5):
    return (
        concluidas(vendas).groupby("cidade", as_index=False)["receita"].sum()
        .round({"receita": 2})
        .sort_values(["receita", "cidade"], ascending=[False, True])
        .head(limite)
    )


def formatar_numero(valor, casas=2):
    return f"{valor:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def em_reais(valor):
    return f"R$ {formatar_numero(valor)}"
