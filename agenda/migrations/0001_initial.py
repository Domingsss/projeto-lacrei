from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(name="Profissional", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("nome_social", models.CharField(max_length=150)),
            ("profissao", models.CharField(max_length=100)),
            ("endereco", models.CharField(max_length=250)),
            ("contato", models.CharField(max_length=120)),
        ]),
        migrations.CreateModel(name="Consulta", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("data", models.DateTimeField()),
            ("profissional", models.ForeignKey(on_delete=models.PROTECT, related_name="consultas",
                                               to="agenda.profissional")),
        ]),
    ]
