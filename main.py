from src.preprocess import preparar_vendas


if __name__ == "__main__":
    caminho, quantidade = preparar_vendas()
    print(f"{quantidade} linhas salvas em {caminho.relative_to(caminho.parent.parent)}.")
