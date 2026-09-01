import unittest

from src.ofertas.analisador import analisar_oferta


class AnalisadorTest(unittest.TestCase):
    def test_oferta_forte_e_publicar(self) -> None:
        oferta = analisar_oferta(
            {
                "produto": "Produto teste",
                "preco_atual": 50,
                "preco_anterior": 100,
                "avaliacao": 4.9,
                "quantidade_avaliacoes": 1000,
                "comissao": 10,
            }
        )
        self.assertEqual(oferta["classificacao"], "PUBLICAR")
        self.assertEqual(oferta["pontos"], 100)


if __name__ == "__main__":
    unittest.main()
