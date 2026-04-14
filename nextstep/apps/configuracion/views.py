from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
#from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import login_required   #staff_member_required
from django.http import JsonResponse
from apps.finanzas.models import TipoGasto, ItemGasto, MetodoPago, Ingreso
from decimal import Decimal
from apps.finanzas.models import Ingreso
from apps.metas.models import TipoMeta
from django.urls import reverse


@login_required
def index(request):
    """Página principal de configuración"""
    tipos_meta = TipoMeta.objects.all().order_by('orden')
    
    # Contar configuraciones de alertas activas
    total_alertas = ConfiguracionAlertas.objects.filter(
        usuario=request.user, 
        activa=True
    ).count()
    
    context = {
        'total_tipos': TipoGasto.objects.filter(usuario=request.user).count(),
        'total_items': ItemGasto.objects.filter(tipo__usuario=request.user).count(),
        'total_metodos': MetodoPago.objects.filter(usuario=request.user).count(),
        'total_ingresos': Ingreso.objects.filter(usuario=request.user).count(),
        'tipos_activos': TipoGasto.objects.filter(usuario=request.user, activo=True).count(),
        'metodos_activos': MetodoPago.objects.filter(usuario=request.user, activo=True).count(),
        'tipos': tipos_meta,
        'total_tipos_meta': tipos_meta.count(),
        'activos_tipos_meta': tipos_meta.filter(activo=True).count(),
        'total_alertas': total_alertas,  # Nueva variable
    }
    return render(request, 'configuracion/index.html', context)


# ==================== TIPOS DE GASTO ====================

@login_required
def tipos_gasto_lista(request):
    """Lista y gestión de tipos de gasto"""
    tipos = TipoGasto.objects.filter(usuario=request.user).order_by('orden', 'nombre')
    
    if request.method == 'POST':
        tipo_id = request.POST.get('tipo_id')
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion', '')
        icono = request.POST.get('icono', '📌')
        activo = request.POST.get('activo') == 'on'
        orden = request.POST.get('orden', 0)
        
        if not nombre:
            messages.error(request, 'El nombre es obligatorio')
            return redirect('configuracion:tipos_gasto')
        
        try:
            if tipo_id:
                tipo = get_object_or_404(TipoGasto, id=tipo_id, usuario=request.user)
                tipo.nombre = nombre
                tipo.descripcion = descripcion
                tipo.icono = icono
                tipo.activo = activo
                tipo.orden = orden
                tipo.save()
                messages.success(request, f'Tipo "{nombre}" actualizado correctamente')
            else:
                TipoGasto.objects.create(
                    usuario=request.user,
                    nombre=nombre,
                    descripcion=descripcion,
                    icono=icono,
                    activo=activo,
                    orden=orden
                )
                messages.success(request, f'Tipo "{nombre}" creado correctamente')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
        
        return redirect('configuracion:tipos_gasto')
    
    context = {
        'tipos': tipos,
        'total_tipos': tipos.count(),
        'activos': tipos.filter(activo=True).count(),
    }
    return render(request, 'configuracion/tipos_gasto.html', context)


@login_required
def tipo_gasto_editar(request, id):
    """API para obtener datos de un tipo para editar"""
    tipo = get_object_or_404(TipoGasto, id=id, usuario=request.user)
    return JsonResponse({
        'id': tipo.id,
        'nombre': tipo.nombre,
        'descripcion': tipo.descripcion,
        'icono': tipo.icono,
        'activo': tipo.activo,
        'orden': tipo.orden,
    })


@login_required
def tipo_gasto_eliminar(request, id):
    """Eliminar un tipo de gasto"""
    tipo = get_object_or_404(TipoGasto, id=id, usuario=request.user)
    nombre = tipo.nombre
    
    # Verificar si tiene items asociados
    items_count = tipo.items.count()
    if items_count > 0:
        messages.error(request, f'No se puede eliminar "{nombre}" porque tiene {items_count} items asociados')
    else:
        tipo.delete()
        messages.success(request, f'Tipo "{nombre}" eliminado correctamente')
    
    return redirect('configuracion:tipos_gasto')


# ==================== ITEMS DE GASTO ====================

@login_required
def items_gasto_lista(request):
    """Lista y gestión de items de gasto"""
    tipos = TipoGasto.objects.filter(usuario=request.user, activo=True).order_by('orden', 'nombre')
    tipo_seleccionado = None
    tipo_id = request.GET.get('tipo')
    
    if tipo_id:
        tipo_seleccionado = get_object_or_404(TipoGasto, id=tipo_id, usuario=request.user)
        items = ItemGasto.objects.filter(tipo=tipo_seleccionado).order_by('orden', 'nombre')
    else:
        items = ItemGasto.objects.filter(tipo__usuario=request.user).order_by('tipo__orden', 'orden', 'nombre')
    
    if request.method == 'POST':
        item_id = request.POST.get('item_id')
        tipo_id_post = request.POST.get('tipo_id')
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion', '')
        activo = request.POST.get('activo') == 'on'
        orden = request.POST.get('orden', 0)
        
        if not tipo_id_post or not nombre:
            messages.error(request, 'Tipo y nombre son obligatorios')
            return redirect(f'/configuracion/items-gasto/?tipo={tipo_id_post}')
        
        try:
            tipo = get_object_or_404(TipoGasto, id=tipo_id_post, usuario=request.user)
            
            if item_id:
                item = get_object_or_404(ItemGasto, id=item_id, tipo__usuario=request.user)
                item.tipo = tipo
                item.nombre = nombre
                item.descripcion = descripcion
                item.activo = activo
                item.orden = orden
                item.save()
                messages.success(request, f'Item "{nombre}" actualizado correctamente')
            else:
                ItemGasto.objects.create(
                    tipo=tipo,
                    nombre=nombre,
                    descripcion=descripcion,
                    activo=activo,
                    orden=orden
                )
                messages.success(request, f'Item "{nombre}" creado correctamente')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
        
        return redirect(f'/configuracion/items-gasto/?tipo={tipo_id_post}')
    
    context = {
        'items': items,
        'tipos': tipos,
        'tipo_seleccionado': tipo_seleccionado,
        'total_items': items.count(),
    }
    return render(request, 'configuracion/items_gasto.html', context)


@login_required
def item_gasto_editar(request, id):
    """API para obtener datos de un item para editar"""
    item = get_object_or_404(ItemGasto, id=id, tipo__usuario=request.user)
    return JsonResponse({
        'id': item.id,
        'tipo_id': item.tipo.id,
        'nombre': item.nombre,
        'descripcion': item.descripcion,
        'activo': item.activo,
        'orden': item.orden,
    })


@login_required
def item_gasto_eliminar(request, id):
    """Eliminar un item de gasto"""
    item = get_object_or_404(ItemGasto, id=id, tipo__usuario=request.user)
    nombre = item.nombre
    tipo_id = item.tipo.id
    item.delete()
    messages.success(request, f'Item "{nombre}" eliminado correctamente')
    return redirect(f'/configuracion/items-gasto/?tipo={tipo_id}')


# ==================== MÉTODOS DE PAGO ====================

@login_required
def metodos_pago_lista(request):
    """Lista y gestión de métodos de pago"""
    metodos = MetodoPago.objects.filter(usuario=request.user).order_by('orden', 'nombre')
    
    if request.method == 'POST':
        metodo_id = request.POST.get('metodo_id')
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion', '')
        icono = request.POST.get('icono', '💳')
        activo = request.POST.get('activo') == 'on'
        orden = request.POST.get('orden', 0)
        
        if not nombre:
            messages.error(request, 'El nombre es obligatorio')
            return redirect('configuracion:metodos_pago')
        
        try:
            if metodo_id:
                metodo = get_object_or_404(MetodoPago, id=metodo_id, usuario=request.user)
                metodo.nombre = nombre
                metodo.descripcion = descripcion
                metodo.icono = icono
                metodo.activo = activo
                metodo.orden = orden
                metodo.save()
                messages.success(request, f'Método "{nombre}" actualizado correctamente')
            else:
                MetodoPago.objects.create(
                    usuario=request.user,
                    nombre=nombre,
                    descripcion=descripcion,
                    icono=icono,
                    activo=activo,
                    orden=orden
                )
                messages.success(request, f'Método "{nombre}" creado correctamente')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
        
        return redirect('configuracion:metodos_pago')
    
    context = {
        'metodos': metodos,
        'total_metodos': metodos.count(),
        'activos': metodos.filter(activo=True).count(),
    }
    return render(request, 'configuracion/metodos_pago.html', context)


@login_required
def metodo_pago_editar(request, id):
    """API para obtener datos de un método para editar"""
    metodo = get_object_or_404(MetodoPago, id=id, usuario=request.user)
    return JsonResponse({
        'id': metodo.id,
        'nombre': metodo.nombre,
        'descripcion': metodo.descripcion,
        'icono': metodo.icono,
        'activo': metodo.activo,
        'orden': metodo.orden,
    })


@login_required
def metodo_pago_eliminar(request, id):
    """Eliminar un método de pago"""
    metodo = get_object_or_404(MetodoPago, id=id, usuario=request.user)
    nombre = metodo.nombre
    metodo.delete()
    messages.success(request, f'Método "{nombre}" eliminado correctamente')
    return redirect('configuracion:metodos_pago')


@login_required
def metodo_pago_toggle(request, id):
    """Activar/desactivar un método de pago"""
    metodo = get_object_or_404(MetodoPago, id=id, usuario=request.user)
    metodo.activo = not metodo.activo
    metodo.save()
    estado = "activado" if metodo.activo else "desactivado"
    messages.success(request, f'Método "{metodo.nombre}" {estado}')
    return redirect('configuracion:metodos_pago')

# ==================== INGRESOS ====================

from decimal import Decimal
from datetime import datetime
from apps.finanzas.models import Ingreso

@login_required
def ingresos_lista(request):
    """Lista y gestión de ingresos por año"""
    anio = request.GET.get('anio', datetime.now().year)
    try:
        anio = int(anio)
    except ValueError:
        anio = datetime.now().year
    
    anos = list(range(2025, datetime.now().year + 3))
    
    # Obtener ingresos del usuario
    ingresos_fijos = Ingreso.objects.filter(usuario=request.user, tipo='FIJO', anio=anio).first()
    ingresos_overtime = Ingreso.objects.filter(usuario=request.user, tipo='OVERTIME', anio=anio).first()
    ingresos_bonos = Ingreso.objects.filter(usuario=request.user, tipo='BONO', anio=anio).first()
    ingresos_otros = Ingreso.objects.filter(usuario=request.user, tipo='OTROS', anio=anio).first()
    
    meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 
             'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
    
    # Calcular totales mensuales
    totales_mensuales = []
    for i in range(1, 13):
        total_mes = 0
        if ingresos_fijos:
            total_mes += float(ingresos_fijos.get_mensual(i))
        if ingresos_overtime:
            total_mes += float(ingresos_overtime.get_mensual(i))
        if ingresos_bonos:
            total_mes += float(ingresos_bonos.get_mensual(i))
        if ingresos_otros:
            total_mes += float(ingresos_otros.get_mensual(i))
        totales_mensuales.append(total_mes)
    
    total_anual = sum(totales_mensuales)
    
    # Datos para la tabla
    datos_fijos = []
    datos_overtime = []
    datos_bonos = []
    datos_otros = []
    
    for i in range(1, 13):
        datos_fijos.append(ingresos_fijos.get_mensual(i) if ingresos_fijos else 0)
        datos_overtime.append(ingresos_overtime.get_mensual(i) if ingresos_overtime else 0)
        datos_bonos.append(ingresos_bonos.get_mensual(i) if ingresos_bonos else 0)
        datos_otros.append(ingresos_otros.get_mensual(i) if ingresos_otros else 0)
    
    context = {
        'anio': anio,
        'anos': anos,
        'meses': meses,
        'ingresos_fijos': ingresos_fijos,
        'ingresos_overtime': ingresos_overtime,
        'ingresos_bonos': ingresos_bonos,
        'ingresos_otros': ingresos_otros,
        'datos_fijos': datos_fijos,
        'datos_overtime': datos_overtime,
        'datos_bonos': datos_bonos,
        'datos_otros': datos_otros,
        'totales_mensuales': totales_mensuales,
        'total_anual': total_anual,
    }
    return render(request, 'configuracion/ingresos.html', context)


@login_required
def ingreso_guardar(request):
    """Guardar ingresos para un año específico"""
    if request.method == 'POST':
        anio = request.POST.get('anio')
        tipo = request.POST.get('tipo')
        
        if not anio or not tipo:
            messages.error(request, 'Año y tipo son obligatorios')
            return redirect('configuracion:ingresos')
        
        try:
            ingreso, created = Ingreso.objects.get_or_create(
                usuario=request.user,
                tipo=tipo,
                anio=anio
            )
            
            # Guardar valores mensuales
            meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 
                     'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
            
            for mes in meses:
                valor = request.POST.get(mes, '0')
                if valor == '' or valor is None:
                    valor = '0'
                try:
                    valor_decimal = Decimal(str(valor))
                except:
                    valor_decimal = Decimal('0')
                setattr(ingreso, mes, valor_decimal)
            
            ingreso.save()
            
            if tipo == 'FIJO':
                messages.success(request, f'✅ Ingreso fijo guardado correctamente para {anio}')
            elif tipo == 'OVERTIME':
                messages.success(request, f'✅ Overtime guardado correctamente para {anio}')
            elif tipo == 'BONO':
                messages.success(request, f'✅ Bonos guardados correctamente para {anio}')
            else:
                messages.success(request, f'✅ Otros ingresos guardados correctamente para {anio}')
            
        except Exception as e:
            messages.error(request, f'❌ Error al guardar: {str(e)}')
        
        return redirect(f'/configuracion/ingresos/?anio={anio}')
    
    return redirect('configuracion:ingresos')


@login_required
def ingreso_eliminar(request, id):
    """Eliminar un ingreso"""
    ingreso = get_object_or_404(Ingreso, id=id, usuario=request.user)
    anio = ingreso.anio
    tipo = ingreso.get_tipo_display()
    ingreso.delete()
    messages.success(request, f'✅ {tipo} eliminado correctamente')
    return redirect(f'/configuracion/ingresos/?anio={anio}')


@login_required
def index(request):
    """Panel principal de configuración"""
    tipos = TipoMeta.objects.all().order_by('orden')
    
    context = {
        'tipos': tipos,
        'total_tipos': tipos.count(),
        'activos': tipos.filter(activo=True).count(),
    }
    return render(request, 'configuracion/index.html', context)


@login_required
def tipo_meta_list(request):
    """Lista de tipos de meta"""
    tipos = TipoMeta.objects.all().order_by('orden')
    return render(request, 'configuracion/tipo_meta_list.html', {'tipos': tipos})


@login_required
def tipo_meta_create(request):
    """Crear un nuevo tipo de meta"""
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion')
        icono = request.POST.get('icono')
        color = request.POST.get('color')
        orden = request.POST.get('orden', 0)
        
        tipo = TipoMeta.objects.create(
            nombre=nombre,
            descripcion=descripcion,
            icono=icono,
            color=color,
            orden=orden,
            activo=True
        )
        messages.success(request, f'Tipo "{tipo.nombre}" creado exitosamente')
        return redirect('configuracion:tipo_meta_list')
    
    return render(request, 'configuracion/tipo_meta_form.html')


@login_required
def tipo_meta_edit(request, id):
    """Editar un tipo de meta"""
    tipo = get_object_or_404(TipoMeta, id=id)
    
    if request.method == 'POST':
        tipo.nombre = request.POST.get('nombre')
        tipo.descripcion = request.POST.get('descripcion')
        tipo.icono = request.POST.get('icono')
        tipo.color = request.POST.get('color')
        tipo.orden = request.POST.get('orden', 0)
        tipo.activo = request.POST.get('activo') == 'on'
        tipo.save()
        
        messages.success(request, f'Tipo "{tipo.nombre}" actualizado')
        return redirect('configuracion:tipo_meta_list')
    
    return render(request, 'configuracion/tipo_meta_form.html', {'tipo': tipo})


@login_required
def tipo_meta_delete(request, id):
    """Eliminar un tipo de meta"""
    tipo = get_object_or_404(TipoMeta, id=id)
    
    if request.method == 'POST':
        nombre = tipo.nombre
        tipo.delete()
        messages.success(request, f'Tipo "{nombre}" eliminado')
        return redirect('configuracion:tipo_meta_list')
    
    return render(request, 'configuracion/tipo_meta_confirm_delete.html', {'tipo': tipo})


@login_required
def tipo_meta_toggle(request, id):
    """Activar/desactivar un tipo de meta"""
    tipo = get_object_or_404(TipoMeta, id=id)
    tipo.activo = not tipo.activo
    tipo.save()
    
    estado = "activado" if tipo.activo else "desactivado"
    messages.success(request, f'Tipo "{tipo.nombre}" {estado}')
    return redirect('configuracion:tipo_meta_list')

# apps/configuracion/views.py (agregar)

from .models import ConfiguracionAlertas, LogAlerta

@login_required
def alertas_configuracion(request):
    """Configuración de alertas del usuario"""
    from .models import ConfiguracionAlertas, LogAlerta
    
    configuraciones = ConfiguracionAlertas.objects.filter(usuario=request.user)
    
    # Crear configuraciones por defecto si no existen
    tipos_default = ['presupuesto', 'gasto', 'meta', 'deuda', 'tarea', 'tarjeta', 'paylater']
    for tipo in tipos_default:
        ConfiguracionAlertas.objects.get_or_create(
            usuario=request.user,
            tipo_alerta=tipo,
            defaults={
                'activa': True,
                'canal': 'email',
                'dias_anticipacion': 3,
                'umbral_porcentaje': 80,
                'email_notificacion': request.user.email,
                'telefono_notificacion': ''
            }
        )
    
    configuraciones = ConfiguracionAlertas.objects.filter(usuario=request.user)
    
    if request.method == 'POST':
        # Obtener email y teléfono del formulario
        email_notificacion = request.POST.get('email_notificacion', request.user.email)
        telefono_notificacion = request.POST.get('telefono_notificacion', '')
        
        for config in configuraciones:
            # Activa
            activa = request.POST.get(f'activa_{config.id}') == 'on'
            
            # Canal
            canal = request.POST.get(f'canal_{config.id}', 'email')
            
            # Días de anticipación (con validación)
            dias_str = request.POST.get(f'dias_{config.id}', '3')
            try:
                dias = int(dias_str) if dias_str else 3
            except ValueError:
                dias = 3
            
            # Umbral porcentaje (con validación)
            umbral_str = request.POST.get(f'umbral_{config.id}', '80')
            try:
                umbral = float(umbral_str) if umbral_str else 80.0
            except ValueError:
                umbral = 80.0
            
            # Actualizar configuración
            config.activa = activa
            config.canal = canal
            config.dias_anticipacion = dias
            config.umbral_porcentaje = umbral
            config.email_notificacion = email_notificacion
            config.telefono_notificacion = telefono_notificacion
            config.save()
        
        messages.success(request, 'Configuración de alertas guardada correctamente')
        return redirect('configuracion:alertas_configuracion')
    
    # Obtener logs recientes
    logs = LogAlerta.objects.filter(usuario=request.user)[:20]
    
    # Obtener teléfono guardado (si existe)
    primera_config = configuraciones.first()
    telefono_guardado = primera_config.telefono_notificacion if primera_config else ''
    
    context = {
        'configuraciones': configuraciones,
        'logs': logs,
        'email_usuario': request.user.email,
        'telefono_usuario': telefono_guardado,
    }
    return render(request, 'configuracion/alertas_configuracion.html', context)