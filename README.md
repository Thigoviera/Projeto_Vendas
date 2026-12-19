# Central de Ofertas (SaaS)

Plataforma em Python e FastAPI para afiliados analisarem produtos, montarem um ranking inteligente de ofertas e gerenciarem suas recomendações com autenticação e isolamento multiusuário.

---

## 🚀 Como Executar

### 1. Criar e Ativar o Ambiente Virtual

```powershell
# Criação do ambiente virtual
python -m venv .venv

# Ativação no Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
```

### 2. Instalar Dependências

```powershell
pip install -r requirements.txt
```

### 3. Configurar Variáveis de Ambiente

Copie o `.env.example` para `.env`. Em desenvolvimento, se `SECRET_KEY` ficar vazia, uma chave aleatória é gerada em `data/.secret_key`. Em produção (`APP_ENV=production`) o sistema não sobe sem uma chave forte:

```powershell
cp .env.example .env
```

### 4. Iniciar a Aplicação Web (FastAPI + Dashboard)

```powershell
python main.py
```

- Acesse **`http://localhost:8000/login.html`** para criar uma conta ou fazer login.
- O Dashboard autenticado estará disponível em **`http://localhost:8000`**.
- Documentação interativa Swagger da API: **`http://localhost:8000/docs`**.

> **Dica**: Para rodar o analisador tradicional direto no terminal (CLI):
> ```powershell
> python main.py --cli
> ```

---

## 🤖 Robô de Ofertas Automático

O robô busca ofertas no **Mercado Livre** e na **Shopee**, passa cada uma pelo filtro e envia as aprovadas para o grupo do **Telegram** e/ou **WhatsApp**. Tudo que ele publica também aparece no painel.

**Filtro (`src/services/filtro.py`)**, nesta ordem:
1. Dados completos (nome, preço, link, id).
2. Desconto acima de `ROBO_DESCONTO_MAXIMO_CONFIAVEL` (80%) é rejeitado como suspeito.
3. Histórico de preço: se o item costuma custar perto do preço "promocional", o desconto é considerado inflado.
4. Pontuação mínima `ROBO_PONTUACAO_MINIMA` (75).
5. Não repete a mesma oferta por `ROBO_DIAS_SEM_REPETIR` dias, a menos que o preço caia 3% ou mais.
6. No máximo `ROBO_MAX_POSTS_POR_HORA` envios por hora (as melhores primeiro).

**Configurar:** preencha o `.env` (veja `.env.example`), crie no painel a conta de `ROBO_USUARIO_EMAIL` e rode:

```powershell
python main.py --robo-uma-vez   # um ciclo, bom para testar
python main.py --robo           # fica rodando a cada ROBO_INTERVALO_MINUTOS
```

**Testar as integrações sem publicar nada** (Windows): dê dois cliques em `testar_robo.bat`, ou rode `python scripts/diagnostico.py`.

**Autorizar o Mercado Livre** (uma vez): crie um app em https://developers.mercadolivre.com.br/devcenter, preencha `MELI_CLIENT_ID`/`MELI_CLIENT_SECRET` no `.env` e rode `python scripts/meli_autorizar.py`. O token é renovado sozinho.

Para frear sem mexer no código: `ROBO_MODO=simulacao` (registra o que enviaria, não envia).

> ⚠️ O histórico de preço só protege depois de o robô ver o mesmo item 3 vezes. Nos primeiros ciclos, a única defesa contra desconto inflado é o limite de 80%.
>
> ⚠️ WhatsApp via Z-API/Evolution não é oficial: há risco de bloqueio do número.

---

## 🧪 Rodar os Testes Automatizados

```powershell
pytest -v
```

---

## 📂 Estrutura do Projeto

- `src/`
  - `core/`: Configurações (`config.py`), segurança/JWT/bcrypt (`security.py`) e conexão de banco SQLAlchemy (`database.py`).
  - `models/`: Modelos ORM SQLAlchemy (`User`, `Oferta`).
  - `schemas/`: Validações Pydantic para requisições e respostas.
  - `services/`: Regras de negócio, pontuação, autenticação, ofertas, integrações (Mercado Livre, Shopee), filtro, robô e publicadores (Telegram, WhatsApp).
  - `api/v1/`: Endpoints REST (`/auth` e `/ofertas`).
  - `app.py`: Aplicação FastAPI e integração estática.
- `frontend/`: Interface moderna e responsiva (Login, Registro, Dashboard, Modais e Ações).
- `data/`: Banco de dados SQLite local (`ofertas.db`) e dados de exemplo (`produtos.json`).
- `tests/`: Suíte de testes com `pytest` e banco SQLite em memória.
- `PLANO_SAAS.md`: Roadmap completo das próximas fases (Shopee, IA, Cobrança e Alertas).
