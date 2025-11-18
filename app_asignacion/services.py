from datetime import datetime
from django.utils import timezone
from django.db import transaction
from .models import Caso, Agente, EjecucionAsignacion

PESO_VENCIDO=1000
PESO_FINMES_POLIZA=300
PESO_TIPO_CASO=50
PESO_ANTIGUEDAD_HORA=1

def calcular_score_caso(caso, ahora=None):
    if ahora is None:
        ahora = timezone.now()

    fecha_hora = datetime.combine(caso.fecha_ingreso, caso.hora_ingreso)
    fecha_hora = timezone.make_aware(fecha_hora)   # lo vuelve aware

    antiguedad = (ahora - fecha_hora).total_seconds() / 3600

    es_vencido = antiguedad > 24
    dia_mes = caso.fecha_ingreso.day
    es_fin_mes = dia_mes >= 26

    tiene_poliza = bool(caso.poliza)

    prioridad_tipo = caso.tipo_caso.prioridad_nivel if caso.tipo_caso else 1

    score = 0
    if es_vencido: 
        score += PESO_VENCIDO
    if es_fin_mes and tiene_poliza: 
        score += PESO_FINMES_POLIZA

    score += prioridad_tipo*PESO_TIPO_CASO
    score += antiguedad*PESO_ANTIGUEDAD_HORA
    return dict(score=score, 
                antiguedad_horas=antiguedad,
                es_vencido=es_vencido, 
                es_fin_de_mes=es_fin_mes,
                tiene_poliza=tiene_poliza)

@transaction.atomic
def ejecutar_asignacion(ahora=None) -> EjecucionAsignacion:
    
    if ahora is None:
        ahora=timezone.now()

    agentes=list(Agente.objects.filter(activo=True))
    for ag in agentes: 
        ag.reset_if_new_day()

    casos=list(Caso.objects.filter(estado="pendiente").select_related("tipo_caso"))

    for c in casos:
        calc=calcular_score_caso(c, ahora)
        for k,v in calc.items(): setattr(c,k,v)
    casos.sort(key=lambda x:(x.score,x.antiguedad_horas), reverse=True)
    total_asig=0; total_pend=0
    for c in casos:
        disp=[a for a in agentes if a.capacidad_disponible>0]
        if not disp:
            total_pend+=1; continue
        ag=max(disp, key=lambda a:a.capacidad_disponible)
        c.agente_asignado=ag; c.estado="asignado"; c.fecha_asignacion=ahora
        ag.casos_asignados_hoy+=1
        total_asig+=1
    for c in casos: c.save()
    for a in agentes: a.save()
    return EjecucionAsignacion.objects.create(
        total_casos_considerados=len(casos),
        total_asignados=total_asig,
        total_pendientes_capacidad=total_pend)
