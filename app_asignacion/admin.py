from django.contrib import admin
from .models import (
    Equipo, Agente, Caso, TipoCaso, EjecucionAsignacion,
    ArchivoEscaneo, VariableEscaneo, ConfiguracionPeso, PesoVariable
)

admin.site.register(Equipo)
admin.site.register(Agente)
admin.site.register(Caso)
admin.site.register(TipoCaso)
admin.site.register(EjecucionAsignacion)
admin.site.register(ArchivoEscaneo)
admin.site.register(VariableEscaneo)
admin.site.register(ConfiguracionPeso)
admin.site.register(PesoVariable)
