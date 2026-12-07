<p align="center">
  <img src="docs/assets/banner.png" alt="Agenda Lacrei: API REST em Django 5.2 + DRF e PostgreSQL 16 para gestão de profissionais e consultas com integridade referencial" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/Domingsss/projeto-lacrei/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Domingsss/projeto-lacrei/ci.yml?branch=main&style=flat-square&label=ci&labelColor=1B2632"></a>
  <img alt="Python 3.13" src="https://img.shields.io/badge/Python-3.13-3767A8?style=flat-square&labelColor=1B2632&logo=python&logoColor=white">
  <img alt="Django + DRF" src="https://img.shields.io/badge/Django_5.2-DRF-2F8A5B?style=flat-square&labelColor=1B2632&logo=django&logoColor=white">
  <img alt="PostgreSQL 16" src="https://img.shields.io/badge/DB-PostgreSQL_16-5A4BD1?style=flat-square&labelColor=1B2632&logo=postgresql&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-8A6A3F?style=flat-square&labelColor=1B2632&logo=docker&logoColor=white">
</p>

**API REST de agendamento de consultas médicas (desafio back-end Lacrei Saúde)**: gerencie profissionais de saúde e consultas com autenticação por token, proteção contra exclusão de histórico (`409 Conflict`), containerização completa com Docker Compose e pipeline de CI com lint, migrations e cobertura mínima de 70%.

```mermaid
flowchart LR
    Client["Cliente HTTP"] -->|Token Auth / JSON| Gunicorn["Gunicorn + Django 5.2 (DRF)"]
    Gunicorn --> Controllers["Controllers (Profissional / Consulta)"]
    Controllers -->|ORM Parametrizado| DB[("PostgreSQL 16")]
```

<p align="center"><sub>Visão simplificada da arquitetura. Detalhes técnicos e plano de rollback em <a href="#arquitetura-e-decisões">Arquitetura e Decisões</a>.</sub></p>

## Como rodar

### 1. Com Docker Compose (recomendado)

Copie `.env.example` para `.env`, ajuste a senha do banco e gere uma `DJANGO_SECRET_KEY` (`python -c "import secrets; print(secrets.token_urlsafe(50))"`).

```sh
git clone https://github.com/Domingsss/projeto-lacrei && cd projeto-lacrei
cp .env.example .env
docker compose up -d --build
```

Crie um usuário e gere o token de acesso:

```sh
docker compose exec api python manage.py createsuperuser
docker compose exec api python manage.py drf_create_token NOME_DO_USUARIO
```

A API sobe em `http://localhost:8000/api/` com *healthcheck* automático do PostgreSQL antes de iniciar o Gunicorn.

### 2. Localmente (Python 3.13 + Poetry 2.1)

Suba apenas o banco via Docker (`docker compose up -d db`), exporte as variáveis do `.env` e execute:

```sh
poetry install
poetry run python manage.py migrate
poetry run python manage.py runserver
```

*(No Windows PowerShell, carregue o `.env` com `Get-Content .env | ForEach-Object { $n, $v = $_ -split '=', 2; Set-Item "Env:$n" $v }`.)*

### Testes, Lint e Cobertura

```sh
poetry run ruff check .
poetry run python manage.py makemigrations --check --dry-run
poetry run coverage run manage.py test
poetry run coverage report --fail-under=70
```

## Como usar

Envie o cabeçalho `Authorization: Token SEU_TOKEN` e `Content-Type: application/json` em todas as requisições.

| Recurso | Coleção (`GET`, `POST`) | Detalhe (`GET`, `PUT`, `PATCH`, `DELETE`) | Filtro / Regra |
|---|---|---|---|
| **Profissional** | `/api/profissionais/` | `/api/profissionais/{id}/` | Retorna `409 Conflict` se houver consultas vinculadas |
| **Consulta** | `/api/consultas/` | `/api/consultas/{id}/` | Filtra por `?profissional={id}` (valida inteiro positivo) |

**1. Cadastrar profissional:**

```json
{
  "nome_social": "Dani",
  "profissao": "Psicóloga",
  "endereco": "Rua A, 12",
  "contato": "agenda@example.org"
}
```

**2. Agendar consulta para o profissional retornado:**

```json
{
  "data": "2027-01-10T14:00:00-03:00",
  "profissional": 1
}
```

## Arquitetura e Decisões

| Responsabilidade | Como funciona | Onde está |
|---|---|---|
| **Integridade referencial** | `Consulta.profissional` usa `on_delete=models.PROTECT`; tentativas de excluir profissional com histórico retornam `409 Conflict` | [`agenda/models.py`](agenda/models.py), [`agenda/controllers.py`](agenda/controllers.py) |
| **Controllers e Serializers** | ViewSets do DRF com ordenação determinística, validação de query param (`?profissional=`) e limpeza/validação de campos nos serializers | [`agenda/controllers.py`](agenda/controllers.py), [`agenda/views.py`](agenda/views.py) |
| **Segurança e Erros** | Handlers JSON padronizados para `400`, `404` e `500`, CORS configurável por ambiente e logs do Gunicorn sem expor tokens ou payloads | [`config/urls.py`](config/urls.py), [`compose.yaml`](compose.yaml) |
| **Containerização** | `compose.yaml` com PostgreSQL 16 (`pg_isready` healthcheck), migrations automáticas na subida e `gunicorn` na porta `8000` | [`compose.yaml`](compose.yaml), [`Dockerfile`](Dockerfile) |
| **CI e Qualidade** | GitHub Actions executa `ruff`, checagem de migrations pendentes, suíte de testes com PostgreSQL 16 real, gate de cobertura `>= 70%` e `docker build` | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |
| **Rollback operacional** | Imagens versionadas por tag de commit; em falha, reverte para a tag anterior preservando o volume do PostgreSQL (com backup prévio para migrations incompatíveis) | [`compose.yaml`](compose.yaml) |

## Estrutura do repositório

```text
.
├── agenda/
│   ├── models.py               # Profissional e Consulta (on_delete=PROTECT)
│   ├── controllers.py          # ViewSets, filtro ?profissional= e tratamento 409
│   ├── views.py                # Serializers e validações
│   ├── tests.py                # Testes automatizados da API
│   └── migrations/             # Histórico de schema PostgreSQL
├── config/
│   ├── settings.py             # Configurações Django, DRF, CORS e PostgreSQL
│   ├── urls.py                 # Rotas /api/ e handlers JSON 404/500
│   └── wsgi.py                 # Entrypoint Gunicorn
├── .github/workflows/ci.yml    # CI (Ruff, migrations, coverage >= 70%, Docker)
├── compose.yaml                # Orquestração API + PostgreSQL 16
├── Dockerfile                  # Imagem de produção
└── pyproject.toml              # Dependências (Poetry) e regras de cobertura
```
