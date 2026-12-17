from django.http import JsonResponse
from django.urls import path
from drf_spectacular.views import SpectacularJSONAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.routers import SimpleRouter

from agenda.views import ConsultaViewSet, ProfissionalViewSet

router = SimpleRouter()
router.register("profissionais", ProfissionalViewSet)
router.register("consultas", ConsultaViewSet)
urlpatterns = [
    path(
        "schema/", SpectacularJSONAPIView.as_view(permission_classes=[IsAuthenticated])
    )
] + router.urls


def error_handler(status, detail):
    def respond(request, exception=None):
        return JsonResponse({"detail": detail}, status=status)

    return respond


handler400 = error_handler(400, "Requisição inválida.")
handler403 = error_handler(403, "Acesso negado.")
handler404 = error_handler(404, "Rota inexistente.")
handler500 = error_handler(500, "Erro interno.")
