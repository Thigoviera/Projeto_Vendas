"""Servidor local da primeira tela do Analisador de Ofertas.

Execute: python dashboard.py
Depois abra: http://localhost:8000
"""

import json
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from src.ofertas.analisador import analisar_produtos, carregar_produtos, salvar_produtos
from src.ofertas.mercado_livre import importar_produto


ROOT = Path(__file__).parent
FRONTEND = ROOT / "frontend"


class DashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND), **kwargs)

    def responder_json(self, status: HTTPStatus, dados: object) -> None:
        resposta = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(resposta)))
        self.end_headers()
        self.wfile.write(resposta)

    def do_GET(self) -> None:  # noqa: N802 - nome exigido pela biblioteca padrão
        if urlparse(self.path).path == "/api/ofertas":
            produtos = carregar_produtos(ROOT / "data" / "produtos.json")
            self.responder_json(HTTPStatus.OK, analisar_produtos(produtos))
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802 - nome exigido pela biblioteca padrão
        tamanho = int(self.headers.get("Content-Length", "0"))
        try:
            dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except json.JSONDecodeError:
            self.responder_json(HTTPStatus.BAD_REQUEST, {"erro": "Dados inválidos."})
            return

        if self.path == "/api/importar-links":
            links = dados.get("links", [])[:20]
            resultado = []
            for link in links:
                try:
                    resultado.append({"ok": True, "produto": importar_produto(link)})
                except ValueError as erro:
                    resultado.append({"ok": False, "link": link, "erro": str(erro)})
            self.responder_json(HTTPStatus.OK, resultado)
            return

        if self.path == "/api/adicionar-ofertas":
            novos_produtos = dados.get("produtos", [])
            if not isinstance(novos_produtos, list):
                self.responder_json(HTTPStatus.BAD_REQUEST, {"erro": "Produtos inválidos."})
                return
            caminho = ROOT / "data" / "produtos.json"
            existentes = carregar_produtos(caminho)
            ids_existentes = {produto.get("item_id") for produto in existentes}
            for produto in novos_produtos:
                if produto.get("item_id") not in ids_existentes:
                    existentes.append(produto)
            salvar_produtos(caminho, existentes)
            self.responder_json(HTTPStatus.CREATED, {"mensagem": "Ofertas adicionadas ao ranking."})
            return

        self.responder_json(HTTPStatus.NOT_FOUND, {"erro": "Rota não encontrada."})


if __name__ == "__main__":
    servidor = ThreadingHTTPServer(("localhost", 8000), DashboardHandler)
    print("Dashboard disponível em http://localhost:8000")
    print("Para parar, pressione Ctrl+C neste terminal.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard encerrado.")
    finally:
        servidor.server_close()
