from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Caso, Agente, TipoCaso, EjecucionAsignacion
from .serializers import CasoSerializer, AgenteSerializer, TipoCasoSerializer, EjecucionAsignacionSerializer
from .services import ejecutar_asignacion
from django.shortcuts import render

class TipoCasoViewSet(viewsets.ModelViewSet):
    queryset=TipoCaso.objects.all()
    serializer_class=TipoCasoSerializer

class AgenteViewSet(viewsets.ModelViewSet):
    queryset=Agente.objects.all().order_by("nombre")
    serializer_class=AgenteSerializer

class CasoViewSet(viewsets.ModelViewSet):
    queryset=Caso.objects.all().select_related("tipo_caso", "agente_asignado")
    serializer_class=CasoSerializer

    @action(detail=False, methods=["post"])
    def bulk_upsert(self, request):

        data=request.data
        created=0; updated=0
        for item in data:
            obj,was_created=Caso.objects.update_or_create(
                id_caso=item["id_caso"],
                defaults=item
            )
            if was_created: created+=1
            else: updated+=1
        return Response({"created":created,"updated":updated})

class EjecucionAsignacionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = EjecucionAsignacion.objects.all()
    serializer_class = EjecucionAsignacionSerializer

    @action(detail=False, methods=["post"])
    def run(self, request):
        ejec=ejecutar_asignacion()
        return Response(EjecucionAsignacionSerializer(ejec).data)
    
def panel_asignacion(request):
    return render(request, "app_asignacion/panel_asignacion.html")

