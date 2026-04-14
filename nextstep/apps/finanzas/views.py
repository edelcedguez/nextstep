from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from decimal import Decimal
from .models import TipoGasto, ItemGasto, MetodoPago, Presupuesto, Gasto, AlertaPresupuesto, HistorialCambio
from .models import TarjetaCredito, DeudaPersonal, PayLater, PagoDeuda, PagoPayLater
from django.db import models as django_models
from django.db.models import Sum, Q
from datetime import datetime
from .services.alertas_service import AlertasService
# En apps/finanzas/views.py (cuando se excede presupuesto)
from apps.configuracion.services import ServicioAlertas
from apps.configuracion.models import LogAlerta

# ==================== VISTAS PRINCIPALES ====================

@login_required
def index(request):
    """Página principal de finanzas"""
    context = {
        'anio_actual': 2025,
    }
    return render(request, 'finanzas/index.html', context)


@login_required
def presupuestos_lista(request):
    """Lista de presupuestos con filtros avanzados"""
    # Obtener parámetros de filtro
    anio = request.GET.get('anio', datetime.now().year)
    tipo_id = request.GET.get('tipo')
    item_id = request.GET.get('item')
    metodo_id = request.GET.get('metodo')
    busqueda = request.GET.get('busqueda', '')
    orden = request.GET.get('orden', 'tipo')
    
    try:
        anio = int(anio)
    except ValueError:
        anio = datetime.now().year
    
    # Obtener datos para filtros
    tipos = TipoGasto.objects.filter(usuario=request.user, activo=True).order_by('orden', 'nombre')
    items = ItemGasto.objects.filter(tipo__usuario=request.user, activo=True).order_by('tipo__orden', 'orden', 'nombre')
    metodos_pago = MetodoPago.objects.filter(usuario=request.user, activo=True).order_by('orden', 'nombre')
    
    # Obtener presupuestos
    presupuestos = Presupuesto.objects.filter(usuario=request.user, anio=anio).select_related('tipo', 'item', 'metodo_pago')
    
    # Aplicar filtros
    if tipo_id:
        presupuestos = presupuestos.filter(tipo_id=tipo_id)
    if item_id:
        presupuestos = presupuestos.filter(item_id=item_id)
    if metodo_id:
        presupuestos = presupuestos.filter(metodo_pago_id=metodo_id)
    if busqueda:
        presupuestos = presupuestos.filter(
            Q(descripcion__icontains=busqueda) |
            Q(tipo__nombre__icontains=busqueda) |
            Q(item__nombre__icontains=busqueda) |
            Q(metodo_pago__nombre__icontains=busqueda)
        )
    
    # Aplicar ordenamiento
    if orden == 'tipo':
        presupuestos = presupuestos.order_by('tipo__orden')
    elif orden == 'item':
        presupuestos = presupuestos.order_by('item__orden')
    elif orden == 'monto':
        presupuestos = sorted(presupuestos, key=lambda p: float(p.total_anual()), reverse=True)
    else:
        presupuestos = presupuestos.order_by('tipo__orden', 'item__orden')
    
    meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 
             'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
    
    # Calcular totales
    totales_mensuales = []
    for i in range(12):
        total_mes = sum(getattr(p, meses[i].lower()) for p in presupuestos)
        totales_mensuales.append(total_mes)
    
    total_general = sum(p.total_anual() for p in presupuestos)
    
    context = {
        'anio': anio,
        'anos': list(range(2025, 2031)),
        'meses': meses,
        'presupuestos': presupuestos,
        'totales_mensuales': totales_mensuales,
        'total_general': total_general,
        'tipos': tipos,
        'items': items,
        'metodos_pago': metodos_pago,
        'tipo_seleccionado': tipo_id,
        'item_seleccionado': item_id,
        'metodo_seleccionado': metodo_id,
        'busqueda': busqueda,
        'orden': orden,
    }
    return render(request, 'finanzas/presupuestos.html', context)


# ==================== ALERTAS ====================

@login_required
def alertas_lista(request):
    """Lista de alertas del usuario"""
    
    # Aquí debes obtener las alertas de tu modelo
    # Si no tienes un modelo de alertas, puedes usar el servicio de alertas
    from apps.configuracion.models import LogAlerta
    
    alertas = LogAlerta.objects.filter(usuario=request.user).order_by('-fecha_envio')
    
    # Agrupar por tipo si es necesario
    alertas_por_tipo = {}
    for alerta in alertas:
        tipo = alerta.tipo_alerta
        if tipo not in alertas_por_tipo:
            alertas_por_tipo[tipo] = []
        alertas_por_tipo[tipo].append(alerta)
    
    context = {
        'alertas': alertas,
        'alertas_por_tipo': alertas_por_tipo,
        'total_alertas': alertas.count(),
        'alertas_no_leidas': alertas.filter(estado='pendiente').count(),
    }
    return render(request, 'finanzas/alertas_lista.html', context)


@login_required
def alertas_api(request):
    """API para obtener alertas (para dashboard)"""
    alertas = AlertaPresupuesto.objects.filter(usuario=request.user, leida=False)[:10]
    data = {
        'alertas': [
            {
                'id': a.id,
                'mensaje': a.mensaje,
                'monto_excedido': float(a.monto_excedido),
                'porcentaje_exceso': float(a.porcentaje_exceso),
                'creada_en': a.creada_en.strftime('%Y-%m-%d %H:%M'),
                'leida': a.leida
            }
            for a in alertas
        ]
    }
    return JsonResponse(data)


@login_required
def marcar_alerta(request, id):
    """Marcar alerta como leída"""
    alerta = get_object_or_404(AlertaPresupuesto, id=id, usuario=request.user)
    alerta.leida = True
    alerta.save()
    return JsonResponse({'status': 'ok'})


# ==================== HISTORIAL ====================

@login_required
def historial_lista(request):
    """Lista de historial de cambios"""
    historial = HistorialCambio.objects.filter(usuario=request.user)[:100]
    
    context = {
        'historial': historial,
        'total': historial.count(),
    }
    return render(request, 'finanzas/historial.html', context)


# ==================== COMPARATIVA ====================

@login_required
def comparativa(request):
    """Comparativa presupuesto vs gasto por mes y categoría"""
    anio = request.GET.get('anio', datetime.now().year)
    try:
        anio = int(anio)
    except ValueError:
        anio = datetime.now().year
    
    meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 
             'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
    
    # Obtener datos
    presupuestos = Presupuesto.objects.filter(usuario=request.user, anio=anio)
    gastos = Gasto.objects.filter(usuario=request.user, anio=anio)
    
    # Comparativa por mes
    comparativa_mensual = []
    for i, mes in enumerate(meses, 1):
        total_presupuesto = sum(p.get_mensual(i) for p in presupuestos)
        total_gasto = sum(g.get_mensual(i) for g in gastos)
        diferencia = total_presupuesto - total_gasto
        porcentaje = (total_gasto / total_presupuesto * 100) if total_presupuesto > 0 else 0
        
        comparativa_mensual.append({
            'mes': mes,
            'presupuesto': total_presupuesto,
            'gasto': total_gasto,
            'diferencia': diferencia,
            'porcentaje': porcentaje,
            'estado': 'excedido' if total_gasto > total_presupuesto else 'ok',
            'color': 'red' if total_gasto > total_presupuesto else 'green'
        })
    
    # Comparativa por categoría
    comparativa_categoria = []
    tipos = TipoGasto.objects.filter(usuario=request.user, activo=True)
    
    for tipo in tipos:
        presupuestos_tipo = presupuestos.filter(tipo=tipo)
        gastos_tipo = gastos.filter(tipo=tipo)
        
        total_presupuesto = sum(p.total_anual() for p in presupuestos_tipo)
        total_gasto = sum(g.total_anual() for g in gastos_tipo)
        diferencia = total_presupuesto - total_gasto
        
        comparativa_categoria.append({
            'tipo': tipo.nombre,
            'icono': tipo.icono,
            'presupuesto': total_presupuesto,
            'gasto': total_gasto,
            'diferencia': diferencia,
            'porcentaje': (total_gasto / total_presupuesto * 100) if total_presupuesto > 0 else 0,
            'estado': 'excedido' if total_gasto > total_presupuesto else 'ok'
        })
    
    # Totales generales
    total_presupuesto_general = sum(p.total_anual() for p in presupuestos)
    total_gasto_general = sum(g.total_anual() for g in gastos)
    
    context = {
        'anio': anio,
        'anos': list(range(2025, 2031)),
        'meses': meses,
        'comparativa_mensual': comparativa_mensual,
        'comparativa_categoria': comparativa_categoria,
        'total_presupuesto': total_presupuesto_general,
        'total_gasto': total_gasto_general,
        'diferencia_general': total_presupuesto_general - total_gasto_general,
        'porcentaje_general': (total_gasto_general / total_presupuesto_general * 100) if total_presupuesto_general > 0 else 0,
    }
    
    return render(request, 'finanzas/comparativa.html', context)


# ==================== FUNCIONES AUXILIARES ====================

def get_nombre_mes(mes):
    """Obtener nombre del mes"""
    meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 
             'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
    return meses[mes-1]


def registrar_historial(request, tipo, accion, registro_id, datos_anteriores=None, datos_nuevos=None, descripcion=""):
    """Registrar un cambio en el historial"""
    # Obtener IP del usuario
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    
    HistorialCambio.objects.create(
        usuario=request.user,
        tipo=tipo,
        accion=accion,
        registro_id=registro_id,
        datos_anteriores=datos_anteriores,
        datos_nuevos=datos_nuevos,
        descripcion=descripcion,
        ip_address=ip
    )


# ==================== CRUD PRESUPUESTOS ====================

@login_required
def presupuesto_crear(request):
    """Crear nuevo presupuesto"""
    if request.method == 'POST':
        tipo_id = request.POST.get('tipo_id')
        item_id = request.POST.get('item_id')
        metodo_pago_id = request.POST.get('metodo_pago')
        anio = request.POST.get('anio')
        descripcion = request.POST.get('descripcion', '')
        
        # Verificar si ya existe
        existe = Presupuesto.objects.filter(
            usuario=request.user,
            tipo_id=tipo_id,
            item_id=item_id,
            anio=anio
        ).exists()
        
        if existe:
            messages.error(request, 'Ya existe un presupuesto para este tipo e item')
            return redirect('finanzas:presupuestos')
        
        # Crear presupuesto
        presupuesto = Presupuesto(
            usuario=request.user,
            tipo_id=tipo_id,
            item_id=item_id,
            metodo_pago_id=metodo_pago_id if metodo_pago_id else None,
            anio=anio,
            descripcion=descripcion
        )
        
        # Guardar valores mensuales
        meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 
                 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
        
        for mes in meses:
            valor = request.POST.get(mes, '0')
            setattr(presupuesto, mes, Decimal(valor) if valor else Decimal('0'))
        
        presupuesto.save()
        
        # Registrar historial
        registrar_historial(
            request, 
            'PRESUPUESTO', 
            'CREAR', 
            presupuesto.id,
            descripcion=f"Presupuesto creado: {presupuesto.tipo.nombre} - {presupuesto.item.nombre}"
        )
        
        messages.success(request, 'Presupuesto creado correctamente')
        return redirect('finanzas:presupuestos')
    
    return redirect('finanzas:presupuestos')


@login_required
def presupuesto_editar(request, id):
    """Editar presupuesto existente"""
    presupuesto = get_object_or_404(Presupuesto, id=id, usuario=request.user)
    
    if request.method == 'POST':
        # Guardar datos anteriores para historial
        datos_anteriores = {
            'tipo_id': presupuesto.tipo_id,
            'item_id': presupuesto.item_id,
            'metodo_pago_id': presupuesto.metodo_pago_id,
            'descripcion': presupuesto.descripcion,
            'valores': {mes: float(getattr(presupuesto, mes)) for mes in ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']}
        }
        
        tipo_id = request.POST.get('tipo_id')
        item_id = request.POST.get('item_id')
        metodo_pago_id = request.POST.get('metodo_pago')
        descripcion = request.POST.get('descripcion', '')
        
        presupuesto.tipo_id = tipo_id
        presupuesto.item_id = item_id
        presupuesto.metodo_pago_id = metodo_pago_id if metodo_pago_id else None
        presupuesto.descripcion = descripcion
        
        # Guardar valores mensuales
        meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 
                 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
        
        for mes in meses:
            valor = request.POST.get(mes, '0')
            setattr(presupuesto, mes, Decimal(valor) if valor else Decimal('0'))
        
        presupuesto.save()
        
        # Registrar historial
        registrar_historial(
            request,
            'PRESUPUESTO',
            'EDITAR',
            presupuesto.id,
            datos_anteriores=datos_anteriores,
            descripcion=f"Presupuesto editado: {presupuesto.tipo.nombre} - {presupuesto.item.nombre}"
        )
        
        messages.success(request, 'Presupuesto actualizado correctamente')
        return redirect('finanzas:presupuestos')
    
    # GET - devolver datos para edición
    data = {
        'id': presupuesto.id,
        'tipo_id': presupuesto.tipo_id,
        'item_id': presupuesto.item_id,
        'metodo_pago_id': presupuesto.metodo_pago_id,
        'descripcion': presupuesto.descripcion,
        'enero': float(presupuesto.enero),
        'febrero': float(presupuesto.febrero),
        'marzo': float(presupuesto.marzo),
        'abril': float(presupuesto.abril),
        'mayo': float(presupuesto.mayo),
        'junio': float(presupuesto.junio),
        'julio': float(presupuesto.julio),
        'agosto': float(presupuesto.agosto),
        'septiembre': float(presupuesto.septiembre),
        'octubre': float(presupuesto.octubre),
        'noviembre': float(presupuesto.noviembre),
        'diciembre': float(presupuesto.diciembre),
    }
    return JsonResponse(data)


@login_required
def presupuesto_eliminar(request, id):
    """Eliminar presupuesto"""
    presupuesto = get_object_or_404(Presupuesto, id=id, usuario=request.user)
    nombre = f"{presupuesto.tipo.nombre} - {presupuesto.item.nombre}"
    presupuesto.delete()
    
    # Registrar historial
    registrar_historial(
        request,
        'PRESUPUESTO',
        'ELIMINAR',
        id,
        descripcion=f"Presupuesto eliminado: {nombre}"
    )
    
    messages.success(request, 'Presupuesto eliminado correctamente')
    return redirect('finanzas:presupuestos')


# ==================== CRUD GASTOS ====================

@login_required
def gastos_lista(request):
    """Lista de gastos con filtros"""
    anio = request.GET.get('anio', datetime.now().year)
    try:
        anio = int(anio)
    except ValueError:
        anio = datetime.now().year
    
    anos = list(range(2025, 2031))
    meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 
             'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
    
    # Obtener gastos del usuario
    gastos = Gasto.objects.filter(usuario=request.user, anio=anio).select_related('tipo', 'item', 'metodo_pago')
    
    # Calcular totales mensuales
    totales_mensuales = []
    for i in range(12):
        total_mes = sum(getattr(g, meses[i].lower()) for g in gastos)
        totales_mensuales.append(total_mes)
    
    # Calcular total general
    total_general = sum(g.total_anual() for g in gastos)
    
    # Obtener tipos, items y métodos de pago para el formulario
    tipos = TipoGasto.objects.filter(usuario=request.user, activo=True).order_by('orden', 'nombre')
    metodos_pago = MetodoPago.objects.filter(usuario=request.user, activo=True).order_by('orden', 'nombre')
    
    context = {
        'anio': anio,
        'anos': anos,
        'meses': meses,
        'gastos': gastos,
        'totales_mensuales': totales_mensuales,
        'total_general': total_general,
        'tipos': tipos,
        'metodos_pago': metodos_pago,
    }
    return render(request, 'finanzas/gastos.html', context)


@login_required
def gasto_crear(request):
    """Crear nuevo gasto"""
    if request.method == 'POST':
        tipo_id = request.POST.get('tipo_id')
        item_id = request.POST.get('item_id')
        metodo_pago_id = request.POST.get('metodo_pago')
        anio = request.POST.get('anio')
        descripcion = request.POST.get('descripcion', '')
        
        # Verificar si ya existe
        existe = Gasto.objects.filter(
            usuario=request.user,
            tipo_id=tipo_id,
            item_id=item_id,
            anio=anio
        ).exists()
        
        if existe:
            messages.error(request, 'Ya existe un gasto para este tipo e item')
            return redirect('finanzas:gastos')
        
        # Crear gasto
        gasto = Gasto(
            usuario=request.user,
            tipo_id=tipo_id,
            item_id=item_id,
            metodo_pago_id=metodo_pago_id if metodo_pago_id else None,
            anio=anio,
            descripcion=descripcion
        )
        
        # Guardar valores mensuales
        meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 
                 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
        
        for mes in meses:
            valor = request.POST.get(mes, '0')
            setattr(gasto, mes, Decimal(valor) if valor else Decimal('0'))
        
        gasto.save()
        # Verificar alertas después de crear el gasto
        AlertasService.verificar_alertas(request.user, anio=int(anio))
        messages.success(request, 'Gasto creado correctamente')
        return redirect('finanzas:gastos')
    
        if total_gastado > presupuesto.monto:
            mensaje = f"⚠️ Has excedido el presupuesto de '{categoria_nombre}'. Gastado: ${total_gastado}, Presupuesto: ${presupuesto.monto}"
            ServicioAlertas.procesar_alertas(request.user, 'presupuesto', mensaje)
    
    return redirect('finanzas:gastos')


@login_required
def gasto_editar(request, id):
    """Editar gasto existente"""
    gasto = get_object_or_404(Gasto, id=id, usuario=request.user)
    
    if request.method == 'POST':
        tipo_id = request.POST.get('tipo_id')
        item_id = request.POST.get('item_id')
        metodo_pago_id = request.POST.get('metodo_pago')
        descripcion = request.POST.get('descripcion', '')
        
        gasto.tipo_id = tipo_id
        gasto.item_id = item_id
        gasto.metodo_pago_id = metodo_pago_id if metodo_pago_id else None
        gasto.descripcion = descripcion
        
        # Guardar valores mensuales
        meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 
                 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
        
        for mes in meses:
            valor = request.POST.get(mes, '0')
            setattr(gasto, mes, Decimal(valor) if valor else Decimal('0'))
        
        gasto.save()
         # Verificar alertas después de editar el gasto
        AlertasService.verificar_alertas(request.user, anio=gasto.anio)
        messages.success(request, 'Gasto actualizado correctamente')
        return redirect('finanzas:gastos')
    
    # GET - devolver datos para edición
    data = {
        'id': gasto.id,
        'tipo_id': gasto.tipo_id,
        'item_id': gasto.item_id,
        'metodo_pago_id': gasto.metodo_pago_id,
        'descripcion': gasto.descripcion,
        'enero': float(gasto.enero),
        'febrero': float(gasto.febrero),
        'marzo': float(gasto.marzo),
        'abril': float(gasto.abril),
        'mayo': float(gasto.mayo),
        'junio': float(gasto.junio),
        'julio': float(gasto.julio),
        'agosto': float(gasto.agosto),
        'septiembre': float(gasto.septiembre),
        'octubre': float(gasto.octubre),
        'noviembre': float(gasto.noviembre),
        'diciembre': float(gasto.diciembre),
    }
    return JsonResponse(data)


@login_required
def gasto_eliminar(request, id):
    """Eliminar gasto"""
    gasto = get_object_or_404(Gasto, id=id, usuario=request.user)
    gasto.delete()
    messages.success(request, 'Gasto eliminado correctamente')
    return redirect('finanzas:gastos')


# ==================== API ====================

@login_required
def items_por_tipo(request):
    """API para obtener items de un tipo específico"""
    tipo_id = request.GET.get('tipo_id')
    if tipo_id:
        items = ItemGasto.objects.filter(tipo_id=tipo_id, activo=True).order_by('orden', 'nombre')
        data = {
            'items': [{'id': i.id, 'nombre': i.nombre} for i in items]
        }
    else:
        data = {'items': []}
    return JsonResponse(data)


# ==================== FUNCIÓN PARA VERIFICAR ALERTAS ====================

def verificar_alertas(request):
    """Verificar y crear alertas de presupuestos excedidos"""
    anio = datetime.now().year
    mes_actual = datetime.now().month
    
    presupuestos = Presupuesto.objects.filter(usuario=request.user, anio=anio)
    gastos = Gasto.objects.filter(usuario=request.user, anio=anio)
    
    alertas_creadas = 0
    
    # Verificar excedidos mensuales
    for p in presupuestos:
        gasto = gastos.filter(tipo=p.tipo, item=p.item).first()
        if gasto:
            valor_presupuesto = p.get_mensual(mes_actual)
            valor_gasto = gasto.get_mensual(mes_actual)
            
            if valor_gasto > valor_presupuesto and valor_presupuesto > 0:
                excedido = valor_gasto - valor_presupuesto
                porcentaje = (excedido / valor_presupuesto) * 100
                
                existe = AlertaPresupuesto.objects.filter(
                    usuario=request.user,
                    tipo='MENSUAL',
                    mensaje__icontains=f"{p.tipo.nombre} - {p.item.nombre}",
                    creada_en__year=anio,
                    creada_en__month=mes_actual
                ).exists()
                
                if not existe:
                    AlertaPresupuesto.objects.create(
                        usuario=request.user,
                        tipo='MENSUAL',
                        mensaje=f"Presupuesto excedido en {p.tipo.nombre} - {p.item.nombre} para {get_nombre_mes(mes_actual)}",
                        monto_excedido=excedido,
                        porcentaje_exceso=porcentaje
                    )
                    alertas_creadas += 1
    
    return alertas_creadas

@login_required
def alertas_lista(request):
    """Lista de alertas del usuario"""
    alertas = AlertaPresupuesto.objects.filter(usuario=request.user)
    no_leidas = alertas.filter(leida=False).count()
    
    # Filtrar por tipo
    tipo_filtro = request.GET.get('tipo')
    if tipo_filtro:
        alertas = alertas.filter(tipo=tipo_filtro)
    
    context = {
        'alertas': alertas,
        'no_leidas': no_leidas,
        'total': alertas.count(),
        'tipos_alertas': AlertaPresupuesto.TIPO_CHOICES,
        'tipo_seleccionado': tipo_filtro,
    }
    return render(request, 'finanzas/alertas.html', context)


@login_required
def alertas_api(request):
    """API para obtener alertas (para dashboard)"""
    alertas = AlertaPresupuesto.objects.filter(usuario=request.user, leida=False)[:10]
    data = {
        'alertas': [
            {
                'id': a.id,
                'mensaje': a.mensaje,
                'monto_excedido': float(a.monto_excedido),
                'porcentaje_exceso': float(a.porcentaje_exceso),
                'creada_en': a.creada_en.strftime('%Y-%m-%d %H:%M'),
                'leida': a.leida,
                'tipo': a.tipo,
                'tipo_gasto': a.tipo_gasto,
                'item_gasto': a.item_gasto,
                'mes': a.mes,
                'anio': a.anio
            }
            for a in alertas
        ]
    }
    return JsonResponse(data)


@login_required
def marcar_alerta(request, id):
    """Marcar alerta como leída"""
    alerta = get_object_or_404(AlertaPresupuesto, id=id, usuario=request.user)
    alerta.leida = True
    alerta.save()
    return JsonResponse({'status': 'ok'})


@login_required
def eliminar_alerta(request, id):
    """Eliminar una alerta"""
    alerta = get_object_or_404(AlertaPresupuesto, id=id, usuario=request.user)
    alerta.delete()
    messages.success(request, 'Alerta eliminada')
    return redirect('finanzas:alertas')


@login_required
def eliminar_todas_alertas(request):
    """Eliminar todas las alertas leídas"""
    AlertaPresupuesto.objects.filter(usuario=request.user, leida=True).delete()
    messages.success(request, 'Alertas leídas eliminadas')
    return redirect('finanzas:alertas')


@login_required
def deudas_dashboard(request):
    """Dashboard de deudas dentro de finanzas"""
    tarjetas = TarjetaCredito.objects.filter(usuario=request.user)
    deudas_personales = DeudaPersonal.objects.filter(usuario=request.user)
    paylater = PayLater.objects.filter(usuario=request.user)
    
    context = {
        'tarjetas': tarjetas,
        'deudas_personales': deudas_personales,
        'paylater': paylater,
        'balance_tarjetas': tarjetas.aggregate(total=Sum('balance_actual'))['total'] or 0,
        'total_tarjetas': tarjetas.count(),
        'total_deudas_personales': deudas_personales.aggregate(total=Sum('balance_restante'))['total'] or 0,
        'total_paylater': paylater.aggregate(total=Sum('balance_adeudado'))['total'] or 0,
    }
    return render(request, 'finanzas/deudas_dashboard.html', context)


# CRUD Tarjetas de Crédito
@login_required
def tarjeta_list(request):
    tarjetas = TarjetaCredito.objects.filter(usuario=request.user)
    return render(request, 'finanzas/tarjeta_list.html', {'tarjetas': tarjetas})


@login_required
def tarjeta_create(request):
    if request.method == 'POST':
        tarjeta = TarjetaCredito.objects.create(
            usuario=request.user,
            nombre=request.POST.get('nombre'),
            banco=request.POST.get('banco'),
            numero_tarjeta=request.POST.get('numero_tarjeta'),
            fecha_corte=int(request.POST.get('fecha_corte')),
            fecha_pago=int(request.POST.get('fecha_pago')),
            limite_credito=request.POST.get('limite_credito'),
            balance_actual=request.POST.get('balance_actual', 0),
            tasa_interes=request.POST.get('tasa_interes', 0),
            color=request.POST.get('color', '#3498db'),
        )
        messages.success(request, f'Tarjeta "{tarjeta.nombre}" creada')
        return redirect('finanzas:tarjeta_list')
    return render(request, 'finanzas/tarjeta_form.html')


@login_required
def tarjeta_edit(request, tarjeta_id):
    tarjeta = get_object_or_404(TarjetaCredito, id=tarjeta_id, usuario=request.user)
    if request.method == 'POST':
        tarjeta.nombre = request.POST.get('nombre')
        tarjeta.banco = request.POST.get('banco')
        tarjeta.numero_tarjeta = request.POST.get('numero_tarjeta')
        tarjeta.fecha_corte = int(request.POST.get('fecha_corte'))
        tarjeta.fecha_pago = int(request.POST.get('fecha_pago'))
        tarjeta.limite_credito = request.POST.get('limite_credito')
        tarjeta.balance_actual = request.POST.get('balance_actual')
        tarjeta.tasa_interes = request.POST.get('tasa_interes')
        tarjeta.color = request.POST.get('color')
        tarjeta.activa = request.POST.get('activa') == 'on'
        tarjeta.save()
        messages.success(request, f'Tarjeta "{tarjeta.nombre}" actualizada')
        return redirect('finanzas:tarjeta_list')
    return render(request, 'finanzas/tarjeta_form.html', {'tarjeta': tarjeta})


@login_required
def tarjeta_delete(request, tarjeta_id):
    tarjeta = get_object_or_404(TarjetaCredito, id=tarjeta_id, usuario=request.user)
    if request.method == 'POST':
        nombre = tarjeta.nombre
        tarjeta.delete()
        messages.success(request, f'Tarjeta "{nombre}" eliminada')
        return redirect('finanzas:tarjeta_list')
    return render(request, 'finanzas/tarjeta_confirm_delete.html', {'tarjeta': tarjeta})


# CRUD Deudas Personales
@login_required
def deuda_personal_list(request):
    deudas = DeudaPersonal.objects.filter(usuario=request.user)
    return render(request, 'finanzas/deuda_personal_list.html', {'deudas': deudas})


@login_required
def deuda_personal_create(request):
    if request.method == 'POST':
        deuda = DeudaPersonal.objects.create(
            usuario=request.user,
            nombre=request.POST.get('nombre'),
            acreedor=request.POST.get('acreedor'),
            monto_total=request.POST.get('monto_total'),
            balance_restante=request.POST.get('balance_restante'),
            tasa_interes=request.POST.get('tasa_interes', 0),
            fecha_inicio=request.POST.get('fecha_inicio'),
            fecha_estimada_pago=request.POST.get('fecha_estimada_pago') or None,
            notas=request.POST.get('notas'),
        )
        messages.success(request, f'Deuda "{deuda.nombre}" creada')
        return redirect('finanzas:deuda_personal_list')
    return render(request, 'finanzas/deuda_personal_form.html')


@login_required
def deuda_personal_edit(request, deuda_id):
    deuda = get_object_or_404(DeudaPersonal, id=deuda_id, usuario=request.user)
    if request.method == 'POST':
        deuda.nombre = request.POST.get('nombre')
        deuda.acreedor = request.POST.get('acreedor')
        deuda.monto_total = request.POST.get('monto_total')
        deuda.balance_restante = request.POST.get('balance_restante')
        deuda.tasa_interes = request.POST.get('tasa_interes')
        deuda.fecha_inicio = request.POST.get('fecha_inicio')
        deuda.fecha_estimada_pago = request.POST.get('fecha_estimada_pago') or None
        deuda.estado = request.POST.get('estado')
        deuda.notas = request.POST.get('notas')
        deuda.save()
        messages.success(request, f'Deuda "{deuda.nombre}" actualizada')
        return redirect('finanzas:deuda_personal_list')
    return render(request, 'finanzas/deuda_personal_form.html', {'deuda': deuda})


@login_required
def deuda_personal_delete(request, deuda_id):
    deuda = get_object_or_404(DeudaPersonal, id=deuda_id, usuario=request.user)
    if request.method == 'POST':
        nombre = deuda.nombre
        deuda.delete()
        messages.success(request, f'Deuda "{nombre}" eliminada')
        return redirect('finanzas:deuda_personal_list')
    return render(request, 'finanzas/deuda_personal_confirm_delete.html', {'deuda': deuda})


@login_required
def agregar_pago_deuda(request, deuda_id):
    deuda = get_object_or_404(DeudaPersonal, id=deuda_id, usuario=request.user)
    if request.method == 'POST':
        monto = float(request.POST.get('monto'))
        if monto > deuda.balance_restante:
            messages.error(request, 'El pago no puede ser mayor al balance restante')
            return redirect('finanzas:deuda_personal_list')
        
        PagoDeuda.objects.create(
            deuda=deuda,
            fecha=request.POST.get('fecha'),
            monto=monto,
            metodo=request.POST.get('metodo'),
            referencia=request.POST.get('referencia'),
            notas=request.POST.get('notas'),
        )
        messages.success(request, f'Pago de ${monto:,.2f} registrado')
        return redirect('finanzas:deuda_personal_list')
    return render(request, 'finanzas/pago_deuda_form.html', {'deuda': deuda})


# CRUD Pay Later
@login_required
def paylater_list(request):
    paylaters = PayLater.objects.filter(usuario=request.user)
    return render(request, 'finanzas/paylater_list.html', {'paylaters': paylaters})


@login_required
def paylater_create(request):
    if request.method == 'POST':
        paylater = PayLater.objects.create(
            usuario=request.user,
            financiador=request.POST.get('financiador'),
            nombre_compra=request.POST.get('nombre_compra'),
            monto_total=request.POST.get('monto_total'),
            balance_adeudado=request.POST.get('balance_adeudado'),
            cuotas=int(request.POST.get('cuotas', 1)),
            cuotas_pagadas=int(request.POST.get('cuotas_pagadas', 0)),
            fecha_compra=request.POST.get('fecha_compra'),
            fecha_proximo_pago=request.POST.get('fecha_proximo_pago') or None,
            notas=request.POST.get('notas'),
        )
        messages.success(request, f'Registro "{paylater.nombre_compra}" creado')
        return redirect('finanzas:paylater_list')
    return render(request, 'finanzas/paylater_form.html')


@login_required
def paylater_edit(request, paylater_id):
    paylater = get_object_or_404(PayLater, id=paylater_id, usuario=request.user)
    if request.method == 'POST':
        paylater.financiador = request.POST.get('financiador')
        paylater.nombre_compra = request.POST.get('nombre_compra')
        paylater.monto_total = request.POST.get('monto_total')
        paylater.balance_adeudado = request.POST.get('balance_adeudado')
        paylater.cuotas = int(request.POST.get('cuotas', 1))
        paylater.cuotas_pagadas = int(request.POST.get('cuotas_pagadas', 0))
        paylater.fecha_compra = request.POST.get('fecha_compra')
        paylater.fecha_proximo_pago = request.POST.get('fecha_proximo_pago') or None
        paylater.estado = request.POST.get('estado')
        paylater.notas = request.POST.get('notas')
        paylater.save()
        messages.success(request, f'Registro "{paylater.nombre_compra}" actualizado')
        return redirect('finanzas:paylater_list')
    return render(request, 'finanzas/paylater_form.html', {'paylater': paylater})


@login_required
def paylater_delete(request, paylater_id):
    paylater = get_object_or_404(PayLater, id=paylater_id, usuario=request.user)
    if request.method == 'POST':
        nombre = paylater.nombre_compra
        paylater.delete()
        messages.success(request, f'Registro "{nombre}" eliminado')
        return redirect('finanzas:paylater_list')
    return render(request, 'finanzas/paylater_confirm_delete.html', {'paylater': paylater})


@login_required
def agregar_pago_paylater(request, paylater_id):
    paylater = get_object_or_404(PayLater, id=paylater_id, usuario=request.user)
    if request.method == 'POST':
        monto = float(request.POST.get('monto'))
        if monto > paylater.balance_adeudado:
            messages.error(request, 'El pago no puede ser mayor al balance adeudado')
            return redirect('finanzas:paylater_list')
        
        cuota_numero = paylater.cuotas_pagadas + 1
        
        PagoPayLater.objects.create(
            paylater=paylater,
            fecha=request.POST.get('fecha'),
            monto=monto,
            cuota_numero=cuota_numero,
            referencia=request.POST.get('referencia'),
        )
        messages.success(request, f'Pago de ${monto:,.2f} registrado')
        return redirect('finanzas:paylater_list')
    return render(request, 'finanzas/pago_paylater_form.html', {'paylater': paylater})