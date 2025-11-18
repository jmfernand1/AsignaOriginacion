from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import (
    CasoViewSet, AgenteViewSet, TipoCasoViewSet, EjecucionAsignacionViewSet,
    panel_asignacion, home,
    agente_list, agente_create, agente_edit, agente_delete,
    tipocaso_list, tipocaso_create, tipocaso_edit, tipocaso_delete,
    caso_list, caso_create, caso_edit, caso_delete
)

router=DefaultRouter()
router.register(r"casos", CasoViewSet, basename="caso")
router.register(r"agentes", AgenteViewSet, basename="agente")
router.register(r"tipos-caso", TipoCasoViewSet, basename="tipo-caso")
router.register(r"asignaciones", EjecucionAsignacionViewSet, basename="asignacion")

urlpatterns = [
    # API Routes
    path("api/", include(router.urls)),
    
    # Panel de Asignación
    path("panel/", panel_asignacion, name="panel_asignacion"),
    
    # Home
    path("", home, name="home"),
    
    # CRUD Agentes
    path("agentes/", agente_list, name="agente_list"),
    path("agentes/crear/", agente_create, name="agente_create"),
    path("agentes/<int:pk>/editar/", agente_edit, name="agente_edit"),
    path("agentes/<int:pk>/eliminar/", agente_delete, name="agente_delete"),
    
    # CRUD Tipos de Caso
    path("tipos-caso/", tipocaso_list, name="tipocaso_list"),
    path("tipos-caso/crear/", tipocaso_create, name="tipocaso_create"),
    path("tipos-caso/<int:pk>/editar/", tipocaso_edit, name="tipocaso_edit"),
    path("tipos-caso/<int:pk>/eliminar/", tipocaso_delete, name="tipocaso_delete"),
    
    # CRUD Casos
    path("casos/", caso_list, name="caso_list"),
    path("casos/crear/", caso_create, name="caso_create"),
    path("casos/<int:pk>/editar/", caso_edit, name="caso_edit"),
    path("casos/<int:pk>/eliminar/", caso_delete, name="caso_delete"),
]
