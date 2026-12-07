# Agenda de consultas

API do desafio de back-end da Lacrei Saúde. Cada consulta guarda a data com horário e o ID do profissional responsável.

## Rodar com Docker

Copie `.env.example` para `.env` e troque a senha e a chave do Django. Para gerar a chave, use `python -c "import secrets; print(secrets.token_urlsafe(50))"`. Depois execute:

```sh
docker compose up -d --build
docker compose exec api python manage.py createsuperuser
docker compose exec api python manage.py drf_create_token NOME_DO_USUARIO
```

A API fica em `http://localhost:8000/api/`. Envie o token no cabeçalho `Authorization: Token SEU_TOKEN`. Quem tem um token válido pode gerenciar toda a agenda. Em produção, o acesso precisa passar por HTTPS.

## Rodar localmente

Use Python 3.13, Poetry 2.1 e PostgreSQL. Para subir só o banco de desenvolvimento, use `docker compose up -d db`. Exporte no terminal as variáveis do arquivo `.env`. No PowerShell, para o formato simples do exemplo:

```powershell
Get-Content .env | ForEach-Object {
    $nome, $valor = $_ -split '=', 2
    Set-Item "Env:$nome" $valor
}
poetry install
poetry run python manage.py migrate
poetry run python manage.py runserver
```

Use `poetry run python manage.py` no lugar de `docker compose exec api python manage.py` para criar o usuário e o token localmente.

## Rotas

| Recurso | Coleção (GET, POST) | Detalhe (GET, PUT, PATCH, DELETE) |
| --- | --- | --- |
| Profissional | /api/profissionais/ | /api/profissionais/{id}/ |
| Consulta | /api/consultas/ | /api/consultas/{id}/ |

Envie JSON com `Content-Type: application/json`. Exemplo de profissional:

```json
{"nome_social":"Dani","profissao":"Psicóloga","endereco":"Rua A, 12","contato":"agenda@example.org"}
```

Use o ID retornado para marcar uma consulta:

```json
{"data":"2027-01-10T14:00:00-03:00","profissional":1}
```

Para consultar a agenda desse profissional, use `GET /api/consultas/?profissional=1`. A exclusão retorna 204 sem corpo. Se houver consultas vinculadas, excluir o profissional retorna 409.

## Organização e decisões

Em `agenda/models.py` ficam os dados e o vínculo que protege o histórico. Em `agenda/controllers.py` os ViewSets recebem as requisições e consultam o banco pelo ORM, com parâmetros separados do SQL. Em `agenda/views.py` os serializers definem a representação dos dados, removem espaços nas pontas e validam os campos antes de salvar. O renderizador do DRF entrega JSON.

O contato aceita telefone ou e-mail como texto livre. A configuração de CORS recebe uma lista de origens autorizadas separadas por vírgula. O Gunicorn registra método, caminho, status e duração no console, sem incluir token ou corpo da requisição.

## Testes e entrega

Com o banco local disponível e as variáveis exportadas, execute:

```sh
poetry run ruff check .
poetry run coverage run manage.py test
poetry run coverage report --fail-under=70
```

O usuário do PostgreSQL precisa poder criar o banco temporário dos testes. O GitHub Actions valida lint, migrações, testes e cobertura antes de construir a imagem. O deploy é manual. Para uma implantação futura, publique a imagem aprovada com a tag do commit, valide em staging e promova a mesma imagem para produção. Mantenha credenciais e origens CORS separadas por ambiente.

## Rollback proposto

Registre a tag da versão em execução antes de atualizar. Em caso de falha, configure o serviço para usar a imagem da tag anterior, recrie os containers da API e valide uma listagem autenticada. Preserve o volume do PostgreSQL. Antes de migrar o banco, confirme que a versão anterior consegue ler o novo esquema. Para uma migração incompatível, faça backup e teste a restauração em staging antes da publicação.

## Validação pendente

A execução local da suíte, a cobertura medida e o build dependem de um ambiente com as ferramentas instaladas. Como melhoria futura, documentar a integração de split de pagamentos em sandbox.
