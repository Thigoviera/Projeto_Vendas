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

Copie o `.env.example` para `.env` (o banco SQLite padrão já vem configurado):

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
  - `services/`: Regras de negócio, cálculo de pontuação, autenticação e gerenciamento de ofertas.
  - `api/v1/`: Endpoints REST (`/auth` e `/ofertas`).
  - `app.py`: Aplicação FastAPI e integração estática.
- `frontend/`: Interface moderna e responsiva (Login, Registro, Dashboard, Modais e Ações).
- `data/`: Banco de dados SQLite local (`ofertas.db`) e dados de exemplo (`produtos.json`).
- `tests/`: Suíte de testes com `pytest` e banco SQLite em memória.
- `PLANO_SAAS.md`: Roadmap completo das próximas fases (Shopee, IA, Cobrança e Alertas).
