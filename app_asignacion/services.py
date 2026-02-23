from datetime import datetime
from django.utils import timezone
from django.db import transaction
from .models import Caso, Agente, EjecucionAsignacion

PESO_VENCIDO_DEFAULT = 1000
PESO_FINMES_POLIZA_DEFAULT = 300
PESO_TIPO_CASO_DEFAULT = 50
PESO_ANTIGUEDAD_HORA_DEFAULT = 1


def calcular_score_caso(caso, ahora=None, pesos=None):
    if ahora is None:
        ahora = timezone.now()

    if pesos is None:
        pesos = {}

    peso_vencido = pesos.get('peso_vencido', PESO_VENCIDO_DEFAULT)
    peso_finmes_poliza = pesos.get('peso_finmes_poliza', PESO_FINMES_POLIZA_DEFAULT)
    peso_tipo_caso = pesos.get('peso_tipo_caso', PESO_TIPO_CASO_DEFAULT)
    peso_antiguedad_hora = pesos.get('peso_antiguedad_hora', PESO_ANTIGUEDAD_HORA_DEFAULT)

    fecha_hora = datetime.combine(caso.fecha_ingreso, caso.hora_ingreso)
    fecha_hora = timezone.make_aware(fecha_hora)

    antiguedad = (ahora - fecha_hora).total_seconds() / 3600

    es_vencido = antiguedad > 24
    dia_mes = caso.fecha_ingreso.day
    es_fin_mes = dia_mes >= 26

    tiene_poliza = bool(caso.poliza)

    prioridad_tipo = caso.tipo_caso.prioridad_nivel if caso.tipo_caso else 1

    score = 0
    if es_vencido:
        score += peso_vencido
    if es_fin_mes and tiene_poliza:
        score += peso_finmes_poliza

    score += prioridad_tipo * peso_tipo_caso
    score += antiguedad * peso_antiguedad_hora

    return dict(
        score=score,
        antiguedad_horas=antiguedad,
        es_vencido=es_vencido,
        es_fin_de_mes=es_fin_mes,
        tiene_poliza=tiene_poliza,
    )


@transaction.atomic
def ejecutar_asignacion(ahora=None, equipo=None, pesos=None) -> EjecucionAsignacion:
    if ahora is None:
        ahora = timezone.now()

    agente_filter = {'activo': True}
    caso_filter = {'estado': 'pendiente'}

    if equipo:
        agente_filter['equipo'] = equipo
        caso_filter['equipo'] = equipo

    agentes = list(Agente.objects.filter(**agente_filter))
    for ag in agentes:
        ag.reset_if_new_day()

    casos = list(Caso.objects.filter(**caso_filter).select_related("tipo_caso"))

    for c in casos:
        calc = calcular_score_caso(c, ahora, pesos=pesos)
        for k, v in calc.items():
            setattr(c, k, v)

    casos.sort(key=lambda x: (x.score, x.antiguedad_horas), reverse=True)

    total_asig = 0
    total_pend = 0

    for c in casos:
        disp = [a for a in agentes if a.capacidad_disponible > 0]
        if not disp:
            total_pend += 1
            continue
        ag = max(disp, key=lambda a: a.capacidad_disponible)
        c.agente_asignado = ag
        c.estado = "asignado"
        c.fecha_asignacion = ahora
        ag.casos_asignados_hoy += 1
        total_asig += 1

    for c in casos:
        c.save()
    for a in agentes:
        a.save()

    return EjecucionAsignacion.objects.create(
        equipo=equipo,
        total_casos_considerados=len(casos),
        total_asignados=total_asig,
        total_pendientes_capacidad=total_pend,
    )
