import sys
from pathlib import Path

from src.ofertas.analisador import analisar_produtos, carregar_produtos


def formatar_reais(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def executar_cli() -> None:
    arquivo_produtos = Path("data/produtos.json")
    produtos = carregar_produtos(arquivo_produtos)
    ranking = analisar_produtos(produtos)

    print("=" * 58)
    print("                 ANALISADOR DE OFERTAS (CLI)")
    print("=" * 58)
    for posicao, oferta in enumerate(ranking, start=1):
        print(f"{posicao}. {oferta['produto']}")
        print(
            f"   {oferta['classificacao']} | {oferta['pontos']} pontos | "
            f"{oferta['desconto']:.0f}% de desconto"
        )
        print(f"   Preço: {formatar_reais(oferta['preco_atual'])}\n")


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        executar_cli()
        return

    # Inicia o servidor web FastAPI por padrão
    import uvicorn
    print("Iniciando o servidor FastAPI em http://localhost:8000")
    print("Para rodar no modo terminal tradicional: python main.py --cli")
    uvicorn.run("src.app:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    main()
