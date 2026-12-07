from django.db.models.deletion import ProtectedError
from rest_framework import status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Consulta, Profissional
from .views import ConsultaSerializer, ProfissionalSerializer


class ProfissionalController(viewsets.ModelViewSet):
    queryset = Profissional.objects.order_by("id")
    serializer_class = ProfissionalSerializer

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response({"detail": "Esse profissional ainda tem consultas."},
                            status=status.HTTP_409_CONFLICT)


class ConsultaController(viewsets.ModelViewSet):
    queryset = Consulta.objects.order_by("data", "id")
    serializer_class = ConsultaSerializer

    def get_queryset(self):
        consultas = super().get_queryset()
        codigo = self.request.query_params.get("profissional")
        if codigo is None or self.action != "list":
            return consultas
        try:
            profissional_id = int(codigo)
            if not 1 <= profissional_id <= 2**63 - 1:
                raise ValueError
        except ValueError:
            raise ValidationError({"profissional": "Informe um ID válido."}) from None
        return consultas.filter(profissional_id=profissional_id)
