from rest_framework import serializers
from .models import Caso, Agente, TipoCaso, EjecucionAsignacion

class TipoCasoSerializer(serializers.ModelSerializer):
    class Meta: 
        model=TipoCaso; fields="__all__"

class AgenteSerializer(serializers.ModelSerializer):
    capacidad_disponible=serializers.IntegerField(read_only=True, source="capacidad disponible")

    class Meta: 
        model=Agente; fields=["id","nombre","capacidad_diaria","casos_asignados_hoy","activo","capacidad_disponible"]

class CasoSerializer(serializers.ModelSerializer):
    tipo_caso_nombre=serializers.CharField(source="tipo_caso.nombre", read_only=True)
    agente_nombre=serializers.CharField(source="agente_asignado.nombre", read_only=True)

    class Meta:
        model=Caso
        fields="__all__"

class EjecucionAsignacionSerializer(serializers.ModelSerializer):
    class Meta: 
        model=EjecucionAsignacion; fields="__all__"
