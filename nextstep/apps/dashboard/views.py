# apps/dashboard/views.py
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.utils import timezone
from datetime import datetime
from decimal import Decimal

# Importar modelos
try:
    from apps.metas.models import Meta, Objetivo, Tarea, TareaDiaria
except ImportError:
    Meta = Objetivo = Tarea = TareaDiaria = None

# Importar modelos de finanzas para las gráficas
try:
    from apps.finanzas.models import Presupuesto, Gasto, Categoria
except ImportError:
    Presupuesto = Gasto = Categoria = None


@login_required
def index(request):
    """Vista principal del dashboard"""
    
    fecha_actual = timezone.now().date()
    anio = request.GET.get('anio', datetime.now().year)
    try:
        anio = int(anio)
    except:
        anio = datetime.now().year
    
    # ============================================================
    # ESTADÍSTICAS DE METAS (YA EXISTENTES)
    # ============================================================
    
    total_metas = Meta.objects.count() if Meta else 0
    
    metas_completadas = 0
    if Meta:
        for meta in Meta.objects.all():
            if meta.progreso >= 100:
                metas_completadas += 1
    
    total_objetivos = Objetivo.objects.count() if Objetivo else 0
    total_tareas = Tarea.objects.count() if Tarea else 0
    tareas_completadas = Tarea.objects.filter(estado='completada').count() if Tarea else 0
    
    if total_tareas > 0:
        porcentaje_tareas = round((tareas_completadas / total_tareas) * 100, 1)
    else:
        porcentaje_tareas = 0
    
    tareas_hoy = TareaDiaria.objects.filter(
        fecha=fecha_actual,
        completada=True
    ).count() if TareaDiaria else 0
    
    # ============================================================
    # DATOS PARA EL TIMELINE (Metas Personales)
    # ============================================================
    
    metas_personales_timeline = []
    if Meta:
        for meta in Meta.objects.all().order_by('orden', 'fecha_inicio', 'created_at'):
            total_objetivos_meta = meta.objetivos.count()
            objetivos_completados = 0
            
            for objetivo in meta.objetivos.all():
                total_tareas_obj = objetivo.tareas.count()
                tareas_completadas_obj = 0
                
                for tarea in objetivo.tareas.all():
                    if tarea.subtareas.count() > 0:
                        completadas = tarea.subtareas.filter(completada=True).count()
                        if completadas == tarea.subtareas.count():
                            tareas_completadas_obj += 1
                    else:
                        if tarea.estado == 'completada':
                            tareas_completadas_obj += 1
                
                if total_tareas_obj > 0 and tareas_completadas_obj == total_tareas_obj:
                    objetivos_completados += 1
            
            progreso = (objetivos_completados / total_objetivos_meta * 100) if total_objetivos_meta > 0 else 0
            
            if progreso == 100:
                estado = 'completed'
            elif progreso > 0:
                estado = 'in-progress'
            else:
                estado = 'pending'
            
            metas_personales_timeline.append({
                'id': meta.id,
                'nombre': meta.nombre,
                'descripcion': meta.descripcion,
                'progreso': round(progreso, 1),
                'estado': estado,
                'prioridad': meta.prioridad,
                'fecha_inicio': meta.fecha_inicio,
                'fecha_fin': meta.fecha_fin,
                'total_objetivos': total_objetivos_meta,
                'objetivos_completados': objetivos_completados
            })
    
    total_metas_personales = len(metas_personales_timeline)
    metas_completadas_personales = sum(1 for m in metas_personales_timeline if m['estado'] == 'completed')
    progreso_metas_personales = (metas_completadas_personales / total_metas_personales * 100) if total_metas_personales > 0 else 0
    progreso_general = (metas_completadas / total_metas * 100) if total_metas > 0 else 0
    
    # ============================================================
    # NUEVAS VARIABLES PARA GRÁFICAS (AGREGADAS SIN ELIMINAR NADA)
    # ============================================================
    
    # Años disponibles para el selector
    anos_disponibles = list(range(2023, datetime.now().year + 2))
    
    # Meses del año
    meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 
             'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
    
    # Calcular datos mensuales de presupuestos y gastos
    presupuestos_mensuales = []
    gastos_mensuales = []
    ahorro_mensual = []
    
    if Presupuesto and Gasto:
        for mes in range(1, 13):
            # Presupuesto del mes
            presupuesto_mes = Presupuesto.objects.filter(
                usuario=request.user,
                anio=anio,
                mes=mes
            ).aggregate(total=Sum('monto'))['total'] or 0
            presupuestos_mensuales.append(float(presupuesto_mes))
            
            # Gastos del mes
            gasto_mes = Gasto.objects.filter(
                usuario=request.user,
                fecha__year=anio,
                fecha__month=mes
            ).aggregate(total=Sum('monto'))['total'] or 0
            gastos_mensuales.append(float(gasto_mes))
            
            # Ahorro = Presupuesto - Gastos
            ahorro_mensual.append(float(presupuesto_mes) - float(gasto_mes))
        
        # Totales del año
        total_presupuesto = sum(presupuestos_mensuales)
        total_gastos = sum(gastos_mensuales)
        diferencia = total_presupuesto - total_gastos
        porcentaje_ejecucion = (total_gastos / total_presupuesto * 100) if total_presupuesto > 0 else 0
        ingreso_mensual = total_presupuesto / 12 if total_presupuesto > 0 else 0
        
        # Datos para gráfica de categorías
        categorias_data = []
        if Categoria:
            categorias = Categoria.objects.filter(usuario=request.user, activo=True)
            for cat in categorias:
                total = Gasto.objects.filter(
                    usuario=request.user,
                    categoria=cat,
                    fecha__year=anio
                ).aggregate(total=Sum('monto'))['total'] or 0
                if total > 0:
                    categorias_data.append({
                        'nombre': cat.nombre,
                        'valor': float(total)
                    })
    else:
        total_presupuesto = 0
        total_gastos = 0
        diferencia = 0
        porcentaje_ejecucion = 0
        ingreso_mensual = 0
        categorias_data = []
    
    # Alertas no leídas (puedes ajustar según tu lógica)
    alertas_no_leidas = 0
    
    # ============================================================
    # CONTEXTO (MANTIENE TODAS LAS VARIABLES EXISTENTES Y AGREGA NUEVAS)
    # ============================================================
    
    context = {
        # Variables existentes (no se eliminan)
        'total_metas': total_metas,
        'metas_completadas': metas_completadas,
        'total_objetivos': total_objetivos,
        'total_tareas': total_tareas,
        'tareas_completadas': tareas_completadas,
        'porcentaje_tareas': porcentaje_tareas,
        'tareas_hoy': tareas_hoy,
        'progreso_general': round(progreso_general, 1),
        'metas_personales_timeline': metas_personales_timeline,
        'total_metas_personales': total_metas_personales,
        'progreso_metas_personales': round(progreso_metas_personales, 1),
        
        # Nuevas variables para el dashboard financiero (agregadas)
        'anio': anio,
        'anos_disponibles': anos_disponibles,
        'meses': meses,
        'presupuestos_mensuales': presupuestos_mensuales,
        'gastos_mensuales': gastos_mensuales,
        'ahorro_mensual': ahorro_mensual,
        'total_presupuesto': total_presupuesto,
        'total_gastos': total_gastos,
        'diferencia': diferencia,
        'porcentaje_ejecucion': porcentaje_ejecucion,
        'ingreso_mensual': ingreso_mensual,
        'categorias_data': categorias_data,
        'alertas_no_leidas': alertas_no_leidas,
    }
    
    return render(request, 'dashboard/index.html', context)