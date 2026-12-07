from django.db import models


class Profissional(models.Model):
    nome_social = models.CharField(max_length=150)
    profissao = models.CharField(max_length=100)
    endereco = models.CharField(max_length=250)
    contato = models.CharField(max_length=120)


class Consulta(models.Model):
    data = models.DateTimeField()
    # Assim a gente evita apagar o histórico ao excluir um profissional.
    profissional = models.ForeignKey(Profissional, on_delete=models.PROTECT, related_name="consultas")
