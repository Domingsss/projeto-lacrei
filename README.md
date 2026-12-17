# Agenda de consultas | Desafio Lacrei Saúde

API em Django 5.2 e Django REST Framework para cadastrar profissionais de saúde e gerenciar consultas. Para ver a agenda de uma pessoa, use `GET /consultas/?profissional=1` com o ID do cadastro.

A API pressupõe uma equipe com acesso à mesma agenda. Cada pessoa usa um token próprio e pode editar todos os registros. Use dados fictícios para testar.

Para avaliar o banco, suba os containers e siga [Teste do PostgreSQL](#teste-do-postgresql).

## Como rodar

Escolha Docker ou instalação local. Nos dois casos, comece criando o `.env` na raiz do projeto. Este comando usa Bash e OpenSSL e preserva o arquivo se ele já existir.

```bash
if [ ! -e .env ]; then
  (umask 077
   sed -e "s/^DJANGO_SECRET_KEY=.*/DJANGO_SECRET_KEY=$(openssl rand -hex 48)/" \
       -e "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 32)/" \
       .env.example > .env)
fi
```

O Django lê o arquivo automaticamente. Variáveis do ambiente têm prioridade. Ajuste ALLOWED_HOSTS e CORS_ALLOWED_ORIGINS com listas separadas por vírgulas, sem espaços. Para bloquear acessos entre origens pelo navegador, deixe a lista de origens vazia.

### Com Docker Compose v2

```bash
docker compose up -d --build
docker compose logs -f api
# Após o Gunicorn iniciar, saia dos logs com Ctrl+C
```

Para testar apenas o banco, pule a criação de usuário. Para fazer requisições manuais à API, crie um usuário e gere o token.

```bash
docker compose exec api python manage.py createsuperuser
docker compose exec api python manage.py drf_create_token NOME_DO_USUARIO
```

Substitua NOME_DO_USUARIO pelo login criado. O Compose usa Python 3.13 e PostgreSQL 17, aguarda o banco, aplica migrações e expõe a API em http://127.0.0.1:8000. O banco fica na rede interna. Use `docker compose down` para parar preservando o volume. Alterar a senha no arquivo após a inicialização exige sincronizar o papel no banco.

### Teste do PostgreSQL

Depois que o Gunicorn iniciar, execute na raiz do projeto. O cliente `psql` já vem no container do banco. Os comandos usam o banco e o usuário padrão do `.env.example`. Se o Docker exigir permissão no Linux, use `sudo docker compose`.

```bash
docker compose exec -T db psql -X -U agenda -d agenda < scripts/testar_banco.sql
```

O [script SQL](scripts/testar_banco.sql) mostra a versão do PostgreSQL, insere dois registros fictícios e consulta as tabelas com `JOIN`. Procure uma linha com **Alex Teste** e a consulta de **01/03/2027 às 10h**. O `ROLLBACK` final desfaz as inserções. A sequência dos IDs avança, então use os IDs retornados pela API nos exemplos abaixo.

Para testar também o CRUD pela API, rode a suíte do Django. Ela cria um banco de teste separado e o remove ao terminar.

```bash
docker compose exec -T api python manage.py test
```

Para conferir um agendamento feito pela API, abra o banco com `docker compose exec db psql -U agenda -d agenda`. Cole a consulta abaixo e informe o ID da consulta quando solicitado. Saia com `\q`.

```sql
\prompt 'ID da consulta: ' consulta_id
SELECT c.id, c.data AT TIME ZONE 'America/Sao_Paulo' AS horario_local,
       p.id AS profissional_id, p.nome_social
FROM agenda_consulta c
JOIN agenda_profissional p ON p.id = c.profissional_id
WHERE c.id = :'consulta_id';
```

### Sem Docker

Use Python 3.12 ou 3.13, Poetry 2.2.1 e PostgreSQL local. Com o serviço ativo, crie o papel e o banco uma vez. No Linux com autenticação local do administrador, execute os comandos abaixo e informe a senha de POSTGRES_PASSWORD no prompt. A permissão de criar bancos serve aos testes locais.

```bash
sudo -u postgres createuser --pwprompt --createdb agenda
sudo -u postgres createdb --owner=agenda agenda
poetry install
poetry run python manage.py migrate
poetry run python manage.py createsuperuser
poetry run python manage.py drf_create_token NOME_DO_USUARIO
poetry run python manage.py runserver
```

Use apenas um servidor por vez na porta 8000. Para uma demonstração sem PostgreSQL, exporte `USE_SQLITE=1` antes dos comandos Poetry. Cada banco tem usuários próprios.

## Primeiro agendamento

Use a barra final e envie JSON. O token é exibido na criação. Guarde-o em local seguro. Para substituir um token, execute novamente o comando com `-r`. O superusuário simplifica o primeiro teste. Para operação diária use contas comuns.

```bash
read -rsp 'Token: ' TOKEN
BASE=http://127.0.0.1:8000
api() {
  curl -sS -H "Authorization: Token $TOKEN" -H 'Content-Type: application/json' "$@"
}
api "$BASE/profissionais/" -d '{"nome_social":"Alex","profissao":"Psicologia","endereco":"Rua A, 10","contato":"alex@example.org"}'
# Substitua 1 pelo id recebido
api "$BASE/consultas/" -d '{"data":"2027-03-01T10:00:00-03:00","profissional":1}'
api "$BASE/consultas/?profissional=1"
api "$BASE/schema/" > /tmp/agenda-openapi.json
unset TOKEN
```

Importe o JSON OpenAPI gerado pelo drf-spectacular no Postman ou Swagger Editor local.

| Caminho | Métodos | Resultado |
| --- | --- | --- |
| /profissionais/ | GET, POST | Lista paginada ou cadastro |
| /profissionais/{id}/ | GET, PUT, PATCH, DELETE | Consulta, substituição, edição parcial ou exclusão |
| /consultas/ | GET, POST | Lista paginada ou agendamento |
| /consultas/?profissional=1 | GET | Consultas do profissional em ordem cronológica |
| /consultas/{id}/ | GET, PUT, PATCH, DELETE | Detalhe, substituição, edição parcial ou exclusão |
| /schema/ | GET | Contrato OpenAPI autenticado |

As listas trazem até 50 registros em `results`. Para avançar, siga o link em `next`. A criação retorna `201`, a leitura e a edição retornam `200` e a exclusão retorna `204` sem corpo.

Se a API responder com `400`, confira o campo indicado no JSON. O código `401` indica problema com o token e `404` indica que a rota ou o registro não existe.

## Regras da agenda

**Exclusão de profissionais.** Se Alex tiver uma consulta marcada, tentar excluir seu cadastro retorna `409`. A chave estrangeira usa `PROTECT` para preservar a consulta. Para transferi-la, envie `PATCH /consultas/1/` com `{"profissional": 2}`, usando os IDs correspondentes. A proteção vale também para consultas passadas.

**Horários.** A API recebe data e hora em ISO 8601. Se você omitir o fuso, ela assume `America/Sao_Paulo`. Como o desafio não define duração nem regras de encaixe, é possível marcar duas consultas no mesmo horário. O índice por profissional e data acompanha a busca mais comum da agenda.

**Cadastro.** Os quatro campos são obrigatórios. O contato aceita e-mail ou telefone com 10 a 15 dígitos. Por exemplo, `(11) 90000-0000` fica salvo como `11900000000`. O serializer remove espaços nas pontas, normaliza Unicode e rejeita caracteres de controle, `<` e `>`. O ORM do Django parametriza as consultas ao banco.

## Cuidados com os dados

O log de acesso guarda método, nome da rota, status e duração. Um teste envia um e-mail fictício no filtro e confere se o log omite o e-mail e o token.

Os tokens do DRF ficam no banco e não expiram sozinhos. Antes de usar dados reais, a equipe precisa definir quem pode consultar e alterar cada agenda, como revogar acessos e por quanto tempo manter registros e backups. Também precisa configurar HTTPS, limitar requisições no proxy e revisar o que a infraestrutura registra.

## Testes e CI

```bash
poetry run ruff check .
poetry run ruff format --check .
poetry run python manage.py makemigrations --check --dry-run
poetry run coverage run manage.py test
poetry run coverage report -m
poetry run python manage.py spectacular --validate --file /tmp/agenda.yml
```

Para testar sem PostgreSQL, execute `export USE_SQLITE=1` antes dos comandos. Para voltar ao PostgreSQL, use `unset USE_SQLITE`.

A suíte usa `APITestCase`. Para rodar só os testes de remarcação, filtro e demais operações de consultas, use `poetry run python manage.py test agenda.tests.ConsultaTests`.

A cada push ou pull request, o [GitHub Actions](.github/workflows/ci.yml) roda o Ruff, verifica migrações, executa os testes no PostgreSQL 17 e constrói a imagem Docker. A cobertura mínima é de 70% sobre `agenda` e `config`, sem contar testes, migrações e a entrada WSGI.

## Deploy e rollback propostos

O pipeline termina no build. Para publicar a API, a proposta é manter duas versões disponíveis durante a troca (blue/green).

1. Depois da aprovação na `main`, publicar a imagem com o SHA do commit e testar o CRUD em staging com dados fictícios. Staging e produção teriam bancos e segredos separados.
2. Em produção, fazer backup e subir a mesma imagem validada em staging, mantendo a versão anterior no ar. Rodar as migrações uma única vez. Se um campo precisar mudar de nome, por exemplo, manter a coluna antiga enquanto houver chance de voltar à versão anterior.
3. Conferir se `GET /consultas/` retorna `200` com token e `401` sem ele. Só então direcionar o tráfego à nova versão.
4. Se aumentarem os erros 5xx ou o tempo de resposta, apontar o balanceador de volta para a versão anterior e repetir os testes. Manter o banco atual para preservar consultas criadas durante a troca.

## Como integrar o Asaas

Uma falha de rede pode ocorrer depois que o provedor já criou uma cobrança. Repetir o pedido de imediato poderia cobrar duas vezes pela mesma consulta.

A proposta é gravar o agendamento e uma cobrança pendente na mesma transação. Um processo em segundo plano enviaria o valor e a divisão entre plataforma e profissional. Se a resposta demorar demais, ele buscaria a cobrança pela referência única antes de tentar novamente.

O pagamento só seria confirmado após validar a origem do webhook e conferir o valor. Eventos repetidos seriam ignorados. O primeiro teste em sandbox seria simular a perda da resposta e verificar se existe apenas uma cobrança. O cadastro financeiro e os percentuais de divisão ainda precisam ser definidos.

## Uso de IA e Refatoração

O Codex gerou a implementação inicial, os testes, a configuração e o README e participou da revisão. A primeira suíte juntava várias operações em um teste. Se a criação falhasse, a edição e a exclusão ficavam sem verificação. A refatoração separou esses cenários e acrescentou testes para a privacidade dos logs e o tratamento de erros internos.

Outra correção alinhou a ordenação dos modelos com a migração inicial após um ajuste sugerido pelo Ruff. A verificação com `makemigrations --check` passou.
