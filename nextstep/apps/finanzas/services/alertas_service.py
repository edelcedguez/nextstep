from decimal import Decimal
from datetime import datetime
from apps.finanzas.models import Presupuesto, Gasto, AlertaPresupuesto

class AlertasService:
    
    @staticmethod
    def verificar_alertas(usuario, anio=None, mes=None):
        """Verificar todas las alertas para un usuario"""
        if anio is None:
            anio = datetime.now().year
        if mes is None:
            mes = datetime.now().month
        
        alertas_creadas = []
        
        # 1. Verificar alertas por MES e ITEM
        alertas_creadas.extend(AlertasService.verificar_alertas_mensuales(usuario, anio, mes))
        
        # 2. Verificar alertas por ITEM (acumulado anual)
        alertas_creadas.extend(AlertasService.verificar_alertas_por_item(usuario, anio))
        
        # 3. Verificar alertas por TIPO/CATEGORÍA (acumulado anual)
        alertas_creadas.extend(AlertasService.verificar_alertas_por_tipo(usuario, anio))
        
        return alertas_creadas
    
    @staticmethod
    def verificar_alertas_mensuales(usuario, anio, mes):
        """Verificar alertas mensuales por item"""
        alertas = []
        
        # Obtener todos los presupuestos y gastos del mes
        presupuestos = Presupuesto.objects.filter(usuario=usuario, anio=anio)
        
        for presupuesto in presupuestos:
            # Buscar gasto correspondiente
            gasto = Gasto.objects.filter(
                usuario=usuario,
                tipo=presupuesto.tipo,
                item=presupuesto.item,
                anio=anio
            ).first()
            
            if gasto:
                valor_presupuesto = presupuesto.get_mensual(mes)
                valor_gasto = gasto.get_mensual(mes)
                
                if valor_gasto > valor_presupuesto and valor_presupuesto > 0:
                    excedido = valor_gasto - valor_presupuesto
                    porcentaje = (excedido / valor_presupuesto) * 100
                    
                    # Verificar si ya existe alerta para este mes/item
                    existe = AlertaPresupuesto.objects.filter(
                        usuario=usuario,
                        tipo='MENSUAL',
                        tipo_gasto=presupuesto.tipo.nombre,
                        item_gasto=presupuesto.item.nombre,
                        mes=mes,
                        anio=anio
                    ).exists()
                    
                    if not existe:
                        alerta = AlertaPresupuesto.objects.create(
                            usuario=usuario,
                            tipo='MENSUAL',
                            mensaje=f"⚠️ En {meses[mes-1]} {anio}: Gasto excedido en {presupuesto.tipo.nombre} - {presupuesto.item.nombre}",
                            monto_excedido=excedido,
                            porcentaje_exceso=porcentaje,
                            tipo_gasto=presupuesto.tipo.nombre,
                            item_gasto=presupuesto.item.nombre,
                            mes=mes,
                            anio=anio
                        )
                        alertas.append(alerta)
        
        return alertas
    
    @staticmethod
    def verificar_alertas_por_item(usuario, anio):
        """Verificar alertas acumuladas anuales por item"""
        alertas = []
        
        # Obtener todos los items únicos
        presupuestos = Presupuesto.objects.filter(usuario=usuario, anio=anio).select_related('tipo', 'item')
        
        items_procesados = set()
        
        for presupuesto in presupuestos:
            item_key = f"{presupuesto.tipo.id}_{presupuesto.item.id}"
            if item_key in items_procesados:
                continue
            items_procesados.add(item_key)
            
            # Total presupuestado para este item
            gasto = Gasto.objects.filter(
                usuario=usuario,
                tipo=presupuesto.tipo,
                item=presupuesto.item,
                anio=anio
            ).first()
            
            if gasto:
                total_presupuesto = presupuesto.total_anual()
                total_gasto = gasto.total_anual()
                
                if total_gasto > total_presupuesto and total_presupuesto > 0:
                    excedido = total_gasto - total_presupuesto
                    porcentaje = (excedido / total_presupuesto) * 100
                    
                    existe = AlertaPresupuesto.objects.filter(
                        usuario=usuario,
                        tipo='ITEM',
                        tipo_gasto=presupuesto.tipo.nombre,
                        item_gasto=presupuesto.item.nombre,
                        anio=anio
                    ).exists()
                    
                    if not existe:
                        alerta = AlertaPresupuesto.objects.create(
                            usuario=usuario,
                            tipo='ITEM',
                            mensaje=f"⚠️ En {anio}: Gasto anual excedido en {presupuesto.tipo.nombre} - {presupuesto.item.nombre}",
                            monto_excedido=excedido,
                            porcentaje_exceso=porcentaje,
                            tipo_gasto=presupuesto.tipo.nombre,
                            item_gasto=presupuesto.item.nombre,
                            anio=anio
                        )
                        alertas.append(alerta)
        
        return alertas
    
    @staticmethod
    def verificar_alertas_por_tipo(usuario, anio):
        """Verificar alertas acumuladas anuales por tipo/categoría"""
        alertas = []
        
        # Obtener todos los tipos
        presupuestos = Presupuesto.objects.filter(usuario=usuario, anio=anio).select_related('tipo')
        
        tipos_procesados = set()
        
        for presupuesto in presupuestos:
            tipo_key = presupuesto.tipo.id
            if tipo_key in tipos_procesados:
                continue
            tipos_procesados.add(tipo_key)
            
            # Total presupuestado para este tipo
            total_presupuesto_tipo = sum(
                p.total_anual() for p in Presupuesto.objects.filter(usuario=usuario, anio=anio, tipo=presupuesto.tipo)
            )
            
            total_gasto_tipo = sum(
                g.total_anual() for g in Gasto.objects.filter(usuario=usuario, anio=anio, tipo=presupuesto.tipo)
            )
            
            if total_gasto_tipo > total_presupuesto_tipo and total_presupuesto_tipo > 0:
                excedido = total_gasto_tipo - total_presupuesto_tipo
                porcentaje = (excedido / total_presupuesto_tipo) * 100
                
                existe = AlertaPresupuesto.objects.filter(
                    usuario=usuario,
                    tipo='CATEGORIA',
                    tipo_gasto=presupuesto.tipo.nombre,
                    anio=anio
                ).exists()
                
                if not existe:
                    alerta = AlertaPresupuesto.objects.create(
                        usuario=usuario,
                        tipo='CATEGORIA',
                        mensaje=f"⚠️ En {anio}: Categoría {presupuesto.tipo.nombre} excedió el presupuesto anual",
                        monto_excedido=excedido,
                        porcentaje_exceso=porcentaje,
                        tipo_gasto=presupuesto.tipo.nombre,
                        anio=anio
                    )
                    alertas.append(alerta)
        
        return alertas


meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 
         'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']