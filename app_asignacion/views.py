import pandas as pd
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import (
    Caso, Agente, TipoCaso, EjecucionAsignacion, Equipo,
    ArchivoEscaneo, VariableEscaneo, ConfiguracionPeso, PesoVariable
)
from .serializers import CasoSerializer, AgenteSerializer, TipoCasoSerializer, EjecucionAsignacionSerializer
from .services import ejecutar_asignacion
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import HttpResponse
from functools import wraps


# ============= Autenticacion de Equipo =============

def get_equipo(request):
    equipo_id = request.session.get('equipo_id')
    if equipo_id:
        try:
            return Equipo.objects.get(id=equipo_id, activo=True)
        except Equipo.DoesNotExist:
            pass
    return None


def equipo_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        equipo = get_equipo(request)
        if not equipo:
            return redirect('equipo_login')
        request.equipo = equipo
        return view_func(request, *args, **kwargs)
    return wrapper


def equipo_context(request):
    return {'equipo': get_equipo(request)}


def equipo_login(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        codigo = request.POST.get('codigo', '')
        try:
            equipo = Equipo.objects.get(nombre=nombre, activo=True)
            if equipo.check_codigo(codigo):
                request.session['equipo_id'] = equipo.id
                return redirect('home')
            else:
                return render(request, 'app_asignacion/login.html', {
                    'error': 'Codigo de acceso incorrecto',
                    'nombre_value': nombre,
                })
        except Equipo.DoesNotExist:
            return render(request, 'app_asignacion/login.html', {
                'error': 'Equipo no encontrado',
                'nombre_value': nombre,
            })
    return render(request, 'app_asignacion/login.html')


def equipo_register(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        codigo = request.POST.get('codigo', '')
        codigo_confirm = request.POST.get('codigo_confirm', '')

        if not nombre or not codigo:
            return render(request, 'app_asignacion/register.html', {
                'error': 'Todos los campos son obligatorios',
                'nombre_value': nombre,
            })
        if codigo != codigo_confirm:
            return render(request, 'app_asignacion/register.html', {
                'error': 'Los codigos no coinciden',
                'nombre_value': nombre,
            })
        if Equipo.objects.filter(nombre=nombre).exists():
            return render(request, 'app_asignacion/register.html', {
                'error': 'Ya existe un equipo con ese nombre',
                'nombre_value': nombre,
            })

        equipo = Equipo(nombre=nombre)
        equipo.set_codigo(codigo)
        equipo.save()

        ConfiguracionPeso.objects.create(
            equipo=equipo,
            nombre="Configuracion por defecto",
            activa=True,
        )

        request.session['equipo_id'] = equipo.id
        messages.success(request, f'Equipo "{nombre}" creado exitosamente')
        return redirect('home')

    return render(request, 'app_asignacion/register.html')


def equipo_logout(request):
    request.session.flush()
    return redirect('equipo_login')


# ============= API ViewSets =============
class TipoCasoViewSet(viewsets.ModelViewSet):
    queryset = TipoCaso.objects.all()
    serializer_class = TipoCasoSerializer


class AgenteViewSet(viewsets.ModelViewSet):
    queryset = Agente.objects.all().order_by("nombre")
    serializer_class = AgenteSerializer


class CasoViewSet(viewsets.ModelViewSet):
    queryset = Caso.objects.all().select_related("tipo_caso", "agente_asignado")
    serializer_class = CasoSerializer

    @action(detail=False, methods=["post"])
    def bulk_upsert(self, request):
        data = request.data
        created = 0
        updated = 0
        for item in data:
            obj, was_created = Caso.objects.update_or_create(
                id_caso=item["id_caso"],
                defaults=item
            )
            if was_created:
                created += 1
            else:
                updated += 1
        return Response({"created": created, "updated": updated})


class EjecucionAsignacionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = EjecucionAsignacion.objects.all()
    serializer_class = EjecucionAsignacionSerializer

    @action(detail=False, methods=["post"])
    def run(self, request):
        ejec = ejecutar_asignacion()
        return Response(EjecucionAsignacionSerializer(ejec).data)


# ============= Vistas de Interfaz Web =============

@equipo_required
def home(request):
    equipo = request.equipo
    total_agentes = Agente.objects.filter(activo=True, equipo=equipo).count()
    total_casos = Caso.objects.filter(equipo=equipo).count()
    casos_pendientes = Caso.objects.filter(estado="pendiente", equipo=equipo).count()
    casos_asignados = Caso.objects.filter(estado="asignado", equipo=equipo).count()
    ultima_ejecucion = EjecucionAsignacion.objects.filter(equipo=equipo).order_by('-ejecutado_en').first()

    context = {
        'total_agentes': total_agentes,
        'total_casos': total_casos,
        'casos_pendientes': casos_pendientes,
        'casos_asignados': casos_asignados,
        'ultima_ejecucion': ultima_ejecucion,
        **equipo_context(request),
    }
    return render(request, 'app_asignacion/home.html', context)


@equipo_required
def panel_asignacion(request):
    equipo = request.equipo
    casos_asignados = Caso.objects.filter(estado="asignado", equipo=equipo).select_related('tipo_caso', 'agente_asignado')
    casos_pendientes = Caso.objects.filter(estado="pendiente", equipo=equipo).select_related('tipo_caso', 'agente_asignado')
    context = {
        'casos_asignados': casos_asignados,
        'casos_pendientes': casos_pendientes,
        **equipo_context(request),
    }
    return render(request, "app_asignacion/panel_asignacion.html", context)


@equipo_required
def panel_casos_partial(request):
    equipo = request.equipo
    estado = request.GET.get('estado', 'pendiente')
    casos = Caso.objects.filter(
        estado=estado, equipo=equipo
    ).select_related('tipo_caso', 'agente_asignado').order_by('-score', '-fecha_ingreso')[:100]
    return render(request, 'app_asignacion/partials/panel_casos_table.html', {'casos': casos})


@equipo_required
def ejecutar_asignacion_htmx(request):
    equipo = request.equipo
    config = ConfiguracionPeso.objects.filter(equipo=equipo, activa=True).first()

    pesos = None
    if config:
        pesos = {
            'peso_vencido': config.peso_vencido,
            'peso_finmes_poliza': config.peso_finmes_poliza,
            'peso_tipo_caso': config.peso_tipo_caso,
            'peso_antiguedad_hora': config.peso_antiguedad_hora,
        }

    ejecucion = ejecutar_asignacion(equipo=equipo, pesos=pesos)
    return render(request, 'app_asignacion/partials/resultado_asignacion.html', {
        'ejecucion': ejecucion,
    })


# ============= CRUD Agentes =============

@equipo_required
def agente_list(request):
    agentes = Agente.objects.filter(equipo=request.equipo).order_by('-activo', 'nombre')
    return render(request, 'app_asignacion/agente_list.html', {
        'agentes': agentes,
        **equipo_context(request),
    })


@equipo_required
def agente_create(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        capacidad_diaria = request.POST.get('capacidad_diaria')
        activo = request.POST.get('activo') == 'on'

        Agente.objects.create(
            equipo=request.equipo,
            nombre=nombre,
            capacidad_diaria=capacidad_diaria,
            activo=activo
        )
        messages.success(request, 'Agente creado exitosamente')
        return redirect('agente_list')

    return render(request, 'app_asignacion/agente_form.html', {
        'action': 'Crear',
        **equipo_context(request),
    })


@equipo_required
def agente_edit(request, pk):
    agente = get_object_or_404(Agente, pk=pk, equipo=request.equipo)

    if request.method == 'POST':
        agente.nombre = request.POST.get('nombre')
        agente.capacidad_diaria = request.POST.get('capacidad_diaria')
        agente.activo = request.POST.get('activo') == 'on'
        agente.save()
        messages.success(request, 'Agente actualizado exitosamente')
        return redirect('agente_list')

    return render(request, 'app_asignacion/agente_form.html', {
        'agente': agente,
        'action': 'Editar',
        **equipo_context(request),
    })


@equipo_required
def agente_delete(request, pk):
    agente = get_object_or_404(Agente, pk=pk, equipo=request.equipo)
    if request.method == 'POST':
        agente.delete()
        messages.success(request, 'Agente eliminado exitosamente')
        return redirect('agente_list')
    return render(request, 'app_asignacion/agente_confirm_delete.html', {
        'agente': agente,
        **equipo_context(request),
    })


# ============= CRUD TipoCaso =============

@equipo_required
def tipocaso_list(request):
    tipos = TipoCaso.objects.filter(equipo=request.equipo).order_by('-prioridad_nivel', 'nombre')
    return render(request, 'app_asignacion/tipocaso_list.html', {
        'tipos': tipos,
        **equipo_context(request),
    })


@equipo_required
def tipocaso_create(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        prioridad_nivel = request.POST.get('prioridad_nivel')

        TipoCaso.objects.create(
            equipo=request.equipo,
            nombre=nombre,
            prioridad_nivel=prioridad_nivel
        )
        messages.success(request, 'Tipo de caso creado exitosamente')
        return redirect('tipocaso_list')

    return render(request, 'app_asignacion/tipocaso_form.html', {
        'action': 'Crear',
        **equipo_context(request),
    })


@equipo_required
def tipocaso_edit(request, pk):
    tipo = get_object_or_404(TipoCaso, pk=pk, equipo=request.equipo)

    if request.method == 'POST':
        tipo.nombre = request.POST.get('nombre')
        tipo.prioridad_nivel = request.POST.get('prioridad_nivel')
        tipo.save()
        messages.success(request, 'Tipo de caso actualizado exitosamente')
        return redirect('tipocaso_list')

    return render(request, 'app_asignacion/tipocaso_form.html', {
        'tipo': tipo,
        'action': 'Editar',
        **equipo_context(request),
    })


@equipo_required
def tipocaso_delete(request, pk):
    tipo = get_object_or_404(TipoCaso, pk=pk, equipo=request.equipo)
    if request.method == 'POST':
        tipo.delete()
        messages.success(request, 'Tipo de caso eliminado exitosamente')
        return redirect('tipocaso_list')
    return render(request, 'app_asignacion/tipocaso_confirm_delete.html', {
        'tipo': tipo,
        **equipo_context(request),
    })


# ============= CRUD Casos =============

@equipo_required
def caso_list(request):
    estado_filter = request.GET.get('estado', '')
    casos = Caso.objects.filter(equipo=request.equipo).select_related('tipo_caso', 'agente_asignado')

    if estado_filter:
        casos = casos.filter(estado=estado_filter)

    casos = casos.order_by('-fecha_ingreso', '-hora_ingreso')
    return render(request, 'app_asignacion/caso_list.html', {
        'casos': casos,
        'estado_filter': estado_filter,
        **equipo_context(request),
    })


@equipo_required
def caso_create(request):
    if request.method == 'POST':
        id_caso = request.POST.get('id_caso')
        fecha_ingreso = request.POST.get('fecha_ingreso')
        hora_ingreso = request.POST.get('hora_ingreso')
        tipo_caso_id = request.POST.get('tipo_caso')
        poliza = request.POST.get('poliza', '')

        tipo_caso = get_object_or_404(TipoCaso, pk=tipo_caso_id) if tipo_caso_id else None

        Caso.objects.create(
            equipo=request.equipo,
            id_caso=id_caso,
            fecha_ingreso=fecha_ingreso,
            hora_ingreso=hora_ingreso,
            tipo_caso=tipo_caso,
            poliza=poliza,
            tiene_poliza=bool(poliza)
        )
        messages.success(request, 'Caso creado exitosamente')
        return redirect('caso_list')

    tipos = TipoCaso.objects.filter(equipo=request.equipo)
    return render(request, 'app_asignacion/caso_form.html', {
        'action': 'Crear',
        'tipos': tipos,
        **equipo_context(request),
    })


@equipo_required
def caso_edit(request, pk):
    caso = get_object_or_404(Caso, pk=pk, equipo=request.equipo)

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

    tipos = TipoCaso.objects.filter(equipo=request.equipo)
    return render(request, 'app_asignacion/caso_form.html', {
        'caso': caso,
        'action': 'Editar',
        'tipos': tipos,
        **equipo_context(request),
    })


@equipo_required
def caso_delete(request, pk):
    caso = get_object_or_404(Caso, pk=pk, equipo=request.equipo)
    if request.method == 'POST':
        caso.delete()
        messages.success(request, 'Caso eliminado exitosamente')
        return redirect('caso_list')
    return render(request, 'app_asignacion/caso_confirm_delete.html', {
        'caso': caso,
        **equipo_context(request),
    })


# ============= Escaneo de Archivos =============

def _detectar_tipo_dato(serie):
    if serie.dropna().empty:
        return "texto"
    try:
        pd.to_numeric(serie.dropna())
        return "numerico"
    except (ValueError, TypeError):
        pass
    try:
        pd.to_datetime(serie.dropna(), format='mixed', dayfirst=True)
        return "fecha"
    except (ValueError, TypeError):
        pass
    unicos = serie.dropna().unique()
    if len(unicos) <= 2 and all(str(v).lower() in ('true', 'false', '1', '0', 'si', 'no', 'yes', 'no', 's', 'n') for v in unicos):
        return "booleano"
    return "texto"


@equipo_required
def escaneo_upload(request):
    if request.method == 'POST':
        archivo_file = request.FILES.get('archivo')
        if not archivo_file:
            messages.error(request, 'Debe seleccionar un archivo')
            return redirect('escaneo_upload')

        nombre = archivo_file.name.lower()
        try:
            if nombre.endswith('.csv'):
                df = pd.read_csv(archivo_file, encoding='utf-8', nrows=10000)
                archivo_file.seek(0)
            elif nombre.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(archivo_file, nrows=10000)
                archivo_file.seek(0)
            else:
                messages.error(request, 'Formato no soportado. Use CSV o Excel.')
                return redirect('escaneo_upload')
        except Exception as e:
            messages.error(request, f'Error al leer el archivo: {str(e)}')
            return redirect('escaneo_upload')

        archivo = ArchivoEscaneo.objects.create(
            equipo=request.equipo,
            nombre_archivo=archivo_file.name,
            archivo=archivo_file,
            num_registros=len(df),
            num_variables=len(df.columns),
        )

        for col in df.columns:
            serie = df[col]
            tipo_dato = _detectar_tipo_dato(serie)
            nulos_pct = (serie.isnull().sum() / len(serie) * 100) if len(serie) > 0 else 0
            valores_unicos = serie.nunique()

            ejemplo = ", ".join(str(v) for v in serie.dropna().head(3).tolist())

            min_val = ""
            max_val = ""
            if tipo_dato == "numerico":
                try:
                    nums = pd.to_numeric(serie.dropna())
                    min_val = str(nums.min())
                    max_val = str(nums.max())
                except Exception:
                    pass
            elif tipo_dato == "fecha":
                try:
                    dates = pd.to_datetime(serie.dropna(), format='mixed', dayfirst=True)
                    min_val = str(dates.min())
                    max_val = str(dates.max())
                except Exception:
                    pass
            elif tipo_dato == "texto":
                non_null = serie.dropna()
                if len(non_null) > 0:
                    min_val = str(non_null.iloc[0])[:200]
                    max_val = str(non_null.iloc[-1])[:200]

            VariableEscaneo.objects.create(
                archivo=archivo,
                nombre=str(col),
                tipo_dato=tipo_dato,
                ejemplo_valores=ejemplo[:500],
                valores_unicos=valores_unicos,
                nulos_porcentaje=round(nulos_pct, 2),
                min_valor=min_val[:200],
                max_valor=max_val[:200],
            )

        messages.success(request, f'Archivo "{archivo_file.name}" escaneado exitosamente: {len(df)} registros, {len(df.columns)} variables')
        return redirect('escaneo_resultado', pk=archivo.pk)

    return render(request, 'app_asignacion/escaneo_upload.html', equipo_context(request))


@equipo_required
def escaneo_resultado(request, pk):
    archivo = get_object_or_404(ArchivoEscaneo, pk=pk, equipo=request.equipo)
    variables = archivo.variables.all()
    return render(request, 'app_asignacion/escaneo_resultado.html', {
        'archivo': archivo,
        'variables': variables,
        **equipo_context(request),
    })


@equipo_required
def escaneo_list(request):
    archivos = ArchivoEscaneo.objects.filter(equipo=request.equipo).order_by('-fecha_carga')
    return render(request, 'app_asignacion/escaneo_list.html', {
        'archivos': archivos,
        **equipo_context(request),
    })


@equipo_required
def escaneo_delete(request, pk):
    archivo = get_object_or_404(ArchivoEscaneo, pk=pk, equipo=request.equipo)
    if request.method == 'POST':
        archivo.delete()
        messages.success(request, 'Archivo eliminado exitosamente')
        return redirect('escaneo_list')
    return render(request, 'app_asignacion/escaneo_confirm_delete.html', {
        'archivo': archivo,
        **equipo_context(request),
    })


# ============= Configuracion de Pesos =============

@equipo_required
def configuracion_pesos_list(request):
    configuraciones = ConfiguracionPeso.objects.filter(equipo=request.equipo).select_related('archivo').order_by('-activa', '-creado_en')
    return render(request, 'app_asignacion/configuracion_pesos_list.html', {
        'configuraciones': configuraciones,
        **equipo_context(request),
    })


@equipo_required
def crear_configuracion_desde_archivo(request, pk):
    archivo = get_object_or_404(ArchivoEscaneo, pk=pk, equipo=request.equipo)

    config = ConfiguracionPeso.objects.create(
        equipo=request.equipo,
        nombre=f"Config - {archivo.nombre_archivo}",
        archivo=archivo,
        activa=False,
    )

    for variable in archivo.variables.all():
        PesoVariable.objects.create(
            configuracion=config,
            variable=variable,
            peso=0,
            activa=True,
        )

    messages.success(request, f'Configuracion creada desde "{archivo.nombre_archivo}". Asigne los pesos deseados.')
    return redirect('configuracion_pesos_edit', pk=config.pk)


@equipo_required
def configuracion_pesos_edit(request, pk):
    config = get_object_or_404(ConfiguracionPeso, pk=pk, equipo=request.equipo)

    if request.method == 'POST':
        config.nombre = request.POST.get('nombre', config.nombre)
        config.activa = request.POST.get('activa') == 'on'
        config.peso_vencido = float(request.POST.get('peso_vencido', config.peso_vencido))
        config.peso_finmes_poliza = float(request.POST.get('peso_finmes_poliza', config.peso_finmes_poliza))
        config.peso_tipo_caso = float(request.POST.get('peso_tipo_caso', config.peso_tipo_caso))
        config.peso_antiguedad_hora = float(request.POST.get('peso_antiguedad_hora', config.peso_antiguedad_hora))

        if config.activa:
            ConfiguracionPeso.objects.filter(equipo=request.equipo).exclude(pk=config.pk).update(activa=False)

        config.save()

        total_pesos = int(request.POST.get('total_pesos', 0))
        for i in range(total_pesos):
            pv_id = request.POST.get(f'pv_id_{i}')
            peso_val = request.POST.get(f'peso_{i}', 0)
            activa_val = request.POST.get(f'activa_{i}') == 'on'
            if pv_id:
                try:
                    pv = PesoVariable.objects.get(pk=pv_id, configuracion=config)
                    pv.peso = float(peso_val)
                    pv.activa = activa_val
                    pv.save()
                except PesoVariable.DoesNotExist:
                    pass

        messages.success(request, 'Configuracion de pesos actualizada exitosamente')
        return redirect('configuracion_pesos_list')

    pesos_variables = config.pesos_variables.select_related('variable').all()
    return render(request, 'app_asignacion/configuracion_pesos_edit.html', {
        'config': config,
        'pesos_variables': pesos_variables,
        **equipo_context(request),
    })


@equipo_required
def configuracion_pesos_activar(request, pk):
    config = get_object_or_404(ConfiguracionPeso, pk=pk, equipo=request.equipo)
    ConfiguracionPeso.objects.filter(equipo=request.equipo).update(activa=False)
    config.activa = True
    config.save()
    messages.success(request, f'Configuracion "{config.nombre}" activada')
    return redirect('configuracion_pesos_list')


@equipo_required
def configuracion_pesos_delete(request, pk):
    config = get_object_or_404(ConfiguracionPeso, pk=pk, equipo=request.equipo)
    if request.method == 'POST':
        config.delete()
        messages.success(request, 'Configuracion eliminada exitosamente')
        return redirect('configuracion_pesos_list')
    return render(request, 'app_asignacion/configuracion_pesos_delete.html', {
        'config': config,
        **equipo_context(request),
    })
