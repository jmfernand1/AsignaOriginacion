from django.db import models
from django.utils import timezone
from datetime import datetime

class Agente(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    capacidad_diaria = models.PositiveIntegerField(help_text="Casos que puede atender en un dia")
    casos_asignados_hoy = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)
    fecha_ultima_reseteo = models.DateField(null=True, blank=True)

    @property
    def capacidad_disponible(self):
        return max(self.capacidad_diaria - self.casos_asignados_hoy, 0)

    def reset_if_new_day(self):
        hoy = timezone.localdate()
        if self.fecha_ultima_reseteo != hoy:
            self.casos_asignados_hoy = 0
            self.fecha_ultima_reseteo = hoy
            self.save()

class TipoCaso(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    prioridad_nivel = models.IntegerField(default=1, help_text="Mayor=mas prioridad")

class Caso(models.Model):
    ESTADOS = [
        ("pendiente","Pendiente"),
        ("asignado","Asignado"),
        ("cerrado","Cerrado")
    ]
    id_caso = models.CharField(max_length=50, unique=True)
    fecha_ingreso = models.DateField()
    hora_ingreso = models.TimeField()
    tipo_caso = models.ForeignKey(TipoCaso, on_delete=models.SET_NULL, null=True)
    poliza = models.CharField(max_length=100, null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default="pendiente")

    agente_asignado = models.ForeignKey(Agente, null=True, blank=True, on_delete=models.SET_NULL)
    fecha_asignacion = models.DateTimeField(null=True, blank=True)

    score = models.FloatField(default=0)
    antiguedad_horas = models.FloatField(default=0)
    es_vencido = models.BooleanField(default=False)
    es_fin_de_mes = models.BooleanField(default=False)
    tiene_poliza = models.BooleanField(default=False)

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateField(auto_now=True)

    class Meta:
        verbose_name = "Caso"
        verbose_name_plural = "Casos"

    def __str__(self):
        return f"{self.id_caso} - {self.tipo_caso} - {self.estado}"
    
    @property
    def fecha_hora_ingreso(self):
        from datetime import datetime
        return datetime.combine(self.fecha_ingreso, self.hora_ingreso)

class EjecucionAsignacion(models.Model):
    ejecutado_en = models.DateTimeField(auto_now_add=True)
    total_casos_considerados = models.IntegerField(default=0)
    total_asignados = models.IntegerField(default=0)
    total_pendientes_capacidad = models.IntegerField(default=0)

    class Meta:
        verbose_name = "Ejecucion de asignacion"
        verbose_name_plural = "Ejecucuciones de asignacion"
    
    def __str__(self):
        return f"Ejecucion {self.id} - {self.ejecutado_en}"
