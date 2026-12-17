import re
import unicodedata
from typing import ClassVar

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import models
from rest_framework import serializers

from .models import Consulta, Profissional


class TextoSimplesField(serializers.CharField):
    def to_internal_value(self, data):
        if not isinstance(data, str) or re.search(r"[<>\x00-\x1f\x7f]", data):
            raise serializers.ValidationError("Informe texto simples sem marcação.")
        return super().to_internal_value(unicodedata.normalize("NFC", data))


class ProfissionalSerializer(serializers.ModelSerializer):
    serializer_field_mapping: ClassVar[dict] = {
        **serializers.ModelSerializer.serializer_field_mapping,
        models.CharField: TextoSimplesField,
    }

    class Meta:
        model = Profissional
        fields = (
            "id",
            "nome_social",
            "profissao",
            "endereco",
            "contato",
        )

    def validate_contato(self, value):
        numero = re.sub(r"[ ()-]", "", value)
        if re.fullmatch(r"\+?[0-9]{10,15}", numero):
            return numero
        try:
            validate_email(value)
        except DjangoValidationError:
            raise serializers.ValidationError("Informe e-mail ou telefone com DDD.")
        return value


class ConsultaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Consulta
        fields = (
            "id",
            "data",
            "profissional",
        )
