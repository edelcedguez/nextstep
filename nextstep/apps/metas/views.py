# apps/metas/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
#from .models import Meta, Objetivo, Tarea, TareaDiaria, TipoMeta
from .models import Meta, TipoMeta, Objetivo, Tarea, Subtarea, TareaDiaria
#from .models import Subtarea
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q, Count, Sum
import json
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from apps.configuracion.services import ServicioAlertas


try:
    from .models import MetaFinanciera
except ImportError:
    MetaFinanciera = None


@login_required
def index(request):
    """Vista principal que lista todas las metas"""
    
    # Obtener todas las metas
    metas = Meta.objects.all().order_by('orden', '-created_at').prefetch_related('objetivos')

    # Calcular estadísticas
    total_metas = metas.count()
    total_objetivos = Objetivo.objects.count()
    total_tareas = Tarea.objects.count()
    tareas_completadas = Tarea.objects.filter(estado='completada').count()
    
    # Progreso general
    if total_tareas > 0:
        progreso_general = round((tareas_completadas / total_tareas) * 100, 1)
    else:
        progreso_general = 0
    
    # Metas financieras - CORREGIDO: sin filtro de usuario
    metas_financieras = []
    total_financiero = 0
    progreso_financiero = 0
    
    if MetaFinanciera:
        metas_financieras = MetaFinanciera.objects.all()
        
        total_objetivo = metas_financieras.aggregate(
            total=Sum('monto_objetivo')
        )['total'] or 0
        
        total_actual = metas_financieras.aggregate(
            total=Sum('monto_actual')
        )['total'] or 0
        
        if total_objetivo > 0:
            progreso_financiero = round((total_actual / total_objetivo) * 100, 1)
    
    # ============================================================
    # ALERTAS DE METAS (NUEVO - SIN ELIMINAR NADA)
    # ============================================================
    
    from apps.configuracion.services import ServicioAlertas
    from apps.configuracion.models import ConfiguracionAlertas
    from django.utils import timezone
    
    for meta in metas:
        # Verificar si la meta tiene fecha de fin
        if meta.fecha_fin:
            dias_restantes = (meta.fecha_fin - timezone.now().date()).days
            
            # Solo alertar si faltan días y aún no está completada
            if dias_restantes >= 0 and meta.progreso < 100:
                try:
                    # Obtener configuración de alertas para el usuario
                    # Nota: Si tu modelo Meta no tiene usuario, puedes usar request.user
                    # o ajustar según tu estructura
                    config = ConfiguracionAlertas.objects.get(
                        usuario=request.user,  # Ajusta si tu Meta tiene campo usuario
                        tipo_alerta='meta',
                        activa=True
                    )
                    
                    if dias_restantes <= config.dias_anticipacion:
                        mensaje = f"🎯 La meta '{meta.nombre}' vence en {dias_restantes} días. Progreso: {meta.progreso}%"
                        ServicioAlertas.procesar_alertas(request.user, 'meta', mensaje)
                        
                except ConfiguracionAlertas.DoesNotExist:
                    pass  # No hay configuración para este usuario
                except Exception as e:
                    print(f"Error al procesar alerta para meta {meta.id}: {e}")
    
    context = {
        'metas': metas,
        'total_metas': total_metas,
        'total_objetivos': total_objetivos,
        'total_tareas': total_tareas,
        'tareas_completadas': tareas_completadas,
        'progreso_general': progreso_general,
        'metas_financieras': metas_financieras,
        'progreso_financiero': progreso_financiero,
    }
    
    return render(request, 'metas/index.html', context)

@login_required
def lista_metas(request):
    """Vista principal que lista todas las metas"""
    metas = Meta.objects.all().prefetch_related('objetivos')
    
    # Verificar que las metas tienen ID
    for meta in metas:
        print(f"Meta: {meta.nombre}, ID: {meta.id}")  # Debug
    
    context = {
        'metas': metas,
        'total_metas': metas.count(),
    }
    return render(request, 'metas/lista.html', context)

@login_required
def detalle_meta(request, meta_id):
    """Vista para mostrar el detalle de una meta con toda la jerarquía"""
    meta = get_object_or_404(Meta, id=meta_id)
    objetivos = meta.objetivos.all().prefetch_related('tareas__subtareas')
    
    # Procesar tareas para agregar dias_semana_lista
    for objetivo in objetivos:
        for tarea in objetivo.tareas.all():
            # Esto fuerza el cálculo de progreso
            _ = tarea.progreso
        _ = objetivo.progreso
    
    context = {
        'meta': meta,
        'objetivos': objetivos,
    }
    return render(request, 'metas/detalle.html', context)


@login_required
def crear_meta(request):
    """Vista para crear una nueva meta"""
    
    # Obtener todos los tipos de meta activos
    tipos_meta = TipoMeta.objects.filter(activo=True).order_by('orden')
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion')
        tipo_id = request.POST.get('tipo')
        fecha_inicio = request.POST.get('fecha_inicio')
        fecha_fin = request.POST.get('fecha_fin')
        prioridad = request.POST.get('prioridad', 2)
        
        # Validar datos
        if not nombre:
            context = {
                'tipos_meta': tipos_meta,
                'error': 'El nombre es obligatorio'
            }
            return render(request, 'metas/crear.html', context)
        
        # Crear la meta
        meta = Meta.objects.create(
    nombre=nombre,
    descripcion=descripcion,
    tipo_id=tipo_id if tipo_id else None,  # ← CORRECTO: tipo_id es válido
    fecha_inicio=fecha_inicio if fecha_inicio else None,
    fecha_fin=fecha_fin if fecha_fin else None,
    prioridad=int(prioridad),
    estado='pendiente'
)
        
        return redirect('metas:detalle', meta_id=meta.id)
    
    context = {
        'tipos_meta': tipos_meta,
    }
    return render(request, 'metas/crear.html', context)

@login_required
def editar_meta(request, meta_id):
    """Vista para editar una meta"""
    meta = get_object_or_404(Meta, id=meta_id)
    tipos_meta = TipoMeta.objects.filter(activo=True).order_by('orden')
    
    if request.method == 'POST':
        meta.nombre = request.POST.get('nombre')
        meta.descripcion = request.POST.get('descripcion')
        meta.tipo_id = request.POST.get('tipo') or None
        meta.fecha_inicio = request.POST.get('fecha_inicio') or None
        meta.fecha_fin = request.POST.get('fecha_fin') or None
        meta.prioridad = int(request.POST.get('prioridad', 2))
        meta.save()
        
        messages.success(request, f'Meta "{meta.nombre}" actualizada')
        return redirect('metas:detalle', meta_id=meta.id)
    
    context = {'meta': meta, 'tipos_meta': tipos_meta}
    return render(request, 'metas/editar.html', context)

@login_required
def eliminar_meta(request, meta_id):
    """Vista para eliminar una meta"""
    meta = get_object_or_404(Meta, id=meta_id)
    
    if request.method == 'POST':
        nombre = meta.nombre
        meta.delete()
        messages.success(request, f'Meta "{nombre}" eliminada')
        return redirect('metas:lista')
    
    return render(request, 'metas/confirmar_eliminar.html', {'objeto': meta, 'tipo': 'meta'})


@login_required
@login_required
def checklist_diario(request):
    """Vista principal del checklist diario con línea de tiempo"""
    fecha_actual = timezone.now().date()
    
    # Obtener todas las tareas activas
    tareas_activas = Tarea.objects.filter(
        estado__in=['pendiente', 'en_progreso']
    ).select_related('objetivo__meta').prefetch_related('subtareas')
    
    # Filtrar tareas que deben ejecutarse hoy
    tareas_hoy = []
    for tarea in tareas_activas:
        if tarea.debe_ejecutarse_hoy():
            tareas_hoy.append(tarea)
    
    # Obtener registros de hoy para subtareas
    registros_hoy = {
        registro.subtarea_id: registro 
        for registro in TareaDiaria.objects.filter(fecha=fecha_actual, subtarea__isnull=False)
    }
    
    # Preparar datos agrupados por meta
    items_por_meta = {}
    todas_subtareas = []  # Para la línea de tiempo
    
    for tarea in tareas_hoy:
        meta_nombre = tarea.objetivo.meta.nombre
        if meta_nombre not in items_por_meta:
            items_por_meta[meta_nombre] = {
                'meta': tarea.objetivo.meta,
                'tareas': []
            }
        
        # Calcular progreso de la tarea
        total_subtareas = tarea.subtareas.count()
        completadas_subtareas = tarea.subtareas.filter(completada=True).count()
        progreso_tarea = (completadas_subtareas / total_subtareas * 100) if total_subtareas > 0 else 0
        
        # Procesar subtareas
        subtareas_data = []
        for subtarea in tarea.subtareas.all():
            registro = registros_hoy.get(subtarea.id)
            completada_hoy = registro.completada if registro else False
            
            subtareas_data.append({
                'id': subtarea.id,
                'nombre': subtarea.nombre,
                'completada_hoy': completada_hoy,
                'completada_permanentemente': subtarea.completada,
                'hora_completada': registro.updated_at.time() if registro and registro.completada else None
            })
            
            # Para la línea de tiempo
            if completada_hoy:
                todas_subtareas.append({
                    'nombre': subtarea.nombre,
                    'tarea_nombre': tarea.nombre,
                    'meta_nombre': meta_nombre,
                    'hora_completada': registro.updated_at if registro and registro.completada else timezone.now(),
                    'completada': True
                })
        
        items_por_meta[meta_nombre]['tareas'].append({
            'id': tarea.id,
            'nombre': tarea.nombre,
            'descripcion': tarea.descripcion,
            'fecha_inicio': tarea.fecha_inicio,
            'fecha_fin': tarea.fecha_fin,
            'hora_ejecucion': tarea.hora_ejecucion,
            'total_subtareas': total_subtareas,
            'completadas_subtareas': completadas_subtareas,
            'progreso': round(progreso_tarea, 1),
            'subtareas': subtareas_data
        })
    
    # Ordenar la línea de tiempo por hora
    todas_subtareas.sort(key=lambda x: x['hora_completada'])
    
    # Calcular estadísticas
    total_items = sum(len(t['subtareas']) for meta in items_por_meta.values() for t in meta['tareas'])
    items_completados = len(todas_subtareas)
    porcentaje_checklist = (items_completados / total_items * 100) if total_items > 0 else 0
    
    # Datos para gráfico de línea de tiempo
    horas_dia = list(range(8, 21))  # 8 AM a 9 PM
    completados_por_hora = {h: 0 for h in horas_dia}
    
    for item in todas_subtareas:
        hora = item['hora_completada'].hour
        if hora in completados_por_hora:
            completados_por_hora[hora] += 1
    
    max_completados = max(completados_por_hora.values()) if completados_por_hora.values() else 1

    chart_data = []
    for hora in horas_dia:
        chart_data.append({
        'hora': hora,
        'cantidad': completados_por_hora.get(hora, 0),
        'porcentaje': (completados_por_hora.get(hora, 0) / max_completados * 100) if max_completados > 0 else 0
    })

    context = {
        'items_por_meta': items_por_meta,
        'fecha_actual': fecha_actual,
        'fecha_formateada': fecha_actual.strftime('%A, %d de %B de %Y'),
        'total_items': total_items,
        'items_completados': items_completados,
        'porcentaje_checklist': round(porcentaje_checklist, 1),
        'todas_subtareas': todas_subtareas,
        'completados_por_hora': completados_por_hora,
        'horas_dia': horas_dia,
        'chart_data': chart_data,
        'max_completados': max_completados,
    }
    
    return render(request, 'metas/checklist_diario.html', context)

@login_required
def toggle_subtarea_checklist(request):
    """API para marcar/desmarcar subtarea en el checklist diario"""
    if request.method == 'POST':
        data = json.loads(request.body)
        subtarea_id = data.get('subtarea_id')
        completada_hoy = data.get('completada', False)
        fecha = timezone.now().date()
        
        try:
            subtarea = get_object_or_404(Subtarea, id=subtarea_id)
            
            # Guardar registro diario
            registro, created = TareaDiaria.objects.get_or_create(
                subtarea=subtarea,
                fecha=fecha,
                defaults={'completada': completada_hoy}
            )
            
            if not created:
                registro.completada = completada_hoy
                registro.save()
            
            # Actualizar estado permanente de la subtarea
            if completada_hoy and not subtarea.completada:
                subtarea.completada = True
                subtarea.save()
            
            # Obtener datos actualizados de la tarea
            tarea = subtarea.tarea
            total_subtareas = tarea.subtareas.count()
            completadas_subtareas = tarea.subtareas.filter(completada=True).count()
            progreso_tarea = (completadas_subtareas / total_subtareas * 100) if total_subtareas > 0 else 0
            
            # Determinar nuevo estado de la tarea
            tarea_estado = tarea.estado
            if total_subtareas > 0 and completadas_subtareas == total_subtareas:
                tarea_estado = 'completada'
            elif completadas_subtareas > 0:
                tarea_estado = 'en_progreso'
            else:
                tarea_estado = 'pendiente'
            
            return JsonResponse({
                'success': True,
                'completada_hoy': registro.completada,
                'progreso_tarea': round(progreso_tarea, 1),
                'total_subtareas': total_subtareas,
                'completadas_subtareas': completadas_subtareas,
                'tarea_estado': tarea_estado,
                'message': f'Subtarea "{subtarea.nombre}" actualizada'
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)

@login_required
def toggle_checklist_item(request):
    """API para marcar/desmarcar tarea o subtarea del día"""
    if request.method == 'POST':
        data = json.loads(request.body)
        item_id = data.get('item_id')
        item_type = data.get('item_type')  # 'tarea' o 'subtarea'
        completada = data.get('completada', False)
        fecha = timezone.now().date()
        
        try:
            if item_type == 'tarea':
                item = get_object_or_404(Tarea, id=item_id)
                registro, created = TareaDiaria.objects.get_or_create(
                    tarea=item,
                    fecha=fecha,
                    defaults={'completada': completada}
                )
            else:  # subtarea
                item = get_object_or_404(Subtarea, id=item_id)
                registro, created = TareaDiaria.objects.get_or_create(
                    subtarea=item,
                    fecha=fecha,
                    defaults={'completada': completada}
                )
            
            if not created:
                registro.completada = completada
                registro.save()
            
            return JsonResponse({
                'success': True,
                'completada': registro.completada,
                'message': f'{item.nombre} actualizada'
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)


@login_required
def toggle_tarea_diaria(request):
    """API para marcar/desmarcar tarea del día"""
    if request.method == 'POST':
        data = json.loads(request.body)
        tarea_id = data.get('tarea_id')
        completada = data.get('completada', False)
        fecha = timezone.now().date()
        
        try:
            tarea = get_object_or_404(Tarea, id=tarea_id)
            registro, created = TareaDiaria.objects.get_or_create(
                tarea=tarea,
                fecha=fecha,
                defaults={'completada': completada}
            )
            
            if not created:
                registro.completada = completada
                registro.save()
            
            return JsonResponse({'success': True, 'completada': registro.completada})
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)


@login_required
def historial_checklist(request):
    """Vista del historial de checklist"""
    fecha_fin = timezone.now().date()
    fecha_inicio = fecha_fin - timezone.timedelta(days=30)
    
    registros = TareaDiaria.objects.filter(
        fecha__range=[fecha_inicio, fecha_fin]
    ).select_related('tarea__objetivo__meta').order_by('-fecha')
    
    # Agrupar por fecha
    registros_por_fecha = {}
    for registro in registros:
        fecha_str = registro.fecha.strftime('%Y-%m-%d')
        if fecha_str not in registros_por_fecha:
            registros_por_fecha[fecha_str] = {
                'fecha': registro.fecha,
                'completadas': 0,
                'total': 0,
                'tareas': []
            }
        
        registros_por_fecha[fecha_str]['tareas'].append(registro)
        if registro.completada:
            registros_por_fecha[fecha_str]['completadas'] += 1
        registros_por_fecha[fecha_str]['total'] += 1
    
    context = {
        'registros_por_fecha': dict(sorted(registros_por_fecha.items(), reverse=True)),
    }
    
    return render(request, 'metas/historial_checklist.html', context)


@login_required
def reset_checklist_dia(request):
    """Reiniciar checklist del día"""
    if request.method == 'POST':
        fecha_actual = timezone.now().date()
        TareaDiaria.objects.filter(fecha=fecha_actual).delete()
        return JsonResponse({'success': True})
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)


@login_required
def toggle_subtarea(request):
    """API para marcar/desmarcar subtarea como completada"""
    if request.method == 'POST':
        data = json.loads(request.body)
        subtarea_id = data.get('subtarea_id')
        completada = data.get('completada', False)
        
        try:
            subtarea = Subtarea.objects.get(id=subtarea_id)
            subtarea.completada = completada
            subtarea.save()
            
            return JsonResponse({'success': True, 'completada': subtarea.completada})
        except Subtarea.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Subtarea no encontrada'}, status=404)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)


@login_required
def agregar_subtarea(request):
    """API para agregar una nueva subtarea"""
    if request.method == 'POST':
        data = json.loads(request.body)
        tarea_id = data.get('tarea_id')
        nombre = data.get('nombre')
        
        if not nombre:
            return JsonResponse({'success': False, 'error': 'El nombre es obligatorio'}, status=400)
        
        try:
            from .models import Tarea
            tarea = Tarea.objects.get(id=tarea_id)
            subtarea = Subtarea.objects.create(
                tarea=tarea,
                nombre=nombre,
                orden=tarea.subtareas.count() + 1
            )
            
            return JsonResponse({'success': True, 'subtarea_id': subtarea.id})
        except Tarea.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Tarea no encontrada'}, status=404)
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)

@login_required
def crear_objetivo(request, meta_id):
    meta = get_object_or_404(Meta, id=meta_id)
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion')
        tipo = request.POST.get('tipo')
        prioridad = request.POST.get('prioridad', 2)
        fecha_inicio = request.POST.get('fecha_inicio')
        fecha_fin = request.POST.get('fecha_fin')
        
        if not nombre:
            messages.error(request, 'El nombre es obligatorio')
            return redirect('metas:detalle', meta_id=meta.id)
        
        objetivo = Objetivo.objects.create(
            meta=meta,
            nombre=nombre,
            descripcion=descripcion,
            tipo=tipo,
            prioridad=int(prioridad),
            fecha_inicio=fecha_inicio if fecha_inicio else None,
            fecha_fin=fecha_fin if fecha_fin else None
        )
        
        messages.success(request, f'Objetivo "{objetivo.nombre}" creado')
        return redirect('metas:detalle', meta_id=meta.id)
    
    return render(request, 'metas/objetivo_form.html', {'meta': meta})


@login_required
def editar_objetivo(request, objetivo_id):
    """Editar un objetivo existente"""
    objetivo = get_object_or_404(Objetivo, id=objetivo_id)
    
    if request.method == 'POST':
        objetivo.nombre = request.POST.get('nombre')
        objetivo.descripcion = request.POST.get('descripcion')
        objetivo.tipo = request.POST.get('tipo')
        objetivo.prioridad = int(request.POST.get('prioridad', 2))
        objetivo.orden = int(request.POST.get('orden', 0))
        objetivo.fecha_inicio = request.POST.get('fecha_inicio') or None
        objetivo.fecha_fin = request.POST.get('fecha_fin') or None
        objetivo.completado = request.POST.get('completado') == 'on'
        objetivo.save()
        
        messages.success(request, f'Objetivo "{objetivo.nombre}" actualizado')
        return redirect('metas:detalle', meta_id=objetivo.meta.id)
    
    return render(request, 'metas/objetivo_form.html', {
        'objetivo': objetivo,
        'meta': objetivo.meta
    })


@login_required
def eliminar_objetivo(request, objetivo_id):
    """Eliminar un objetivo"""
    objetivo = get_object_or_404(Objetivo, id=objetivo_id)
    meta_id = objetivo.meta.id
    nombre = objetivo.nombre
    
    if request.method == 'POST':
        objetivo.delete()
        messages.success(request, f'Objetivo "{nombre}" eliminado')
        return redirect('metas:detalle', meta_id=meta_id)
    
    return render(request, 'metas/confirmar_eliminar.html', {
        'objeto': objetivo,
        'tipo': 'objetivo',
        'padre_id': meta_id,
        'padre_url': 'metas:detalle'
    })


# ============================================================
# CRUD DE TAREAS
# ============================================================

@login_required
def crear_tarea(request, objetivo_id):
    """Crear una nueva tarea para un objetivo"""
    objetivo = get_object_or_404(Objetivo, id=objetivo_id)
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion')
        fecha_inicio = request.POST.get('fecha_inicio')
        fecha_fin = request.POST.get('fecha_fin')
        hora_ejecucion = request.POST.get('hora_ejecucion')
        recurrencia = request.POST.get('recurrencia')
        recordatorio_minutos = request.POST.get('recordatorio_minutos', 0)
        estado = request.POST.get('estado', 'pendiente')
        
        # Procesar días de la semana
        dias_semana = request.POST.getlist('dias_semana')
        dias_semana_str = ','.join(dias_semana) if dias_semana else ''
        
        if not nombre:
            messages.error(request, 'El nombre es obligatorio')
            return redirect('metas:detalle', meta_id=objetivo.meta.id)
        
        tarea = Tarea.objects.create(
            objetivo=objetivo,
            nombre=nombre,
            descripcion=descripcion,
            fecha_inicio=fecha_inicio if fecha_inicio else None,
            fecha_fin=fecha_fin if fecha_fin else None,
            hora_ejecucion=hora_ejecucion if hora_ejecucion else None,
            recurrencia=recurrencia,
            dias_semana=dias_semana_str,
            recordatorio_minutos=int(recordatorio_minutos),
            estado=estado
        )
        
        messages.success(request, f'Tarea "{tarea.nombre}" creada exitosamente')
        return redirect('metas:detalle', meta_id=objetivo.meta.id)
    
    return render(request, 'metas/tarea_form.html', {'objetivo': objetivo})


@login_required
def editar_tarea(request, tarea_id):
    """Editar una tarea existente"""
    tarea = get_object_or_404(Tarea, id=tarea_id)
    
    if request.method == 'POST':
        tarea.nombre = request.POST.get('nombre')
        tarea.descripcion = request.POST.get('descripcion')
        tarea.fecha_inicio = request.POST.get('fecha_inicio') or None
        tarea.fecha_fin = request.POST.get('fecha_fin') or None
        tarea.hora_ejecucion = request.POST.get('hora_ejecucion') or None
        tarea.recurrencia = request.POST.get('recurrencia')
        tarea.recordatorio_minutos = int(request.POST.get('recordatorio_minutos', 0))
        tarea.estado = request.POST.get('estado', 'pendiente')
        
        # Procesar días de la semana
        dias_semana = request.POST.getlist('dias_semana')
        tarea.dias_semana = ','.join(dias_semana) if dias_semana else ''
        
        tarea.save()
        
        messages.success(request, f'Tarea "{tarea.nombre}" actualizada')
        return redirect('metas:detalle', meta_id=tarea.objetivo.meta.id)
    
    # Convertir días_semana a lista para el template
    dias_seleccionados = tarea.dias_semana.split(',') if tarea.dias_semana else []
    
    return render(request, 'metas/tarea_form.html', {
        'tarea': tarea,
        'objetivo': tarea.objetivo,
        'dias_seleccionados': dias_seleccionados
    })


@login_required
def eliminar_tarea(request, tarea_id):
    """Eliminar una tarea"""
    tarea = get_object_or_404(Tarea, id=tarea_id)
    meta_id = tarea.objetivo.meta.id
    nombre = tarea.nombre
    
    if request.method == 'POST':
        tarea.delete()
        messages.success(request, f'Tarea "{nombre}" eliminada')
        return redirect('metas:detalle', meta_id=meta_id)
    
    return render(request, 'metas/confirmar_eliminar.html', {
        'objeto': tarea,
        'tipo': 'tarea',
        'padre_id': meta_id,
        'padre_url': 'metas:detalle'
    })


# ============================================================
# CRUD DE SUBTAREAS
# ============================================================

@login_required
def crear_subtarea(request, tarea_id):
    """Crear una nueva subtarea para una tarea"""
    tarea = get_object_or_404(Tarea, id=tarea_id)
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion')
        orden = request.POST.get('orden', 0)
        
        if not nombre:
            messages.error(request, 'El nombre es obligatorio')
            return redirect('metas:detalle', meta_id=tarea.objetivo.meta.id)
        
        subtarea = Subtarea.objects.create(
            tarea=tarea,
            nombre=nombre,
            descripcion=descripcion,
            orden=orden
        )
        
        messages.success(request, f'Subtarea "{subtarea.nombre}" creada exitosamente')
        return redirect('metas:detalle', meta_id=tarea.objetivo.meta.id)
    
    return render(request, 'metas/subtarea_form.html', {'tarea': tarea})


@login_required
def editar_subtarea(request, subtarea_id):
    """Editar una subtarea existente"""
    subtarea = get_object_or_404(Subtarea, id=subtarea_id)
    
    if request.method == 'POST':
        subtarea.nombre = request.POST.get('nombre')
        subtarea.descripcion = request.POST.get('descripcion')
        subtarea.orden = request.POST.get('orden', 0)
        subtarea.save()
        
        messages.success(request, f'Subtarea "{subtarea.nombre}" actualizada')
        return redirect('metas:detalle', meta_id=subtarea.tarea.objetivo.meta.id)
    
    return render(request, 'metas/subtarea_form.html', {'subtarea': subtarea, 'tarea': subtarea.tarea})


@login_required
def eliminar_subtarea(request, subtarea_id):
    """Eliminar una subtarea"""
    subtarea = get_object_or_404(Subtarea, id=subtarea_id)
    meta_id = subtarea.tarea.objetivo.meta.id
    nombre = subtarea.nombre
    
    if request.method == 'POST':
        subtarea.delete()
        messages.success(request, f'Subtarea "{nombre}" eliminada')
        return redirect('metas:detalle', meta_id=meta_id)
    
    return render(request, 'metas/confirmar_eliminar.html', {
        'objeto': subtarea,
        'tipo': 'subtarea',
        'padre_id': meta_id,
        'padre_url': 'metas:detalle'
    })


# ============================================================
# CRUD DE METAS (Agregar editar y eliminar)
# ============================================================

@login_required
def detalle_meta(request, meta_id):
    """Vista para mostrar el detalle de una meta con progreso en cascada"""
    meta = get_object_or_404(Meta, id=meta_id)
    objetivos = meta.objetivos.all().prefetch_related('tareas__subtareas')
    
    # Procesar datos para cada objetivo
    for objetivo in objetivos:
        objetivo.total_tareas = objetivo.tareas.count()
        objetivo.tareas_completadas = 0
        
        for tarea in objetivo.tareas.all():
            total_sub = tarea.subtareas.count()
            if total_sub == 0:
                if tarea.estado == 'completada':
                    objetivo.tareas_completadas += 1
            else:
                completadas_sub = tarea.subtareas.filter(completada=True).count()
                if completadas_sub == total_sub:
                    objetivo.tareas_completadas += 1
    
    context = {
        'meta': meta,
        'objetivos': objetivos,
    }
    return render(request, 'metas/detalle.html', context)
# apps/metas/views.py

# apps/metas/views.py

@login_required
@csrf_exempt
@require_http_methods(["POST"])
def toggle_subtarea_api(request):
    """API para marcar/desmarcar una subtarea - Actualiza progreso en cascada"""
    try:
        data = json.loads(request.body)
        subtarea_id = data.get('subtarea_id')
        completada = data.get('completada', False)
        
        subtarea = get_object_or_404(Subtarea, id=subtarea_id)
        
        # Cambiar estado de la subtarea
        subtarea.completada = completada
        if completada:
            subtarea.fecha_completada = timezone.now().date()
        else:
            subtarea.fecha_completada = None
        subtarea.save()
        
        # Obtener la tarea
        tarea = subtarea.tarea
        
        # Calcular progreso de la tarea
        total_subtareas = tarea.subtareas.count()
        completadas_subtareas = tarea.subtareas.filter(completada=True).count()
        progreso_tarea = (completadas_subtareas / total_subtareas * 100) if total_subtareas > 0 else 0
        
        # Actualizar estado de la tarea
        if total_subtareas > 0:
            if completadas_subtareas == total_subtareas:
                tarea.estado = 'completada'
            elif completadas_subtareas > 0:
                tarea.estado = 'en_progreso'
            else:
                tarea.estado = 'pendiente'
            tarea.save()
        
        # Obtener el objetivo
        objetivo = tarea.objetivo
        
        # Calcular progreso del objetivo (basado en tareas completadas)
        total_tareas = objetivo.tareas.count()
        tareas_completadas = 0
        for t in objetivo.tareas.all():
            total_sub = t.subtareas.count()
            if total_sub == 0:
                if t.estado == 'completada':
                    tareas_completadas += 1
            else:
                completadas = t.subtareas.filter(completada=True).count()
                if completadas == total_sub:
                    tareas_completadas += 1
        
        progreso_objetivo = (tareas_completadas / total_tareas * 100) if total_tareas > 0 else 0
        
        # Obtener la meta
        meta = objetivo.meta
        
        # Calcular progreso de la meta (basado en objetivos completados)
        total_objetivos = meta.objetivos.count()
        objetivos_completados = 0
        for obj in meta.objetivos.all():
            # Recalcular progreso del objetivo
            tot_tareas = obj.tareas.count()
            tareas_comp = 0
            for t in obj.tareas.all():
                tot_sub = t.subtareas.count()
                if tot_sub == 0:
                    if t.estado == 'completada':
                        tareas_comp += 1
                else:
                    comp_sub = t.subtareas.filter(completada=True).count()
                    if comp_sub == tot_sub:
                        tareas_comp += 1
            if tot_tareas > 0 and tareas_comp == tot_tareas:
                objetivos_completados += 1
        
        progreso_meta = (objetivos_completados / total_objetivos * 100) if total_objetivos > 0 else 0
        
        return JsonResponse({
            'success': True,
            'completada': completada,
            'progreso_tarea': round(progreso_tarea, 1),
            'total_subtareas': total_subtareas,
            'completadas_subtareas': completadas_subtareas,
            'progreso_objetivo': round(progreso_objetivo, 1),
            'total_tareas_objetivo': total_tareas,
            'tareas_completadas_objetivo': tareas_completadas,
            'progreso_meta': round(progreso_meta, 1),
            'total_objetivos_meta': total_objetivos,
            'objetivos_completados_meta': objetivos_completados,
            'objetivo_id': objetivo.id,
            'meta_id': meta.id
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
    

    """API para marcar/desmarcar una subtarea - Actualiza todos los niveles de progreso"""
    try:
        data = json.loads(request.body)
        subtarea_id = data.get('subtarea_id')
        completada = data.get('completada', False)
        
        # Obtener la subtarea
        subtarea = get_object_or_404(Subtarea, id=subtarea_id)
        
        # Cambiar estado de la subtarea
        subtarea.completada = completada
        if completada:
            subtarea.fecha_completada = timezone.now().date()
        else:
            subtarea.fecha_completada = None
        subtarea.save()
        
        # ============================================================
        # 1. ACTUALIZAR PROGRESO DE LA TAREA
        # ============================================================
        tarea = subtarea.tarea
        total_subtareas = tarea.subtareas.count()
        completadas_subtareas = tarea.subtareas.filter(completada=True).count()
        
        # Calcular progreso de la tarea
        progreso_tarea = (completadas_subtareas / total_subtareas * 100) if total_subtareas > 0 else 0
        
        # Actualizar estado de la tarea
        if total_subtareas > 0:
            if completadas_subtareas == total_subtareas:
                tarea.estado = 'completada'
            elif completadas_subtareas > 0:
                tarea.estado = 'en_progreso'
            else:
                tarea.estado = 'pendiente'
            tarea.save()
        
        # ============================================================
        # 2. ACTUALIZAR PROGRESO DEL OBJETIVO (basado en tareas completadas)
        # ============================================================
        objetivo = tarea.objetivo
        total_tareas = objetivo.tareas.count()
        tareas_completadas = 0
        
        for t in objetivo.tareas.all():
            total_sub = t.subtareas.count()
            if total_sub == 0:
                # Tarea sin subtareas - usar su estado
                if t.estado == 'completada':
                    tareas_completadas += 1
            else:
                # Tarea con subtareas - verificar si todas están completadas
                completadas = t.subtareas.filter(completada=True).count()
                if completadas == total_sub:
                    tareas_completadas += 1
        
        progreso_objetivo = (tareas_completadas / total_tareas * 100) if total_tareas > 0 else 0
        
        # Actualizar estado del objetivo
        if total_tareas > 0:
            if tareas_completadas == total_tareas:
                objetivo.completado = True
            else:
                objetivo.completado = False
            objetivo.save()
        
        # ============================================================
        # 3. ACTUALIZAR PROGRESO DE LA META (basado en objetivos completados)
        # ============================================================
        meta = objetivo.meta
        total_objetivos = meta.objetivos.count()
        objetivos_completados = 0
        
        for obj in meta.objetivos.all():
            # Recalcular si el objetivo está completado
            tot_tareas = obj.tareas.count()
            tareas_comp = 0
            for t in obj.tareas.all():
                tot_sub = t.subtareas.count()
                if tot_sub == 0:
                    if t.estado == 'completada':
                        tareas_comp += 1
                else:
                    comp_sub = t.subtareas.filter(completada=True).count()
                    if comp_sub == tot_sub:
                        tareas_comp += 1
            if tot_tareas > 0 and tareas_comp == tot_tareas:
                objetivos_completados += 1
        
        progreso_meta = (objetivos_completados / total_objetivos * 100) if total_objetivos > 0 else 0
        
        return JsonResponse({
            'success': True,
            'completada': completada,
            # Datos de la tarea
            'progreso_tarea': round(progreso_tarea, 1),
            'total_subtareas': total_subtareas,
            'completadas_subtareas': completadas_subtareas,
            'tarea_estado': tarea.estado,
            # Datos del objetivo
            'progreso_objetivo': round(progreso_objetivo, 1),
            'total_tareas_objetivo': total_tareas,
            'tareas_completadas_objetivo': tareas_completadas,
            'objetivo_id': objetivo.id,
            # Datos de la meta
            'progreso_meta': round(progreso_meta, 1),
            'total_objetivos_meta': total_objetivos,
            'objetivos_completados_meta': objetivos_completados,
            'meta_id': meta.id
        })
        
    except Exception as e:
        print(f"Error en toggle_subtarea_api: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
@login_required
@csrf_exempt
@require_http_methods(["POST"])
def toggle_tarea_directa_api(request):
    """API para marcar/desmarcar una tarea sin subtareas como completada"""
    try:
        data = json.loads(request.body)
        tarea_id = data.get('tarea_id')
        completada = data.get('completada', False)
        
        tarea = get_object_or_404(Tarea, id=tarea_id)
        
        # Solo permitir si no tiene subtareas
        if tarea.subtareas.count() > 0:
            return JsonResponse({
                'success': False, 
                'error': 'Esta tarea tiene subtareas, complétalas individualmente'
            }, status=400)
        
        # Cambiar estado
        tarea.completada_directa = completada
        if completada:
            tarea.fecha_completada_directa = timezone.now().date()
            tarea.estado = 'completada'
        else:
            tarea.fecha_completada_directa = None
            tarea.estado = 'pendiente'
        tarea.save()
        
        # Obtener el objetivo y la meta para actualizar progreso
        objetivo = tarea.objetivo
        meta = objetivo.meta
        
        # Calcular progreso del objetivo
        total_tareas = objetivo.tareas.count()
        tareas_completadas = 0
        for t in objetivo.tareas.all():
            if t.esta_completada:
                tareas_completadas += 1
        progreso_objetivo = (tareas_completadas / total_tareas * 100) if total_tareas > 0 else 0
        
        # Calcular progreso de la meta
        total_objetivos = meta.objetivos.count()
        objetivos_completados = 0
        for obj in meta.objetivos.all():
            total_t = obj.tareas.count()
            t_comp = 0
            for t in obj.tareas.all():
                if t.esta_completada:
                    t_comp += 1
            if total_t > 0 and t_comp == total_t:
                objetivos_completados += 1
        progreso_meta = (objetivos_completados / total_objetivos * 100) if total_objetivos > 0 else 0
        
        return JsonResponse({
            'success': True,
            'completada': completada,
            'progreso_objetivo': round(progreso_objetivo, 1),
            'total_tareas_objetivo': total_tareas,
            'tareas_completadas_objetivo': tareas_completadas,
            'progreso_meta': round(progreso_meta, 1),
            'total_objetivos_meta': total_objetivos,
            'objetivos_completados_meta': objetivos_completados,
            'objetivo_id': objetivo.id,
            'meta_id': meta.id
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
# apps/metas/views.py

@login_required
@csrf_exempt
@require_http_methods(["POST"])
def agregar_subtarea_api(request):
    """API para agregar una nueva subtarea desde el detalle"""
    try:
        data = json.loads(request.body)
        tarea_id = data.get('tarea_id')
        nombre = data.get('nombre')
        
        if not nombre:
            return JsonResponse({'success': False, 'error': 'El nombre es obligatorio'}, status=400)
        
        tarea = get_object_or_404(Tarea, id=tarea_id)
        subtarea = Subtarea.objects.create(
            tarea=tarea,
            nombre=nombre,
            orden=tarea.subtareas.count() + 1
        )
        
        return JsonResponse({
            'success': True,
            'subtarea_id': subtarea.id,
            'subtarea_nombre': subtarea.nombre,
            'message': 'Subtarea creada correctamente'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)   
    
@login_required
@csrf_exempt
@require_http_methods(["POST"])
def reordenar_metas(request):
    """API para guardar el nuevo orden de las metas"""
    try:
        data = json.loads(request.body)
        ordenes = data.get('ordenes', [])
        
        for item in ordenes:
            meta_id = item.get('id')
            nuevo_orden = item.get('orden')
            Meta.objects.filter(id=meta_id).update(orden=nuevo_orden)
        
        return JsonResponse({'success': True, 'message': 'Orden actualizado'})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
@login_required
@csrf_exempt
@require_http_methods(["POST"])
def reordenar_objetivos(request):
    """API para reordenar objetivos dentro de una meta"""
    try:
        data = json.loads(request.body)
        meta_id = data.get('meta_id')
        ordenes = data.get('ordenes', [])
        
        for item in ordenes:
            Objetivo.objects.filter(id=item['id'], meta_id=meta_id).update(orden=item['orden'])
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def reordenar_tareas(request):
    """API para reordenar tareas dentro de un objetivo"""
    try:
        data = json.loads(request.body)
        objetivo_id = data.get('objetivo_id')
        ordenes = data.get('ordenes', [])
        
        for item in ordenes:
            Tarea.objects.filter(id=item['id'], objetivo_id=objetivo_id).update(orden=item['orden'])
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def reordenar_subtareas(request):
    """API para reordenar subtareas dentro de una tarea"""
    try:
        data = json.loads(request.body)
        tarea_id = data.get('tarea_id')
        ordenes = data.get('ordenes', [])
        
        for item in ordenes:
            Subtarea.objects.filter(id=item['id'], tarea_id=tarea_id).update(orden=item['orden'])
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def reordenar_tareas_checklist(request):
    """API para reordenar tareas en el checklist"""
    try:
        data = json.loads(request.body)
        ordenes = data.get('ordenes', [])
        
        for item in ordenes:
            Tarea.objects.filter(id=item['id']).update(orden=item['orden'])
        
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

        # apps/metas/views.py

@login_required
def timeline_meta(request, meta_id):
    """Vista del timeline interactivo para una meta específica"""
    meta = get_object_or_404(Meta, id=meta_id)
    objetivos = meta.objetivos.all().prefetch_related('tareas__subtareas')
    
    # Preparar datos para el timeline
    timeline_data = []
    
    for objetivo in objetivos:
        # Calcular progreso del objetivo
        total_tareas = objetivo.tareas.count()
        tareas_completadas = 0
        
        for tarea in objetivo.tareas.all():
            if tarea.subtareas.count() > 0:
                completadas = tarea.subtareas.filter(completada=True).count()
                if completadas == tarea.subtareas.count():
                    tareas_completadas += 1
            else:
                if tarea.estado == 'completada':
                    tareas_completadas += 1
        
        progreso_objetivo = (tareas_completadas / total_tareas * 100) if total_tareas > 0 else 0
        
        # Estado del objetivo
        if progreso_objetivo == 100:
            estado = 'completado'
            icono = '✅'
        elif progreso_objetivo > 0:
            estado = 'en_progreso'
            icono = '🔄'
        else:
            estado = 'pendiente'
            icono = '⏳'
        
        timeline_data.append({
            'id': objetivo.id,
            'nombre': objetivo.nombre,
            'descripcion': objetivo.descripcion,
            'progreso': round(progreso_objetivo, 1),
            'estado': estado,
            'icono': icono,
            'fecha_inicio': objetivo.fecha_inicio,
            'fecha_fin': objetivo.fecha_fin,
            'prioridad': objetivo.prioridad,
            'tipo': objetivo.tipo,
            'tareas': []
        })
        
        # Agregar tareas al timeline
        for tarea in objetivo.tareas.all():
            total_sub = tarea.subtareas.count()
            if total_sub > 0:
                completadas = tarea.subtareas.filter(completada=True).count()
                progreso_tarea = (completadas / total_sub * 100)
                completada = completadas == total_sub
            else:
                progreso_tarea = 100 if tarea.estado == 'completada' else 0
                completada = tarea.estado == 'completada'
            
            timeline_data[-1]['tareas'].append({
                'id': tarea.id,
                'nombre': tarea.nombre,
                'progreso': round(progreso_tarea, 1),
                'completada': completada,
                'fecha_inicio': tarea.fecha_inicio,
                'fecha_fin': tarea.fecha_fin,
                'hora_ejecucion': tarea.hora_ejecucion,
                'prioridad': tarea.prioridad
            })
    
    context = {
        'meta': meta,
        'timeline_data': timeline_data,
        'progreso_meta': meta.progreso,
    }
    return render(request, 'metas/timeline_meta.html', context)

# apps/metas/views.py

@login_required
def progreso_meta_api(request, meta_id):
    """API para obtener el progreso actualizado de una meta"""
    try:
        meta = get_object_or_404(Meta, id=meta_id)
        return JsonResponse({
            'success': True,
            'progreso': meta.progreso,
            'meta_id': meta.id
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    # apps/metas/views.py

@login_required
def timeline_target(request, meta_id):
    """Vista del timeline with target para una meta"""
    meta = get_object_or_404(Meta, id=meta_id)
    objetivos = meta.objetivos.all().prefetch_related('tareas__subtareas')
    
    objetivos_data = []
    for objetivo in objetivos:
        total_tareas = objetivo.tareas.count()
        tareas_completadas = 0
        
        for tarea in objetivo.tareas.all():
            if tarea.subtareas.count() > 0:
                completadas = tarea.subtareas.filter(completada=True).count()
                if completadas == tarea.subtareas.count():
                    tareas_completadas += 1
            else:
                if tarea.estado == 'completada':
                    tareas_completadas += 1
        
        progreso = (tareas_completadas / total_tareas * 100) if total_tareas > 0 else 0
        
        if progreso == 100:
            estado = 'completed'
        elif progreso > 0:
            estado = 'in-progress'
        else:
            estado = 'pending'
        
        tareas_data = []
        for tarea in objetivo.tareas.all():
            if tarea.subtareas.count() > 0:
                completadas = tarea.subtareas.filter(completada=True).count()
                progreso_tarea = (completadas / tarea.subtareas.count() * 100)
                completada = completadas == tarea.subtareas.count()
            else:
                progreso_tarea = 100 if tarea.estado == 'completada' else 0
                completada = tarea.estado == 'completada'
            
            tareas_data.append({
                'id': tarea.id,
                'nombre': tarea.nombre,
                'progreso': round(progreso_tarea, 1),
                'completada': completada
            })
        
        objetivos_data.append({
            'id': objetivo.id,
            'nombre': objetivo.nombre,
            'descripcion': objetivo.descripcion,
            'progreso': round(progreso, 1),
            'estado': estado,
            'fecha_inicio': objetivo.fecha_inicio,
            'fecha_fin': objetivo.fecha_fin,
            'tareas': tareas_data
        })
    
    context = {
        'meta': meta,
        'objetivos': objetivos_data,
        'total_objetivos': objetivos.count(),
        'objetivos_completados': sum(1 for o in objetivos_data if o['progreso'] == 100)
    }
    return render(request, 'metas/timeline_target.html', context)

    # apps/metas/views.py

@login_required
def timeline_target_all(request):
    """Vista del timeline con todas las metas"""
    metas = Meta.objects.all().order_by('orden', 'fecha_inicio', 'created_at').prefetch_related('objetivos__tareas__subtareas')
    
    metas_data = []
    for meta in metas:
        # Calcular progreso de la meta
        total_objetivos = meta.objetivos.count()
        objetivos_completados = 0
        
        for objetivo in meta.objetivos.all():
            total_tareas = objetivo.tareas.count()
            tareas_completadas = 0
            
            for tarea in objetivo.tareas.all():
                if tarea.subtareas.count() > 0:
                    completadas = tarea.subtareas.filter(completada=True).count()
                    if completadas == tarea.subtareas.count():
                        tareas_completadas += 1
                else:
                    if tarea.estado == 'completada':
                        tareas_completadas += 1
            
            if total_tareas > 0 and tareas_completadas == total_tareas:
                objetivos_completados += 1
        
        progreso = (objetivos_completados / total_objetivos * 100) if total_objetivos > 0 else 0
        
        # Determinar estado
        if progreso == 100:
            estado = 'completed'
        elif progreso > 0:
            estado = 'in-progress'
        else:
            estado = 'pending'
        
        metas_data.append({
            'id': meta.id,
            'nombre': meta.nombre,
            'descripcion': meta.descripcion,
            'progreso': round(progreso, 1),
            'estado': estado,
            'prioridad': meta.prioridad,
            'fecha_inicio': meta.fecha_inicio,
            'fecha_fin': meta.fecha_fin,
            'tipo': meta.tipo,
            'total_objetivos': total_objetivos,
            'objetivos_completados': objetivos_completados
        })
    
   # Estadísticas generales
    total_metas = metas.count()
    metas_completadas = sum(1 for m in metas_data if m['progreso'] == 100)
    metas_en_progreso = total_metas - metas_completadas  # ← CALCULAR AQUÍ
    progreso_general = (metas_completadas / total_metas * 100) if total_metas > 0 else 0
    
    context = {
        'metas': metas_data,
        'total_metas': total_metas,
        'metas_completadas': metas_completadas,
        'metas_en_progreso': metas_en_progreso,  # ← AGREGAR
        'progreso_general': round(progreso_general, 1),
    }
    return render(request, 'metas/timeline_target_all.html', context)