from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import (
    CasoViewSet, AgenteViewSet, TipoCasoViewSet, EjecucionAsignacionViewSet,
    panel_asignacion, home, panel_casos_partial, ejecutar_asignacion_htmx,
    agente_list, agente_create, agente_edit, agente_delete,
    tipocaso_list, tipocaso_create, tipocaso_edit, tipocaso_delete,
    caso_list, caso_create, caso_edit, caso_delete,
    equipo_login, equipo_register, equipo_logout,
    escaneo_upload, escaneo_resultado, escaneo_list, escaneo_delete,
    configuracion_pesos_list, crear_configuracion_desde_archivo,
    configuracion_pesos_edit, configuracion_pesos_activar, configuracion_pesos_delete,
)

router = DefaultRouter()
router.register(r"casos", CasoViewSet, basename="caso")
router.register(r"agentes", AgenteViewSet, basename="agente")
router.register(r"tipos-caso", TipoCasoViewSet, basename="tipo-caso")
router.register(r"asignaciones", EjecucionAsignacionViewSet, basename="asignacion")

urlpatterns = [
    # API Routes
    path("api/", include(router.urls)),

    # Auth Equipo
    path("login/", equipo_login, name="equipo_login"),
    path("registro/", equipo_register, name="equipo_register"),
    path("logout/", equipo_logout, name="equipo_logout"),

    # Home
    path("", home, name="home"),

    # Panel de Asignacion
    path("panel/", panel_asignacion, name="panel_asignacion"),
    path("panel/casos-partial/", panel_casos_partial, name="panel_casos_partial"),
    path("panel/ejecutar/", ejecutar_asignacion_htmx, name="ejecutar_asignacion_htmx"),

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

    # Escaneo
    path("escaneo/", escaneo_upload, name="escaneo_upload"),
    path("escaneo/lista/", escaneo_list, name="escaneo_list"),
    path("escaneo/<int:pk>/", escaneo_resultado, name="escaneo_resultado"),
    path("escaneo/<int:pk>/eliminar/", escaneo_delete, name="escaneo_delete"),

    # Configuracion de Pesos
    path("pesos/", configuracion_pesos_list, name="configuracion_pesos_list"),
    path("pesos/crear-desde-archivo/<int:pk>/", crear_configuracion_desde_archivo, name="crear_configuracion_desde_archivo"),
    path("pesos/<int:pk>/editar/", configuracion_pesos_edit, name="configuracion_pesos_edit"),
    path("pesos/<int:pk>/activar/", configuracion_pesos_activar, name="configuracion_pesos_activar"),
    path("pesos/<int:pk>/eliminar/", configuracion_pesos_delete, name="configuracion_pesos_delete"),
]
