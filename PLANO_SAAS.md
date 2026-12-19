# Plano de evolução: Analisador de Ofertas → SaaS

## Nossa regra de desenvolvimento

Em cada etapa vamos construir uma parte pequena que funciona, testar, entender o que foi feito e só então avançar. Integrações com lojas serão sempre por APIs, feeds ou links oficiais autorizados — sem login automatizado ou coleta não permitida.

## Situação em dez/2026

Etapas 1 e 2 feitas (com SQLite; PostgreSQL suportado via `DATABASE_URL`). Da etapa 3 em diante: robô com Mercado Livre e Shopee. **Decisão revista:** a publicação passou a ser 100% automática (sem fila de aprovação humana), protegida por filtro de preço suspeito, histórico de preço, limite por hora e `ROBO_MODO=simulacao` como freio.

## Etapa 1 — Produto local

**Objetivo:** provar que o ranking gera valor antes de criar um sistema grande.

- Dashboard local com produtos de exemplo.
- Cadastro manual de produtos e links de afiliado.
- Regras transparentes: desconto, avaliação, quantidade de avaliações e comissão.
- Salvar o histórico em SQLite, o banco de dados local do Python.

**Você aprende:** HTML, CSS, JavaScript, Python, funções, arquivos JSON, HTTP e banco de dados básico.

## Etapa 2 — Aplicação web

**Objetivo:** permitir que uma pessoa use o sistema pelo navegador sem instalar arquivos.

- API em Python com FastAPI.
- Banco de dados PostgreSQL.
- Cadastro e login de usuários.
- Cada usuário vê apenas suas próprias ofertas e configurações.
- Painel para cadastrar, editar, pesquisar e filtrar produtos.

**Você aprende:** rotas de API, formulários, autenticação, modelagem de dados e Git.

## Etapa 3 — Integrações oficiais

**Objetivo:** trazer dados autorizados e criar links de afiliado quando a plataforma permitir.

- Conector separado para cada plataforma: Shopee, Mercado Livre e TikTok Shop.
- Guardar tokens criptografados e renová-los pelo fluxo oficial.
- Registrar quando cada dado foi atualizado e a fonte que o forneceu.
- Manter cadastro manual quando uma API não estiver liberada.

**Você aprende:** OAuth, variáveis de ambiente, APIs REST, filas e tratamento de falhas.

## Etapa 4 — Inteligência e regras

**Objetivo:** melhorar a decisão, sem deixar a IA publicar por conta própria.

- Critérios configuráveis por usuário/nicho.
- Detecção de preço suspeito, produto repetido e dados incompletos.
- IA para resumir benefícios e sugerir texto, sempre com revisão humana.
- Fila de aprovação: publicar, revisar ou descartar.

**Você aprende:** regras de negócio, testes, prompts, custos de IA e avaliação de qualidade.

## Etapa 5 — SaaS vendável

**Objetivo:** transformar o produto em serviço para afiliados e equipes.

- Planos (gratuito, profissional e equipe) e limites de uso.
- Assinatura e pagamento com provedor homologado.
- Área administrativa, suporte, auditoria e relatórios de uso.
- Página de marketing, onboarding e política de privacidade.
- Backups, monitoramento, logs e conformidade com LGPD.

**Você aprende:** multiempresa (multi-tenant), pagamentos, segurança, métricas de negócio e deploy.

## Etapa 6 — Automação responsável

**Objetivo:** avisar o usuário e acelerar tarefas permitidas.

- Alertas de boas ofertas por e-mail, Telegram ou WhatsApp via provedor oficial.
- Agendamentos de atualização com limites de API.
- Publicação apenas em canais que forneçam integração autorizada e após aprovação do usuário.

**Você aprende:** tarefas agendadas, webhooks, observabilidade e privacidade.

## Decisões que tomaremos juntos antes de cada etapa

1. Quem é o primeiro cliente: afiliado individual, criador de conteúdo ou pequena equipe?
2. Qual problema tem prioridade: encontrar ofertas, criar conteúdo ou acompanhar comissão?
3. Qual integração oficial está realmente disponível para a conta?
4. Qual ação será automática e qual continuará exigindo aprovação humana?
5. Qual métrica mostra que o produto vale pagar: tempo economizado, cliques, vendas ou comissão?
