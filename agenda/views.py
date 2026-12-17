from django.db.models.deletion import ProtectedError
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.viewsets import ModelViewSet

from .models import Consulta, Profissional
from .serializers import ConsultaSerializer, ProfissionalSerializer


class ProfissionalComConsultas(APIException):
    status_code = 409
    default_detail = "Há consultas vinculadas a esta pessoa profissional."


class ProfissionalViewSet(ModelViewSet):
    queryset = Profissional.objects.all()
    serializer_class = ProfissionalSerializer

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise ProfissionalComConsultas() from exc


@extend_schema_view(
    list=extend_schema(parameters=[OpenApiParameter("profissional", int)])
)
class ConsultaViewSet(ModelViewSet):
    queryset = Consulta.objects.all()
    serializer_class = ConsultaSerializer

    def get_queryset(self):
        consultas = super().get_queryset()
        profissional_id = self.request.query_params.get("profissional")
        if self.action != "list" or profissional_id is None:
            return consultas

        # BigAutoField usa um inteiro de 64 bits com sinal.
        if not (
            profissional_id.isdecimal()
            and len(profissional_id) <= 19
            and 0 < int(profissional_id) < 2**63
        ):
            raise ValidationError({"profissional": "Informe um ID positivo válido."})
        return consultas.filter(profissional_id=profissional_id)
