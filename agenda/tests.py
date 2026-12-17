from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Consulta, Profissional

DADOS_PROFISSIONAL = {
    "nome_social": "Alex",
    "profissao": "Psicologia",
    "endereco": "Rua A, 10",
    "contato": "alex@example.org",
}
HORARIO = "2027-03-01T10:00:00-03:00"


class AgendaTestCase(APITestCase):
    def setUp(self):
        usuario = get_user_model().objects.create_user(username="teste")
        token = Token.objects.create(user=usuario)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        self.profissional = Profissional.objects.create(**DADOS_PROFISSIONAL)


class ProfissionalTests(AgendaTestCase):
    def setUp(self):
        super().setUp()
        self.detalhe = f"/profissionais/{self.profissional.pk}/"

    def test_cadastro_remove_espacos_do_nome_social(self):
        dados = {**DADOS_PROFISSIONAL, "nome_social": "  Júlia  "}
        resposta = self.client.post("/profissionais/", dados, format="json")
        self.assertEqual(resposta.status_code, 201)
        cadastro = Profissional.objects.get(pk=resposta.data["id"])
        self.assertEqual(cadastro.nome_social, "Júlia")

    def test_lista_e_detalhe_retornam_o_mesmo_cadastro(self):
        lista = self.client.get("/profissionais/").json()
        detalhe = self.client.get(self.detalhe).json()
        self.assertEqual(detalhe, {"id": self.profissional.pk, **DADOS_PROFISSIONAL})
        self.assertEqual(lista["results"], [detalhe])

    def test_substitui_cadastro(self):
        dados = {**DADOS_PROFISSIONAL, "endereco": "Rua B, 50"}
        resposta = self.client.put(self.detalhe, dados, format="json")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), {"id": self.profissional.pk, **dados})

    def test_atualiza_apenas_o_contato_e_normaliza_telefone(self):
        resposta = self.client.patch(
            self.detalhe, {"contato": "(11) 90000-0000"}, format="json"
        )
        self.assertEqual(resposta.status_code, 200)
        self.profissional.refresh_from_db()
        self.assertEqual(self.profissional.contato, "11900000000")
        self.assertEqual(self.profissional.nome_social, "Alex")

    def test_exclui_profissional_sem_consultas(self):
        self.assertEqual(self.client.delete(self.detalhe).status_code, 204)
        self.assertEqual(self.client.get(self.detalhe).status_code, 404)

    def test_exclusao_com_consulta_preserva_os_dois_registros(self):
        consulta = Consulta.objects.create(data=HORARIO, profissional=self.profissional)
        self.assertEqual(self.client.delete(self.detalhe).status_code, 409)
        self.assertEqual(self.client.get(self.detalhe).status_code, 200)
        self.assertTrue(Consulta.objects.filter(pk=consulta.pk).exists())

    def test_exige_todos_os_campos(self):
        resposta = self.client.post("/profissionais/", {}, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(set(resposta.json()), set(DADOS_PROFISSIONAL))

    def test_indica_o_campo_invalido(self):
        for campo, valor in [
            ("nome_social", "<b>"),
            ("contato", "x"),
            ("endereco", " "),
            ("profissao", 123),
        ]:
            with self.subTest(campo=campo):
                dados = {**DADOS_PROFISSIONAL, campo: valor}
                resposta = self.client.post("/profissionais/", dados, format="json")
                self.assertEqual(resposta.status_code, 400)
                self.assertIn(campo, resposta.json())


class ConsultaTests(AgendaTestCase):
    def setUp(self):
        super().setUp()
        self.consulta = Consulta.objects.create(
            data=HORARIO, profissional=self.profissional
        )
        self.detalhe = f"/consultas/{self.consulta.pk}/"

    def test_agenda_e_busca_por_id(self):
        dados = {
            "data": "2027-03-02T09:00:00-03:00",
            "profissional": self.profissional.pk,
        }
        resposta = self.client.post("/consultas/", dados, format="json")
        self.assertEqual(resposta.status_code, 201)
        consulta_id = resposta.data["id"]
        detalhe = self.client.get(f"/consultas/{consulta_id}/")
        self.assertEqual(detalhe.json(), {"id": consulta_id, **dados})

    def test_filtra_por_profissional_em_ordem_cronologica(self):
        outro = Profissional.objects.create(**DADOS_PROFISSIONAL)
        Consulta.objects.create(data=HORARIO, profissional=outro)
        anterior = Consulta.objects.create(
            data="2027-02-28T09:00:00-03:00", profissional=self.profissional
        )
        self.assertEqual(self.client.get("/consultas/").json()["count"], 3)
        resposta = self.client.get(
            "/consultas/", {"profissional": self.profissional.pk}
        )
        ids = [consulta["id"] for consulta in resposta.json()["results"]]
        self.assertEqual(ids, [anterior.pk, self.consulta.pk])

    def test_transfere_consulta_para_outro_profissional(self):
        outro = Profissional.objects.create(**DADOS_PROFISSIONAL)
        dados = {"data": HORARIO, "profissional": outro.pk}
        resposta = self.client.put(self.detalhe, dados, format="json")
        self.assertEqual(resposta.status_code, 200)
        self.consulta.refresh_from_db()
        self.assertEqual(self.consulta.profissional, outro)

    def test_remarca_sem_trocar_profissional(self):
        horario = "2027-03-01T11:00:00-03:00"
        resposta = self.client.patch(self.detalhe, {"data": horario}, format="json")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.data["data"], horario)
        self.assertEqual(resposta.data["profissional"], self.profissional.pk)

    def test_exclui_consulta(self):
        self.assertEqual(self.client.delete(self.detalhe).status_code, 204)
        self.assertEqual(self.client.get(self.detalhe).status_code, 404)

    def test_exige_data_e_profissional(self):
        resposta = self.client.post("/consultas/", {}, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(set(resposta.json()), {"data", "profissional"})

    def test_rejeita_data_invalida_ou_profissional_inexistente(self):
        for campo, valor in [
            ("data", "ontem"),
            ("profissional", self.profissional.pk + 1),
        ]:
            with self.subTest(campo=campo):
                resposta = self.client.patch(
                    self.detalhe, {campo: valor}, format="json"
                )
                self.assertEqual(resposta.status_code, 400)
                self.assertIn(campo, resposta.json())

    def test_rejeita_filtro_invalido(self):
        for valor in ["1 OR 1=1", "0", "", str(2**63), "9" * 20]:
            with self.subTest(valor=valor):
                resposta = self.client.get("/consultas/", {"profissional": valor})
                self.assertEqual(resposta.status_code, 400)
                self.assertIn("profissional", resposta.json())


class AcessoTests(AgendaTestCase):
    def test_exige_token_valido(self):
        for header in ["", "Token invalido"]:
            self.client.credentials(HTTP_AUTHORIZATION=header)
            for url in ["/profissionais/", "/consultas/", "/schema/"]:
                with self.subTest(url=url, header=header):
                    self.assertEqual(self.client.get(url).status_code, 401)

    def test_rota_inexistente_retorna_json(self):
        resposta = self.client.get("/ausente/")
        self.assertEqual(resposta.status_code, 404)
        self.assertEqual(resposta.json()["detail"], "Rota inexistente.")

    @override_settings(CORS_ALLOWED_ORIGINS=["https://app.example.org"])
    def test_cors_libera_apenas_a_origem_configurada(self):
        header = "Access-Control-Allow-Origin"
        origem = "https://app.example.org"
        permitida = self.client.get("/consultas/", HTTP_ORIGIN=origem)
        bloqueada = self.client.get(
            "/consultas/", HTTP_ORIGIN="https://outra.example.org"
        )
        self.assertEqual(permitida[header], origem)
        self.assertNotIn(header, bloqueada)

    def test_schema_documenta_as_duas_rotas(self):
        rotas = self.client.get("/schema/").json()["paths"]
        self.assertIn("/consultas/", rotas)
        self.assertIn("/profissionais/", rotas)

    def test_log_de_erro_omite_parametros_e_token(self):
        with self.assertLogs("agenda.access", level="WARNING") as logs:
            self.client.get("/consultas/", {"profissional": "alex@example.org"})
        registro = logs.output[0]
        self.assertIn("status=400", registro)
        self.assertNotIn("alex@example.org", registro)
        self.assertNotIn(Token.objects.get().key, registro)

    @patch(
        "agenda.views.ConsultaViewSet.list", side_effect=RuntimeError("falha interna")
    )
    def test_erro_interno_registra_status_sem_expor_excecao(self, _list):
        self.client.raise_request_exception = False
        with self.assertLogs("agenda.access", level="ERROR") as logs:
            resposta = self.client.get("/consultas/")
        self.assertEqual(resposta.status_code, 500)
        self.assertEqual(resposta.json(), {"detail": "Erro interno."})
        self.assertIn("status=500", logs.output[0])
