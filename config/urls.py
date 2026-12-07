from django.http import JsonResponse
from django.urls import include, path
from rest_framework.routers import SimpleRouter

from agenda.controllers import ConsultaController, ProfissionalController

router = SimpleRouter()
router.register("profissionais", ProfissionalController)
router.register("consultas", ConsultaController)
urlpatterns = [path("api/", include(router.urls))]


def erro_404(request, exception):
    return JsonResponse({"detail": "Rota não encontrada."}, status=404)


def erro_500(request):
    return JsonResponse({"detail": "Erro interno."}, status=500)


handler404 = erro_404
handler500 = erro_500
handler400 = "rest_framework.exceptions.bad_request"
