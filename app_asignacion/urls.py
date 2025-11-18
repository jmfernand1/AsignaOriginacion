from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import CasoViewSet, AgenteViewSet, TipoCasoViewSet, EjecucionAsignacionViewSet, panel_asignacion

router=DefaultRouter()
router.register(r"casos", CasoViewSet, basename="caso")
router.register(r"agentes", AgenteViewSet, basename="agente")
router.register(r"tipos-caso", TipoCasoViewSet, basename="tipo-caso")
router.register(r"asignaciones", EjecucionAsignacionViewSet, basename="asignacion")

urlpatterns = [
    path("api/", include(router.urls)),
    path("panel/", panel_asignacion, name="panel_asignacion"),
]
