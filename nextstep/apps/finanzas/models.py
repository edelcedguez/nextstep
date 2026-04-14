from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal

# ==================== TIPOS DE GASTO ====================

class TipoGasto(models.Model):
    """Categoría principal de gastos"""
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='tipos_gasto')
    nombre = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=200, blank=True)
    icono = models.CharField(max_length=50, blank=True, default='📌')
    activo = models.BooleanField(default=True)
    orden = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['orden', 'nombre']
        unique_together = ['usuario', 'nombre']
    
    def __str__(self):
        return f"{self.icono} {self.nombre}"


# ==================== ITEMS DE GASTO ====================

class ItemGasto(models.Model):
    """Item específico dentro de un tipo"""
    tipo = models.ForeignKey(TipoGasto, on_delete=models.CASCADE, related_name='items')
    nombre = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=200, blank=True)
    activo = models.BooleanField(default=True)
    orden = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['tipo__orden', 'orden', 'nombre']
        unique_together = ['tipo', 'nombre']
    
    def __str__(self):
        return f"{self.tipo.icono} {self.nombre}"


# ==================== MÉTODOS DE PAGO ====================

class MetodoPago(models.Model):
    """Método de pago"""
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='metodos_pago')
    nombre = models.CharField(max_length=50)
    descripcion = models.CharField(max_length=200, blank=True)
    icono = models.CharField(max_length=50, blank=True, default='💳')
    activo = models.BooleanField(default=True)
    orden = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['orden', 'nombre']
        unique_together = ['usuario', 'nombre']
    
    def __str__(self):
        return f"{self.icono} {self.nombre}"


# ==================== PRESUPUESTOS ====================

class Presupuesto(models.Model):
    """Presupuesto mensual"""
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    tipo = models.ForeignKey(TipoGasto, on_delete=models.CASCADE)
    item = models.ForeignKey(ItemGasto, on_delete=models.CASCADE)
    metodo_pago = models.ForeignKey(MetodoPago, on_delete=models.SET_NULL, null=True, blank=True)
    anio = models.IntegerField()
    descripcion = models.CharField(max_length=200, blank=True)
    
    # Valores mensuales
    enero = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    febrero = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    marzo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    abril = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    mayo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    junio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    julio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    agosto = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    septiembre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    octubre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    noviembre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    diciembre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    class Meta:
        unique_together = ['usuario', 'tipo', 'item', 'anio']
        ordering = ['tipo__orden', 'item__orden']
    
    def __str__(self):
        return f"{self.tipo.nombre} - {self.item.nombre} ({self.anio})"
    
    def total_anual(self):
        """Total anual del presupuesto"""
        return (self.enero + self.febrero + self.marzo + self.abril + 
                self.mayo + self.junio + self.julio + self.agosto + 
                self.septiembre + self.octubre + self.noviembre + self.diciembre)
    
    def get_mensual(self, mes):
        """Obtener valor de un mes específico"""
        meses = {
            1: self.enero, 2: self.febrero, 3: self.marzo, 4: self.abril,
            5: self.mayo, 6: self.junio, 7: self.julio, 8: self.agosto,
            9: self.septiembre, 10: self.octubre, 11: self.noviembre, 12: self.diciembre
        }
        return meses.get(mes, 0)


# ==================== GASTOS ====================

class Gasto(models.Model):
    """Gastos reales mensuales"""
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    tipo = models.ForeignKey(TipoGasto, on_delete=models.CASCADE)
    item = models.ForeignKey(ItemGasto, on_delete=models.CASCADE)
    metodo_pago = models.ForeignKey(MetodoPago, on_delete=models.SET_NULL, null=True, blank=True)
    anio = models.IntegerField()
    descripcion = models.CharField(max_length=200, blank=True)
    
    # Valores mensuales
    enero = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    febrero = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    marzo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    abril = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    mayo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    junio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    julio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    agosto = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    septiembre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    octubre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    noviembre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    diciembre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    class Meta:
        unique_together = ['usuario', 'tipo', 'item', 'anio']
        ordering = ['tipo__orden', 'item__orden']
    
    def __str__(self):
        return f"{self.tipo.nombre} - {self.item.nombre} ({self.anio})"
    
    def total_anual(self):
        """Total anual de gastos"""
        return (self.enero + self.febrero + self.marzo + self.abril + 
                self.mayo + self.junio + self.julio + self.agosto + 
                self.septiembre + self.octubre + self.noviembre + self.diciembre)
    
    def get_mensual(self, mes):
        """Obtener valor de un mes específico"""
        meses = {
            1: self.enero, 2: self.febrero, 3: self.marzo, 4: self.abril,
            5: self.mayo, 6: self.junio, 7: self.julio, 8: self.agosto,
            9: self.septiembre, 10: self.octubre, 11: self.noviembre, 12: self.diciembre
        }
        return meses.get(mes, 0)


# ==================== ALERTAS ====================

class AlertaPresupuesto(models.Model):
    """Alertas de presupuestos excedidos"""
    TIPO_CHOICES = [
        ('MENSUAL', 'Excedido Mensual'),
        ('ANUAL', 'Excedido Anual'),
        ('CATEGORIA', 'Categoría Excedida'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    mensaje = models.TextField()
    monto_excedido = models.DecimalField(max_digits=12, decimal_places=2)
    porcentaje_exceso = models.DecimalField(max_digits=5, decimal_places=2)
    leida = models.BooleanField(default=False)
    creada_en = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-creada_en']
    
    def __str__(self):
        return f"{self.tipo} - ${self.monto_excedido}"


# ==================== HISTORIAL ====================

class HistorialCambio(models.Model):
    """Historial de cambios en presupuestos y gastos"""
    ACCION_CHOICES = [
        ('CREAR', 'Creación'),
        ('EDITAR', 'Edición'),
        ('ELIMINAR', 'Eliminación'),
        ('COPIAR', 'Copia'),
    ]
    
    TIPO_CHOICES = [
        ('PRESUPUESTO', 'Presupuesto'),
        ('GASTO', 'Gasto'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    accion = models.CharField(max_length=20, choices=ACCION_CHOICES)
    registro_id = models.IntegerField()
    datos_anteriores = models.JSONField(null=True, blank=True)
    datos_nuevos = models.JSONField(null=True, blank=True)
    descripcion = models.CharField(max_length=500)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-fecha']
    
    def __str__(self):
        return f"{self.get_accion_display()} - {self.get_tipo_display()} - {self.fecha}"
    
class AlertaPresupuesto(models.Model):
    """Alertas de presupuestos excedidos"""
    TIPO_CHOICES = [
        ('MENSUAL', 'Excedido Mensual'),
        ('ITEM', 'Excedido por Item'),
        ('CATEGORIA', 'Excedido por Categoría'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    mensaje = models.TextField()
    monto_excedido = models.DecimalField(max_digits=12, decimal_places=2)
    porcentaje_exceso = models.DecimalField(max_digits=5, decimal_places=2)
    tipo_gasto = models.CharField(max_length=100, null=True, blank=True)
    item_gasto = models.CharField(max_length=100, null=True, blank=True)
    mes = models.IntegerField(null=True, blank=True)
    anio = models.IntegerField(null=True, blank=True)
    leida = models.BooleanField(default=False)
    creada_en = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-creada_en']
    
    def __str__(self):
        return f"{self.tipo} - ${self.monto_excedido}"

class Ingreso(models.Model):
    """Ingresos mensuales del usuario"""
    TIPO_CHOICES = [
        ('FIJO', 'Ingreso Fijo'),
        ('OVERTIME', 'Overtime / Extra'),
        ('BONO', 'Bono'),
        ('OTROS', 'Otros Ingresos'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ingresos')
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='FIJO')
    descripcion = models.CharField(max_length=200, blank=True, verbose_name='Descripción')
    anio = models.IntegerField(default=2025, verbose_name='Año')
    
    # Valores mensuales
    enero = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    febrero = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    marzo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    abril = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    mayo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    junio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    julio = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    agosto = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    septiembre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    octubre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    noviembre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    diciembre = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    class Meta:
        verbose_name = 'Ingreso'
        verbose_name_plural = 'Ingresos'
        ordering = ['-anio', 'tipo']
        unique_together = ['usuario', 'tipo', 'anio']
    
    def __str__(self):
        return f"{self.get_tipo_display()} - {self.anio}"
    
    def total_anual(self):
        """Total anual del ingreso"""
        return (self.enero + self.febrero + self.marzo + self.abril + 
                self.mayo + self.junio + self.julio + self.agosto + 
                self.septiembre + self.octubre + self.noviembre + self.diciembre)
    
    def get_mensual(self, mes):
        """Obtener valor de un mes específico"""
        meses = {
            1: self.enero, 2: self.febrero, 3: self.marzo, 4: self.abril,
            5: self.mayo, 6: self.junio, 7: self.julio, 8: self.agosto,
            9: self.septiembre, 10: self.octubre, 11: self.noviembre, 12: self.diciembre
        }
        return meses.get(mes, 0)
    
 # apps/finanzas/models.py (agregar al final)

class TarjetaCredito(models.Model):
    """Modelo para tarjetas de crédito"""
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tarjetas_credito')
    nombre = models.CharField('Nombre de la tarjeta', max_length=100)
    banco = models.CharField('Banco/Emisor', max_length=100, blank=True)
    numero_tarjeta = models.CharField('Número (últimos 4 dígitos)', max_length=4, blank=True)
    fecha_corte = models.IntegerField('Día de corte')
    fecha_pago = models.IntegerField('Día de pago')
    limite_credito = models.DecimalField('Límite de crédito', max_digits=12, decimal_places=2)
    balance_actual = models.DecimalField('Balance actual', max_digits=12, decimal_places=2, default=0)
    tasa_interes = models.DecimalField('Tasa de interés (%)', max_digits=5, decimal_places=2, default=0)
    color = models.CharField('Color', max_length=20, default='#3498db')
    activa = models.BooleanField('Activa', default=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado el', auto_now=True)
    
    class Meta:
        verbose_name = 'Tarjeta de Crédito'
        verbose_name_plural = 'Tarjetas de Crédito'
    
    def __str__(self):
        return f"{self.nombre} - ${self.balance_actual:,.2f}"
    
    @property
    def disponible(self):
        return self.limite_credito - self.balance_actual


class DeudaPersonal(models.Model):
    """Modelo para deudas personales"""
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('en_progreso', 'En progreso'),
        ('pagada', 'Pagada'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='deudas_personales')
    nombre = models.CharField('Nombre de la deuda', max_length=200)
    acreedor = models.CharField('Acreedor', max_length=200)
    monto_total = models.DecimalField('Monto total', max_digits=12, decimal_places=2)
    balance_restante = models.DecimalField('Balance restante', max_digits=12, decimal_places=2)
    tasa_interes = models.DecimalField('Tasa de interés (%)', max_digits=5, decimal_places=2, default=0)
    fecha_inicio = models.DateField('Fecha de inicio')
    fecha_estimada_pago = models.DateField('Fecha estimada de pago', null=True, blank=True)
    estado = models.CharField('Estado', max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    notas = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado el', auto_now=True)
    
    class Meta:
        verbose_name = 'Deuda Personal'
        verbose_name_plural = 'Deudas Personales'
    
    def __str__(self):
        return f"{self.nombre} - ${self.balance_restante:,.2f}"
    
    @property
    def pagado(self):
        return self.monto_total - self.balance_restante
    
    @property
    def porcentaje_pagado(self):
        if self.monto_total > 0:
            return round((self.pagado / self.monto_total) * 100, 1)
        return 0


class PagoDeuda(models.Model):
    """Registro de pagos realizados a deudas personales"""
    deuda = models.ForeignKey(DeudaPersonal, on_delete=models.CASCADE, related_name='pagos')
    fecha = models.DateField('Fecha de pago')
    monto = models.DecimalField('Monto pagado', max_digits=12, decimal_places=2)
    metodo = models.CharField('Método de pago', max_length=100, blank=True)
    referencia = models.CharField('Referencia', max_length=100, blank=True)
    notas = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    
    class Meta:
        verbose_name = 'Pago'
        verbose_name_plural = 'Pagos'
        ordering = ['-fecha']
    
    def __str__(self):
        return f"{self.deuda.nombre} - ${self.monto:,.2f}"


class PayLater(models.Model):
    """Modelo para deudas en aplicaciones Pay Later"""
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('en_progreso', 'En progreso'),
        ('pagada', 'Pagada'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='paylater')
    financiador = models.CharField('Financiador', max_length=100)
    nombre_compra = models.CharField('Nombre de la compra', max_length=200)
    monto_total = models.DecimalField('Monto total', max_digits=12, decimal_places=2)
    balance_adeudado = models.DecimalField('Balance adeudado', max_digits=12, decimal_places=2)
    cuotas = models.IntegerField('Número de cuotas', default=1)
    cuotas_pagadas = models.IntegerField('Cuotas pagadas', default=0)
    fecha_compra = models.DateField('Fecha de compra')
    fecha_proximo_pago = models.DateField('Fecha próximo pago', null=True, blank=True)
    estado = models.CharField('Estado', max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    notas = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado el', auto_now=True)
    
    class Meta:
        verbose_name = 'Pay Later'
        verbose_name_plural = 'Pay Later'
    
    def __str__(self):
        return f"{self.financiador} - {self.nombre_compra} - ${self.balance_adeudado:,.2f}"
    
    @property
    def monto_pagado(self):
        if self.cuotas > 0:
            return (self.monto_total / self.cuotas) * self.cuotas_pagadas
        return 0
    
    @property
    def porcentaje_pagado(self):
        if self.monto_total > 0:
            return round((self.monto_pagado / self.monto_total) * 100, 1)
        return 0


class PagoPayLater(models.Model):
    """Registro de pagos realizados a deudas Pay Later"""
    paylater = models.ForeignKey(PayLater, on_delete=models.CASCADE, related_name='pagos')
    fecha = models.DateField('Fecha de pago')
    monto = models.DecimalField('Monto pagado', max_digits=12, decimal_places=2)
    cuota_numero = models.IntegerField('Número de cuota', null=True, blank=True)
    referencia = models.CharField('Referencia', max_length=100, blank=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    
    class Meta:
        verbose_name = 'Pago Pay Later'
        verbose_name_plural = 'Pagos Pay Later'
        ordering = ['-fecha']
    
    def __str__(self):
        return f"{self.paylater.nombre_compra} - ${self.monto:,.2f}"   