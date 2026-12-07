from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


class AgendaTests(APITestCase):
    def setUp(self):
        usuario = get_user_model().objects.create_user("equipe")
        token = Token.objects.create(user=usuario)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def profissional(self, nome):
        resposta = self.client.post("/api/profissionais/", {
            "nome_social": nome, "profissao": "Psicóloga", "endereco": "Rua A, 12",
            "contato": "agenda@example.org",
        }, format="json")
        self.assertEqual(resposta.status_code, 201)
        return resposta.data["id"]

    def test_crud_profissional(self):
        codigo = self.profissional("Dani")
        url = f"/api/profissionais/{codigo}/"
        self.assertEqual(self.client.get(url).data["nome_social"], "Dani")
        self.assertEqual(len(self.client.get("/api/profissionais/").data), 1)
        resposta = self.client.patch(url, {"nome_social": "Daniel"}, format="json")
        self.assertEqual(resposta.data["nome_social"], "Daniel")
        self.assertEqual(self.client.delete(url).status_code, 204)

    def test_consulta_e_filtro(self):
        primeiro = self.profissional("Dani")
        segundo = self.profissional("Alex")
        url = "/api/consultas/"
        for codigo in [primeiro, segundo]:
            resposta = self.client.post(url, {"profissional": codigo, "data": "2027-01-10T14:00:00Z"},
                                        format="json")
            self.assertEqual(resposta.status_code, 201)
        detalhe = f"{url}{resposta.data['id']}/"
        self.assertEqual(self.client.get(detalhe).data["profissional"], segundo)
        resultado = self.client.get(url, {"profissional": primeiro}).data
        self.assertEqual([item["profissional"] for item in resultado], [primeiro])
        self.assertEqual(self.client.delete(f"/api/profissionais/{segundo}/").status_code, 409)
        self.assertEqual(self.client.patch(detalhe, {"profissional": primeiro},
                                           format="json").data["profissional"], primeiro)
        self.assertEqual(self.client.delete(detalhe).status_code, 204)

    def test_erros(self):
        self.assertEqual(self.client.post("/api/profissionais/", {}, format="json").status_code, 400)
        resposta = self.client.post("/api/consultas/", {"data": "ontem", "profissional": 999},
                                    format="json")
        self.assertEqual(set(resposta.data), {"data", "profissional"})
        self.assertEqual(self.client.get("/api/consultas/?profissional=x").status_code, 400)
        self.client.credentials()
        self.assertEqual(self.client.get("/api/consultas/").status_code, 401)
