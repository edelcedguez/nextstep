from django.db import models
from django.contrib.auth.models import User
from datetime import date
from django.utils import timezone
from django.urls import reverse


class TipoMeta(models.Model):
    """
    Nomenclador de Tipos de Metas
    Permite clasificar las metas por categorías predefinidas
    """
    ICONOS_CHOICES = [
        ('🎯', '🎯 Objetivo'),
        ('📈', '📈 Financiero'),
        ('💼', '💼 Profesional'),
        ('📚', '📚 Educativo'),
        ('💪', '💪 Salud'),
        ('🏠', '🏠 Personal'),
        ('🚀', '🚀 Proyecto'),
        ('🎨', '🎨 Creativo'),
        ('🤝', '🤝 Social'),
        ('🌱', '🌱 Desarrollo'),
        ('⭐', '⭐ Especial'),
    ]
    
    nombre = models.CharField('Nombre del tipo', max_length=100, unique=True)
    descripcion = models.TextField('Descripción', blank=True)
    icono = models.CharField('Icono', max_length=10, choices=ICONOS_CHOICES, default='🎯')
    color = models.CharField('Color', max_length=20, default='#3498db', 
    help_text='Color hexadecimal (ej: #3498db)')
    orden = models.IntegerField('Orden', default=0)
    activo = models.BooleanField('Activo', default=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado el', auto_now=True)
    
    class Meta:
        verbose_name = 'Tipo de Meta'
        verbose_name_plural = 'Tipos de Metas'
        ordering = ['orden', 'nombre']
    
    def __str__(self):
        return f"{self.icono} {self.nombre}"
    
    def get_absolute_url(self):
        return reverse('configuracion:tipo_meta_detail', args=[str(self.id)])


class Meta(models.Model):
    """Modelo para las metas principales"""
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('en_progreso', 'En Progreso'),
        ('completada', 'Completada'),
        ('cancelada', 'Cancelada'),
    ]
    
    PRIORIDAD_CHOICES = [
        (1, 'Alta'),
        (2, 'Media'),
        (3, 'Baja'),
    ]
    
    nombre = models.CharField('Nombre', max_length=200)
    descripcion = models.TextField('Descripción', blank=True)
    fecha_inicio = models.DateField('Fecha de inicio', null=True, blank=True)
    fecha_fin = models.DateField('Fecha de fin', null=True, blank=True)
    estado = models.CharField('Estado', max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    prioridad = models.IntegerField('Prioridad', choices=PRIORIDAD_CHOICES, default=2)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado el', auto_now=True)
    orden = models.IntegerField('Orden', default=0)

    tipo = models.ForeignKey(
        'TipoMeta',  # o TipoMeta si está definido en el mismo archivo
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='metas',
        verbose_name='Tipo de Meta'
    )
    
    class Meta:
        verbose_name = 'Meta'
        verbose_name_plural = 'Metas'
        ordering = ['orden', '-created_at']  # Ordenar por 'orden' primero
    
    def __str__(self):
        return self.nombre
    
    def get_absolute_url(self):
        return reverse('metas:detalle', args=[str(self.id)])
    
    @property
    def progreso(self):
        """Calcula el progreso de la meta basado en objetivos completados"""
        total_objetivos = self.objetivos.count()
        if total_objetivos == 0:
            return 0
        
        objetivos_completados = 0
        for objetivo in self.objetivos.all():
            if objetivo.progreso >= 100:
                objetivos_completados += 1
        
        return round((objetivos_completados / total_objetivos) * 100, 1)
    
    @property
    def objetivos_completados_count(self):
        return sum(1 for o in self.objetivos.all() if o.progreso >= 100)
    
    @property
    def total_objetivos_count(self):
        return self.objetivos.count()
    


class Objetivo(models.Model):
    """Modelo para los objetivos asociados a una meta"""
    
    # Tipos de objetivo
    TIPO_CHOICES = [
        ('financiero', '💰 Financiero'),
        ('personal', '👤 Personal'),
        ('profesional', '💼 Profesional'),
        ('educativo', '📚 Educativo'),
        ('salud', '💪 Salud'),
        ('familiar', '👨‍👩‍👧 Familiar'),
        ('social', '🤝 Social'),
        ('espiritual', '🕊️ Espiritual'),
        ('creativo', '🎨 Creativo'),
        ('otros', '⭐ Otros'),
    ]
    
    # Prioridades
    PRIORIDAD_CHOICES = [
        (1, '🔴 Alta'),
        (2, '🟡 Media'),
        (3, '🟢 Baja'),
    ]
    
    meta = models.ForeignKey(
        Meta,
        on_delete=models.CASCADE,
        related_name='objetivos',
        verbose_name='Meta'
    )
    nombre = models.CharField('Nombre', max_length=200)
    descripcion = models.TextField('Descripción', blank=True)
    orden = models.IntegerField('Orden', default=0)
    
    # Nuevos campos
    tipo = models.CharField('Tipo de Objetivo', max_length=20, choices=TIPO_CHOICES, default='personal')
    prioridad = models.IntegerField('Prioridad', choices=PRIORIDAD_CHOICES, default=2)
    fecha_inicio = models.DateField('Fecha de inicio', null=True, blank=True)
    fecha_fin = models.DateField('Fecha de fin', null=True, blank=True)
    
    orden = models.IntegerField('Orden', default=0)
    completado = models.BooleanField('Completado', default=False)
    fecha_completado = models.DateField('Fecha de completado', null=True, blank=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado el', auto_now=True)

    @property
    def progreso(self):
        """Calcula el progreso del objetivo basado en tareas completadas"""
        total_tareas = self.tareas.count()
        if total_tareas == 0:
                return 0
    
        tareas_completadas = 0
        for tarea in self.tareas.all():
            if tarea.progreso >= 100:
                tareas_completadas += 1
    
        return round((tareas_completadas / total_tareas) * 100, 1)
    
    @property
    def tareas_completadas_count(self):
        return sum(1 for t in self.tareas.all() if t.progreso >= 100)
    
    @property
    def total_tareas_count(self):
        return self.tareas.count()
    

    
class Tarea(models.Model):
    """Modelo para las tareas asociadas a un objetivo"""
    
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('en_progreso', 'En Progreso'),
        ('completada', 'Completada'),
        ('bloqueada', 'Bloqueada'),
    ]
    
    # Tipos de recurrencia
    RECURRENCIA_CHOICES = [
        ('ninguna', 'Sin recurrencia'),
        ('diario', 'Todos los días'),
        ('semanal', 'Semanal'),
        ('mensual', 'Mensual'),
        ('personalizado', 'Días específicos'),
    ]
    
    # Días de la semana
    DIAS_SEMANA_CHOICES = [
        ('lunes', 'Lunes'),
        ('martes', 'Martes'),
        ('miercoles', 'Miércoles'),
        ('jueves', 'Jueves'),
        ('viernes', 'Viernes'),
        ('sabado', 'Sábado'),
        ('domingo', 'Domingo'),
    ]
    
    objetivo = models.ForeignKey(
        Objetivo,
        on_delete=models.CASCADE,
        related_name='tareas',
        verbose_name='Objetivo'
    )
    nombre = models.CharField('Nombre', max_length=200)
    descripcion = models.TextField('Descripción', blank=True)
    completada_directa = models.BooleanField('Completada', default=False)
    fecha_completada_directa = models.DateField('Fecha completada', null=True, blank=True)
    orden = models.IntegerField('Orden', default=0)
    
    PRIORIDAD_CHOICES = [
        (1, '🔴 Alta'),
        (2, '🟡 Media'),
        (3, '🟢 Baja'),
    ]

    # Fechas
    fecha_inicio = models.DateField('Fecha de inicio', null=True, blank=True)
    fecha_fin = models.DateField('Fecha de fin', null=True, blank=True)
    prioridad = models.IntegerField('Prioridad', choices=PRIORIDAD_CHOICES, default=2)
    hora_ejecucion = models.TimeField('Hora ejecución', null=True, blank=True)

    
    # Horario
    hora_ejecucion = models.TimeField('Hora de ejecución', null=True, blank=True,
                                      help_text='Hora del día para ejecutar esta tarea')
    
    # Recurrencia
    recurrencia = models.CharField('Recurrencia', max_length=20, choices=RECURRENCIA_CHOICES, default='ninguna')
    dias_semana = models.CharField('Días de la semana', max_length=100, blank=True,
                                   help_text='Para recurrencia personalizada, selecciona los días')
    
    # Recordatorio
    recordatorio_minutos = models.IntegerField('Recordatorio (minutos antes)', default=0,
                                               help_text='Minutos antes para recordar la tarea')
    
    # Estado
    estado = models.CharField('Estado', max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    responsable = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tareas_asignadas',
        verbose_name='Responsable'
    )
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado el', auto_now=True)

    @property
    def subtareas_completadas(self):
        return self.subtareas.filter(completada=True).count()

    @property
    def total_subtareas(self):
        return self.subtareas.count()

    @property
    def progreso_subtareas(self):
        if self.total_subtareas == 0:
         return 0
         return round((self.subtareas_completadas / self.total_subtareas) * 100, 1)
    
    class Meta:
        verbose_name = 'Tarea'
        verbose_name_plural = 'Tareas'
        ordering = ['fecha_inicio', 'hora_ejecucion', 'created_at']
    
    def __str__(self):
        return self.nombre
    
    @property
    def meta(self):
        return self.objetivo.meta
    
    @property
    def tiene_recurrencia(self):
        return self.recurrencia != 'ninguna'
    
    @property
    def esta_completada(self):
        """Verifica si la tarea está completada (por subtareas o directamente)"""
        if self.subtareas.count() > 0:
            return self.subtareas.filter(completada=True).count() == self.subtareas.count()
        return self.completada_directa
    
    @property
    def progreso(self):
        """Calcula el progreso de la tarea"""
        total = self.subtareas.count()
        if total == 0:
        # Si no tiene subtareas, el progreso es 100 si está completada, sino 0
            return 100 if self.estado == 'completada' else 0
        #return 100 if self.completada_directa else 0
        completadas = self.subtareas.filter(completada=True).count()
        return round((completadas / total) * 100, 1)

    @property
    def subtareas_completadas_count(self):
        return self.subtareas.filter(completada=True).count()

    @property
    def total_subtareas_count(self):
        return self.subtareas.count()

    @property
    def proxima_fecha(self):
        """Calcula la próxima fecha de ejecución basada en recurrencia"""
        if not self.fecha_inicio:
            return None
        
        hoy = timezone.now().date()
        
        if self.recurrencia == 'diario':
            # Todos los días
            if hoy >= self.fecha_inicio:
                return hoy
            return self.fecha_inicio
        
        elif self.recurrencia == 'semanal':
            # Semanal (mismo día de la semana que fecha_inicio)
            dias_diferencia = (hoy - self.fecha_inicio).days
            if dias_diferencia >= 0:
                semanas = dias_diferencia // 7
                return self.fecha_inicio + timezone.timedelta(days=semanas * 7)
            return self.fecha_inicio
        
        elif self.recurrencia == 'mensual':
            # Mensual (mismo día del mes)
            if hoy >= self.fecha_inicio:
                meses = (hoy.year - self.fecha_inicio.year) * 12 + (hoy.month - self.fecha_inicio.month)
                try:
                    from dateutil.relativedelta import relativedelta
                    return self.fecha_inicio + relativedelta(months=meses)
                except:
                    return hoy
            return self.fecha_inicio
        
        elif self.recurrencia == 'personalizado':
            # Días específicos de la semana
            if self.dias_semana:
                dias_map = {
                    'lunes': 0, 'martes': 1, 'miercoles': 2,
                    'jueves': 3, 'viernes': 4, 'sabado': 5, 'domingo': 6
                }
                dias_configurados = [dias_map[d.strip()] for d in self.dias_semana.split(',')]
                
                hoy_numero = hoy.weekday()
                # Buscar próximo día configurado
                for i in range(7):
                    dia_proximo = (hoy_numero + i) % 7
                    if dia_proximo in dias_configurados:
                        return hoy + timezone.timedelta(days=i)
            return self.fecha_inicio
        
        return self.fecha_inicio
        

    def debe_ejecutarse_hoy(self):
        """Determina si la tarea debe ejecutarse hoy"""
        if not self.fecha_inicio:
            return False
        
        hoy = timezone.now().date()
        
        # Verificar fecha fin
        if self.fecha_fin and hoy > self.fecha_fin:
            return False
        
        # Verificar fecha inicio
        if hoy < self.fecha_inicio:
            return False
        
        if self.recurrencia == 'ninguna':
            return hoy == self.fecha_inicio
        
        elif self.recurrencia == 'diario':
            return True
        
        elif self.recurrencia == 'semanal':
            # Mismo día de la semana que fecha_inicio
            return hoy.weekday() == self.fecha_inicio.weekday()
        
        elif self.recurrencia == 'personalizado':
            if self.dias_semana:
                dias_map = {
                    'lunes': 0, 'martes': 1, 'miercoles': 2,
                    'jueves': 3, 'viernes': 4, 'sabado': 5, 'domingo': 6
                }
                dias_configurados = [dias_map[d.strip()] for d in self.dias_semana.split(',')]
                return hoy.weekday() in dias_configurados
        
        return False



class Subtarea(models.Model):
    """Modelo para subtareas asociadas a una tarea"""
    tarea = models.ForeignKey(
        Tarea,
        on_delete=models.CASCADE,
        related_name='subtareas',
        verbose_name='Tarea'
    )
    nombre = models.CharField('Nombre', max_length=200)
    descripcion = models.TextField('Descripción', blank=True)
    completada = models.BooleanField('Completada', default=False)
    fecha_completada = models.DateField('Fecha de completada', null=True, blank=True)
    orden = models.IntegerField('Orden', default=0)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    
    PRIORIDAD_CHOICES = [
        (1, '🔴 Alta'),
        (2, '🟡 Media'),
        (3, '🟢 Baja'),
    ]
    
    prioridad = models.IntegerField('Prioridad', choices=PRIORIDAD_CHOICES, default=2)
    fecha_limite = models.DateField('Fecha límite', null=True, blank=True)
    hora_ejecucion = models.TimeField('Hora ejecución', null=True, blank=True)
    
    class Meta:
        verbose_name = 'Subtarea'
        verbose_name_plural = 'Subtareas'
        ordering = ['orden', 'created_at']
    
    def __str__(self):
        estado = "✓" if self.completada else "○"
        return f"{estado} {self.nombre}"
    
    def save(self, *args, **kwargs):
        # Actualizar fecha de completado
        if self.completada and not self.fecha_completada:
            self.fecha_completada = timezone.now().date()
        elif not self.completada:
            self.fecha_completada = None
        super().save(*args, **kwargs)
        
        # Actualizar progreso de la tarea padre
        self.actualizar_progreso_tarea()
    
    def actualizar_progreso_tarea(self):
        """Actualiza el progreso de la tarea basado en subtareas completadas"""
        total = self.tarea.subtareas.count()
        if total > 0:
            completadas = self.tarea.subtareas.filter(completada=True).count()
            # Si todas las subtareas están completadas, marcar tarea como completada
            if completadas == total:
                self.tarea.estado = 'completada'
            elif self.tarea.estado == 'completada':
                self.tarea.estado = 'en_progreso'
            self.tarea.save()


# apps/metas/models.py

class TareaDiaria(models.Model):
    """Registro de tareas completadas en un día específico"""
    tarea = models.ForeignKey(
        Tarea,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='registros_diarios',
        verbose_name='Tarea'
    )
    subtarea = models.ForeignKey(
        Subtarea,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='registros_diarios',
        verbose_name='Subtarea'
    )
    fecha = models.DateField('Fecha', default=timezone.now)
    completada = models.BooleanField('Completada', default=False)
    notas = models.TextField('Notas', blank=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado el', auto_now=True)
    
    class Meta:
        verbose_name = 'Tarea Diaria'
        verbose_name_plural = 'Tareas Diarias'
        ordering = ['-fecha']
    
    def __str__(self):
        estado = "✓" if self.completada else "○"
        if self.tarea:
            return f"{estado} {self.tarea.nombre} - {self.fecha}"
        else:
            return f"{estado} {self.subtarea.nombre} - {self.fecha}"
        

    #class Meta:
     #   verbose_name = 'Tarea Diaria'
      #  verbose_name_plural = 'Tareas Diarias'
       # unique_together = ['tarea', 'subtarea', 'fecha']
      #  ordering = ['-fecha']
    
   # def __str__(self):
    #    estado = "✓" if self.completada else "○"
     #   if self.tarea:
      #      return f"{estado} {self.tarea.nombre} - {self.fecha}"
      #  else:
       #     return f"{estado} {self.subtarea.nombre} - {self.fecha}"

# apps/metas/models.py
# Agrega estos modelos al final del archivo

class MetaFinanciera(models.Model):
    """
    Modelo para metas financieras
    Permite hacer seguimiento de objetivos económicos
    """
    TIPO_CHOICES = [
        ('ahorro', 'Ahorro'),
        ('inversion', 'Inversión'),
        ('gasto', 'Reducción de Gastos'),
        ('ingreso', 'Incremento de Ingresos'),
    ]
    
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('en_progreso', 'En Progreso'),
        ('alcanzada', 'Alcanzada'),
        ('no_alcanzada', 'No Alcanzada'),
    ]
    
    nombre = models.CharField('Nombre', max_length=200)
    descripcion = models.TextField('Descripción', blank=True)
    tipo = models.CharField('Tipo', max_length=20, choices=TIPO_CHOICES, default='ahorro')
    monto_objetivo = models.DecimalField('Monto Objetivo', max_digits=12, decimal_places=2)
    monto_actual = models.DecimalField('Monto Actual', max_digits=12, decimal_places=2, default=0)
    fecha_inicio = models.DateField('Fecha de inicio')
    fecha_fin = models.DateField('Fecha de fin')
    estado = models.CharField('Estado', max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    categoria = models.CharField('Categoría', max_length=100, blank=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado el', auto_now=True)
    
    class Meta:
        verbose_name = 'Meta Financiera'
        verbose_name_plural = 'Metas Financieras'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.nombre} - ${self.monto_objetivo:,.2f}"
    
    @property
    def progreso(self):
        """Calcula el progreso de la meta financiera"""
        if self.monto_objetivo == 0:
            return 0
        return round((self.monto_actual / self.monto_objetivo) * 100, 1)
    
    @property
    def faltante(self):
        """Calcula el monto faltante para alcanzar la meta"""
        return self.monto_objetivo - self.monto_actual


class AporteMeta(models.Model):
    """
    Modelo para registrar aportes o transacciones hacia una meta financiera
    """
    meta_financiera = models.ForeignKey(
        MetaFinanciera,
        on_delete=models.CASCADE,
        related_name='aportes',
        verbose_name='Meta Financiera'
    )
    fecha = models.DateField('Fecha', default=timezone.now)
    monto = models.DecimalField('Monto', max_digits=12, decimal_places=2)
    descripcion = models.TextField('Descripción', blank=True)
    comprobante = models.FileField('Comprobante', upload_to='comprobantes/', blank=True, null=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    
    class Meta:
        verbose_name = 'Aporte'
        verbose_name_plural = 'Aportes'
        ordering = ['-fecha']
    
    def __str__(self):
        return f"{self.meta_financiera.nombre} - ${self.monto:,.2f} ({self.fecha})"
    
    def save(self, *args, **kwargs):
        """Al guardar un aporte, actualiza el monto_actual de la meta"""
        super().save(*args, **kwargs)
        # Actualizar el monto actual de la meta financiera
        total_aportes = self.meta_financiera.aportes.aggregate(
            total=models.Sum('monto')
        )['total'] or 0
        self.meta_financiera.monto_actual = total_aportes
        self.meta_financiera.save()
        
        # Actualizar estado si alcanzó la meta
        if self.meta_financiera.monto_actual >= self.meta_financiera.monto_objetivo:
            self.meta_financiera.estado = 'alcanzada'
            self.meta_financiera.save()


