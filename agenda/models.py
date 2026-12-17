from django.db import models


class Profissional(models.Model):
    nome_social = models.CharField(max_length=150)
    profissao = models.CharField(max_length=100)
    endereco = models.CharField(max_length=255)
    contato = models.CharField(max_length=254)

    class Meta:
        ordering = ("id",)


class Consulta(models.Model):
    data = models.DateTimeField()
    profissional = models.ForeignKey(
        Profissional, on_delete=models.PROTECT, related_name="consultas"
    )

    class Meta:
        ordering = (
            "data",
            "id",
        )
        indexes = (models.Index(fields=["profissional", "data"]),)
