from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Caso, Agente, TipoCaso, EjecucionAsignacion
from .serializers import CasoSerializer, AgenteSerializer, TipoCasoSerializer, EjecucionAsignacionSerializer
from .services import ejecutar_asignacion
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy

# ============= API ViewSets =============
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

# ============= Vistas de Interfaz Web =============
def panel_asignacion(request):
    return render(request, "app_asignacion/panel_asignacion.html")

def home(request):
    """Vista principal con dashboard"""
    total_agentes = Agente.objects.filter(activo=True).count()
    total_casos = Caso.objects.count()
    casos_pendientes = Caso.objects.filter(estado="pendiente").count()
    casos_asignados = Caso.objects.filter(estado="asignado").count()
    
    context = {
        'total_agentes': total_agentes,
        'total_casos': total_casos,
        'casos_pendientes': casos_pendientes,
        'casos_asignados': casos_asignados,
    }
    return render(request, 'app_asignacion/home.html', context)

# ============= CRUD Agentes =============
def agente_list(request):
    agentes = Agente.objects.all().order_by('-activo', 'nombre')
    return render(request, 'app_asignacion/agente_list.html', {'agentes': agentes})

def agente_create(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        capacidad_diaria = request.POST.get('capacidad_diaria')
        activo = request.POST.get('activo') == 'on'
        
        Agente.objects.create(
            nombre=nombre,
            capacidad_diaria=capacidad_diaria,
            activo=activo
        )
        messages.success(request, 'Agente creado exitosamente')
        return redirect('agente_list')
    
    return render(request, 'app_asignacion/agente_form.html', {'action': 'Crear'})

def agente_edit(request, pk):
    agente = get_object_or_404(Agente, pk=pk)
    
    if request.method == 'POST':
        agente.nombre = request.POST.get('nombre')
        agente.capacidad_diaria = request.POST.get('capacidad_diaria')
        agente.activo = request.POST.get('activo') == 'on'
        agente.save()
        messages.success(request, 'Agente actualizado exitosamente')
        return redirect('agente_list')
    
    return render(request, 'app_asignacion/agente_form.html', {
        'agente': agente, 
        'action': 'Editar'
    })

def agente_delete(request, pk):
    agente = get_object_or_404(Agente, pk=pk)
    if request.method == 'POST':
        agente.delete()
        messages.success(request, 'Agente eliminado exitosamente')
        return redirect('agente_list')
    return render(request, 'app_asignacion/agente_confirm_delete.html', {'agente': agente})

# ============= CRUD TipoCaso =============
def tipocaso_list(request):
    tipos = TipoCaso.objects.all().order_by('-prioridad_nivel', 'nombre')
    return render(request, 'app_asignacion/tipocaso_list.html', {'tipos': tipos})

def tipocaso_create(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        prioridad_nivel = request.POST.get('prioridad_nivel')
        
        TipoCaso.objects.create(
            nombre=nombre,
            prioridad_nivel=prioridad_nivel
        )
        messages.success(request, 'Tipo de caso creado exitosamente')
        return redirect('tipocaso_list')
    
    return render(request, 'app_asignacion/tipocaso_form.html', {'action': 'Crear'})

def tipocaso_edit(request, pk):
    tipo = get_object_or_404(TipoCaso, pk=pk)
    
    if request.method == 'POST':
        tipo.nombre = request.POST.get('nombre')
        tipo.prioridad_nivel = request.POST.get('prioridad_nivel')
        tipo.save()
        messages.success(request, 'Tipo de caso actualizado exitosamente')
        return redirect('tipocaso_list')
    
    return render(request, 'app_asignacion/tipocaso_form.html', {
        'tipo': tipo,
        'action': 'Editar'
    })

def tipocaso_delete(request, pk):
    tipo = get_object_or_404(TipoCaso, pk=pk)
    if request.method == 'POST':
        tipo.delete()
        messages.success(request, 'Tipo de caso eliminado exitosamente')
        return redirect('tipocaso_list')
    return render(request, 'app_asignacion/tipocaso_confirm_delete.html', {'tipo': tipo})

# ============= CRUD Casos =============
def caso_list(request):
    estado_filter = request.GET.get('estado', '')
    casos = Caso.objects.select_related('tipo_caso', 'agente_asignado').all()
    
    if estado_filter:
        casos = casos.filter(estado=estado_filter)
    
    casos = casos.order_by('-fecha_ingreso', '-hora_ingreso')
    return render(request, 'app_asignacion/caso_list.html', {
        'casos': casos,
        'estado_filter': estado_filter
    })

def caso_create(request):
    if request.method == 'POST':
        id_caso = request.POST.get('id_caso')
        fecha_ingreso = request.POST.get('fecha_ingreso')
        hora_ingreso = request.POST.get('hora_ingreso')
        tipo_caso_id = request.POST.get('tipo_caso')
        poliza = request.POST.get('poliza', '')
        
        tipo_caso = get_object_or_404(TipoCaso, pk=tipo_caso_id) if tipo_caso_id else None
        
        Caso.objects.create(
            id_caso=id_caso,
            fecha_ingreso=fecha_ingreso,
            hora_ingreso=hora_ingreso,
            tipo_caso=tipo_caso,
            poliza=poliza,
            tiene_poliza=bool(poliza)
        )
        messages.success(request, 'Caso creado exitosamente')
        return redirect('caso_list')
    
    tipos = TipoCaso.objects.all()
    return render(request, 'app_asignacion/caso_form.html', {
        'action': 'Crear',
        'tipos': tipos
    })

def caso_edit(request, pk):
    caso = get_object_or_404(Caso, pk=pk)
    
    if request.method == 'POST':
        caso.id_caso = request.POST.get('id_caso')
        caso.fecha_ingreso = request.POST.get('fecha_ingreso')
        caso.hora_ingreso = request.POST.get('hora_ingreso')
        tipo_caso_id = request.POST.get('tipo_caso')
        caso.tipo_caso = get_object_or_404(TipoCaso, pk=tipo_caso_id) if tipo_caso_id else None
        caso.poliza = request.POST.get('poliza', '')
        caso.tiene_poliza = bool(caso.poliza)
        caso.estado = request.POST.get('estado')
        caso.save()
        messages.success(request, 'Caso actualizado exitosamente')
        return redirect('caso_list')
    
    tipos = TipoCaso.objects.all()
    return render(request, 'app_asignacion/caso_form.html', {
        'caso': caso,
        'action': 'Editar',
        'tipos': tipos
    })

def caso_delete(request, pk):
    caso = get_object_or_404(Caso, pk=pk)
    if request.method == 'POST':
        caso.delete()
        messages.success(request, 'Caso eliminado exitosamente')
        return redirect('caso_list')
    return render(request, 'app_asignacion/caso_confirm_delete.html', {'caso': caso})

