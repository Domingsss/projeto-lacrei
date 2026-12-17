\set ON_ERROR_STOP on
BEGIN;
SET LOCAL TIME ZONE 'America/Sao_Paulo';

SELECT current_database() AS banco, current_setting('server_version') AS versao;

INSERT INTO agenda_profissional (nome_social, profissao, endereco, contato)
VALUES ('Alex Teste', 'Psicologia', 'Rua A, 10', 'alex@example.org')
RETURNING id AS profissional_id \gset

INSERT INTO agenda_consulta (data, profissional_id)
VALUES ('2027-03-01 10:00:00-03', :profissional_id)
RETURNING id AS consulta_id \gset

SELECT c.id AS consulta, c.data, p.id AS profissional, p.nome_social
FROM agenda_consulta c
JOIN agenda_profissional p ON p.id = c.profissional_id
WHERE c.id = :consulta_id AND p.id = :profissional_id;

ROLLBACK;
