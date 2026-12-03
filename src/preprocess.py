from pathlib import Path

import pandas as pd


RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO_ORIGINAL = RAIZ / "data" / "sales.csv"
ARQUIVO_LIMPO = RAIZ / "data_processed" / "sales_clean.csv"


def preparar_vendas():
    vendas = pd.read_csv(ARQUIVO_ORIGINAL, dtype="string", encoding="utf-8-sig")
    vendas.columns = vendas.columns.str.strip()

    for coluna in vendas.columns:
        vendas[coluna] = vendas[coluna].str.strip().replace("", pd.NA)

    vendas["data"] = pd.to_datetime(vendas["data"], format="%Y-%m-%d", errors="coerce")
    vendas["status"] = (
        vendas["status"]
        .str.lower()
        .str.normalize("NFKD")
        .str.replace(r"[\u0300-\u036f]", "", regex=True)
    )

    for coluna in ("quantidade", "preco_unitario"):
        texto = vendas[coluna].str.replace(",", ".", regex=False)
        vendas[coluna] = pd.to_numeric(texto, errors="coerce")

    vendas = vendas.dropna().drop_duplicates()
    vendas = vendas.loc[
        (vendas["quantidade"] > 0)
        & (vendas["quantidade"] % 1 == 0)
        & (vendas["preco_unitario"] >= 0)
        & (vendas["preco_unitario"] < float("inf"))
    ].copy()
    vendas["quantidade"] = vendas["quantidade"].astype(int)
    vendas["receita"] = (vendas["quantidade"] * vendas["preco_unitario"]).round(2)

    ARQUIVO_LIMPO.parent.mkdir(parents=True, exist_ok=True)
    vendas.to_csv(
        ARQUIVO_LIMPO, sep=";", decimal=",", index=False,
        date_format="%Y-%m-%d", float_format="%.2f",
    )
    return ARQUIVO_LIMPO, len(vendas)


def ler_vendas():
    if not ARQUIVO_LIMPO.exists():
        preparar_vendas()
    return pd.read_csv(ARQUIVO_LIMPO, sep=";", decimal=",", parse_dates=["data"])
