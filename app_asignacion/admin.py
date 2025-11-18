from django.contrib import admin
from .models import Agente, Caso, TipoCaso, EjecucionAsignacion

admin.site.register(Agente)
admin.site.register(Caso)
admin.site.register(TipoCaso)
admin.site.register(EjecucionAsignacion)

# Register your models here.
