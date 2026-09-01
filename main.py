from pathlib import Path

from src.ofertas.analisador import analisar_produtos, carregar_produtos


def formatar_reais(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main() -> None:
    arquivo_produtos = Path("data/produtos.json")
    produtos = carregar_produtos(arquivo_produtos)
    ranking = analisar_produtos(produtos)

    print("=" * 58)
    print("                 ANALISADOR DE OFERTAS")
    print("=" * 58)
    for posicao, oferta in enumerate(ranking, start=1):
        print(f"{posicao}. {oferta['produto']}")
        print(
            f"   {oferta['classificacao']} | {oferta['pontos']} pontos | "
            f"{oferta['desconto']:.0f}% de desconto"
        )
        print(f"   Preço: {formatar_reais(oferta['preco_atual'])}\n")


if __name__ == "__main__":
    main()
