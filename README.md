# Central de Ofertas

Projeto em Python para analisar produtos, montar um ranking e, futuramente, conectar fontes oficiais, IA e um painel.

## Começar

No terminal, dentro desta pasta, execute:

```powershell
python main.py
```

O programa analisa os produtos de exemplo em `data/produtos.json` e mostra um ranking.

## Dashboard visual

Para abrir a primeira tela web do projeto:

```powershell
python dashboard.py
```

Depois abra `http://localhost:8000` no navegador. O dashboard lê os mesmos produtos de `data/produtos.json` e mostra o ranking, os indicadores e filtros.

Na seção **Cole links de produtos**, insira um link direto de cada anúncio do Mercado Livre (um por linha). O projeto consulta a API oficial para trazer os dados públicos disponíveis e pede a comissão antes de incluir cada produto no ranking. Links de perfil ou links que não apontem para um produto específico serão recusados.

O plano completo para transformar o projeto em uma plataforma SaaS está em `PLANO_SAAS.md`.

## Estrutura

- `main.py` — ponto de entrada do programa.
- `dashboard.py` — servidor local do dashboard.
- `frontend/` — interface visual do dashboard.
- `src/ofertas/` — regras de análise e, no futuro, integrações.
- `data/` — produtos inseridos manualmente durante a primeira fase.
- `tests/` — testes automatizados das regras.
- `.env.example` — nomes das chaves futuras, sem nenhum segredo.

## Próximas fases

1. Cadastro manual e ranking (já iniciado).
2. Banco de dados local (SQLite).
3. APIs oficiais ou feeds autorizados de cada fonte.
4. Análise com IA para texto e critérios de publicação.
5. Painel para acompanhar as ofertas.
6. Automação apenas nas integrações permitidas.

## Segurança e acessos

Não coloque senhas neste projeto. Quando chegar a hora, usaremos tokens/chaves de API criados nos painéis oficiais das plataformas, com permissões mínimas.

### Configurar a Shopee (quando solicitado)

Copie `.env.example` e renomeie a cópia para `.env`. Dentro de `.env`, preencha apenas:

```text
SHOPEE_APP_ID=seu_app_id
SHOPEE_APP_SECRET=sua_senha_secreta
```

Não compartilhe nem publique esse arquivo.
