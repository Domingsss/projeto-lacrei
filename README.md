<p align="center">
  <img src="docs/assets/banner.png" alt="Agenda Lacrei (v2): API REST em Django 5.2 + DRF, OpenAPI com drf-spectacular, middleware de observabilidade e PostgreSQL 17" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/Domingsss/projeto-lacreo/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Domingsss/projeto-lacreo/ci.yml?branch=main&style=flat-square&label=ci&labelColor=1B2632"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/Python-3.12%2B-3767A8?style=flat-square&labelColor=1B2632&logo=python&logoColor=white">
  <img alt="Django + DRF" src="https://img.shields.io/badge/Django_5.2-DRF_%2B_OpenAPI-2F8A5B?style=flat-square&labelColor=1B2632&logo=django&logoColor=white">
  <img alt="PostgreSQL 17" src="https://img.shields.io/badge/DB-PostgreSQL_17-5A4BD1?style=flat-square&labelColor=1B2632&logo=postgresql&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-8A6A3F?style=flat-square&labelColor=1B2632&logo=docker&logoColor=white">
</p>

**API REST de agendamento médico com OpenAPI e observabilidade**: gerencie profissionais de saúde e consultas sobre **Django 5.2 + DRF** e **PostgreSQL 17**, com proteção contra exclusão de histórico (`409 Conflict`), middleware de latência (`access_log`) com `Cache-Control: no-store`, schema OpenAPI autenticado (`/schema/`) e CI automatizado com Ruff, migrations e cobertura mínima de 70%.

```mermaid
flowchart LR
    Client["Cliente HTTP"] -->|Token Auth / JSON| Gunicorn["Gunicorn (2 workers)"]
    Gunicorn --> MW["Middleware (access_log + no-store)"]
    MW --> Views["ViewSets + Serializers (DRF)"]
    MW --> Schema["OpenAPI (/schema/)"]
    Views -->|ORM Parametrizado| DB[("PostgreSQL 17")]
```

<p align="center"><sub>Visão simplificada da arquitetura. Detalhes de segurança, observabilidade e decisões em <a href="#arquitetura-e-decisões">Arquitetura e Decisões</a>.</sub></p>

## Como rodar

### 1. Com Docker Compose (recomendado)

Copie `.env.example` para `.env`, defina `POSTGRES_PASSWORD` e gere uma `DJANGO_SECRET_KEY` (`python -c "import secrets; print(secrets.token_urlsafe(50))"`).

```sh
git clone https://github.com/Domingsss/projeto-lacreo && cd projeto-lacreo
cp .env.example .env
docker compose up -d --build
```

Crie um superusuário e emita o token de acesso:

```sh
docker compose exec api python manage.py createsuperuser
docker compose exec api python manage.py drf_create_token NOME_DO_USUARIO
```

A API sobe em `http://localhost:8000/` após o *healthcheck* do PostgreSQL 17 e a aplicação automática das migrations (`migrate --noinput`).

### 2. Localmente (Python 3.12+ e Poetry)

Suba apenas o banco (`docker compose up -d db`), configure as variáveis do `.env` e execute:

```sh
poetry install
poetry run python manage.py migrate
poetry run python manage.py runserver
```

### Testes, Lint e Cobertura

```sh
poetry run ruff check . && poetry run ruff format --check .
poetry run python manage.py makemigrations --check --dry-run
poetry run coverage run manage.py test
poetry run coverage report -m
```

## Como usar

Envie `Authorization: Token SEU_TOKEN` e `Content-Type: application/json` nas requisições.

| Recurso | Coleção (`GET`, `POST`) | Detalhe (`GET`, `PUT`, `PATCH`, `DELETE`) | Regra / Observação |
|---|---|---|---|
| **Profissional** | `/profissionais/` | `/profissionais/{id}/` | Retorna `409 Conflict` se houver consultas vinculadas |
| **Consulta** | `/consultas/` | `/consultas/{id}/` | Filtra por `?profissional={id}` (valida inteiro 64-bit positivo) |
| **OpenAPI Schema** | `GET /schema/` | — | Entrega o schema OpenAPI JSON (`drf-spectacular`) autenticado |

**1. Cadastrar profissional:**

```json
{
  "nome_social": "Dani",
  "profissao": "Psicóloga",
  "endereco": "Rua A, 12",
  "contato": "agenda@example.org"
}
```

**2. Agendar consulta:**

```json
{
  "data": "2027-01-10T14:00:00-03:00",
  "profissional": 1
}
```

Para consultar a agenda do profissional: `GET /consultas/?profissional=1`.

## Arquitetura e Decisões

| Responsabilidade | Como funciona | Onde está |
|---|---|---|
| **Observabilidade e Cache** | Middleware `access_log` registra `metodo`, `rota`, `status` e latência em `ms` (sem vazar tokens ou corpo) e força `Cache-Control: no-store` | [`config/middleware.py`](config/middleware.py) |
| **Integridade referencial** | Exclusão de profissional com consultas disparam `ProtectedError`, convertida na exceção customizada `ProfissionalComConsultas` (`409 Conflict`) | [`agenda/models.py`](agenda/models.py), [`agenda/views.py`](agenda/views.py) |
| **Validação de filtros** | Query param `?profissional=` valida estritamente inteiro decimal positivo de 64 bits (`0 < id < 2^63`) antes de consultar o ORM | [`agenda/views.py`](agenda/views.py) |
| **Contrato OpenAPI** | Schema gerado automaticamente via `drf-spectacular` com parâmetros documentados e acesso protegido por `IsAuthenticated` | [`config/urls.py`](config/urls.py), [`agenda/views.py`](agenda/views.py) |
| **Erros HTTP padronizados** | Handlers JSON uniformes para `400`, `403`, `404` e `500` | [`config/urls.py`](config/urls.py) |
| **Containerização e CI** | Docker Compose com PostgreSQL 17 + Gunicorn (2 workers); CI valida `ruff check/format`, migrations pendentes, testes com Postgres 17, cobertura `>= 70%` e `docker build` | [`compose.yaml`](compose.yaml), [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |

## Estrutura do repositório

```text
.
├── agenda/
│   ├── models.py               # Profissional e Consulta (on_delete=PROTECT)
│   ├── serializers.py          # Serializers e regras de validação
│   ├── views.py                # ViewSets, filtro 64-bit e tratamento 409
│   ├── tests.py                # Testes automatizados da API
│   └── migrations/             # Migrations PostgreSQL
├── config/
│   ├── middleware.py           # access_log (ms) + Cache-Control: no-store
│   ├── settings.py             # Django, DRF, CORS, Spectacular e Postgres 17
│   ├── urls.py                 # /profissionais/, /consultas/, /schema/ e handlers JSON
│   └── wsgi.py                 # Entrypoint Gunicorn
├── scripts/testar_banco.sql    # Script auxiliar de validação no banco
├── .github/workflows/ci.yml    # CI (Ruff, migrations, coverage >= 70%, Docker)
├── compose.yaml                # PostgreSQL 17 + Gunicorn (2 workers)
├── Dockerfile                  # Imagem de produção
└── pyproject.toml              # Poetry, Ruff e gate de cobertura (fail_under = 70)
```