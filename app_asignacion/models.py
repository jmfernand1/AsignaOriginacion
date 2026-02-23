from django.db import models
from django.utils import timezone
from datetime import datetime
import hashlib


class Equipo(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    codigo_acceso = models.CharField(max_length=128)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Equipo"
        verbose_name_plural = "Equipos"

    def __str__(self):
        return self.nombre

    def set_codigo(self, raw_code):
        self.codigo_acceso = hashlib.sha256(raw_code.encode()).hexdigest()

    def check_codigo(self, raw_code):
        return self.codigo_acceso == hashlib.sha256(raw_code.encode()).hexdigest()


class Agente(models.Model):
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, null=True, blank=True, related_name='agentes')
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

    def __str__(self):
        return self.nombre


class TipoCaso(models.Model):
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, null=True, blank=True, related_name='tipos_caso')
    nombre = models.CharField(max_length=100, unique=True)
    prioridad_nivel = models.IntegerField(default=1, help_text="Mayor=mas prioridad")

    def __str__(self):
        return self.nombre


class Caso(models.Model):
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("asignado", "Asignado"),
        ("cerrado", "Cerrado")
    ]
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, null=True, blank=True, related_name='casos')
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
        return datetime.combine(self.fecha_ingreso, self.hora_ingreso)


class EjecucionAsignacion(models.Model):
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, null=True, blank=True)
    ejecutado_en = models.DateTimeField(auto_now_add=True)
    total_casos_considerados = models.IntegerField(default=0)
    total_asignados = models.IntegerField(default=0)
    total_pendientes_capacidad = models.IntegerField(default=0)

    class Meta:
        verbose_name = "Ejecucion de asignacion"
        verbose_name_plural = "Ejecuciones de asignacion"

    def __str__(self):
        return f"Ejecucion {self.id} - {self.ejecutado_en}"


class ArchivoEscaneo(models.Model):
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, related_name='archivos')
    nombre_archivo = models.CharField(max_length=255)
    archivo = models.FileField(upload_to='escaneos/')
    fecha_carga = models.DateTimeField(auto_now_add=True)
    num_registros = models.IntegerField(default=0)
    num_variables = models.IntegerField(default=0)

    class Meta:
        verbose_name = "Archivo de Escaneo"
        verbose_name_plural = "Archivos de Escaneo"
        ordering = ['-fecha_carga']

    def __str__(self):
        return f"{self.nombre_archivo} ({self.num_registros} registros)"


class VariableEscaneo(models.Model):
    TIPOS_DATO = [
        ("numerico", "Numerico"),
        ("texto", "Texto"),
        ("fecha", "Fecha"),
        ("booleano", "Booleano"),
        ("mixto", "Mixto"),
    ]
    archivo = models.ForeignKey(ArchivoEscaneo, on_delete=models.CASCADE, related_name='variables')
    nombre = models.CharField(max_length=200)
    tipo_dato = models.CharField(max_length=50, choices=TIPOS_DATO, default="texto")
    ejemplo_valores = models.TextField(blank=True, default="")
    valores_unicos = models.IntegerField(default=0)
    nulos_porcentaje = models.FloatField(default=0)
    min_valor = models.CharField(max_length=200, blank=True, default="")
    max_valor = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        verbose_name = "Variable de Escaneo"
        verbose_name_plural = "Variables de Escaneo"

    def __str__(self):
        return f"{self.nombre} ({self.tipo_dato})"


class ConfiguracionPeso(models.Model):
    equipo = models.ForeignKey(Equipo, on_delete=models.CASCADE, related_name='configuraciones')
    nombre = models.CharField(max_length=100)
    archivo = models.ForeignKey(ArchivoEscaneo, on_delete=models.SET_NULL, null=True, blank=True)
    activa = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    peso_vencido = models.FloatField(default=1000)
    peso_finmes_poliza = models.FloatField(default=300)
    peso_tipo_caso = models.FloatField(default=50)
    peso_antiguedad_hora = models.FloatField(default=1)

    class Meta:
        verbose_name = "Configuracion de Pesos"
        verbose_name_plural = "Configuraciones de Pesos"

    def __str__(self):
        return f"{self.nombre} - {self.equipo.nombre}"


class PesoVariable(models.Model):
    configuracion = models.ForeignKey(ConfiguracionPeso, on_delete=models.CASCADE, related_name='pesos_variables')
    variable = models.ForeignKey(VariableEscaneo, on_delete=models.CASCADE)
    peso = models.FloatField(default=0)
    activa = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Peso de Variable"
        verbose_name_plural = "Pesos de Variables"
        unique_together = ['configuracion', 'variable']

    def __str__(self):
        return f"{self.variable.nombre}: {self.peso}"
