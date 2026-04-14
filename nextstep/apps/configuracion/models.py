from django.db import models

# Create your models here.
# apps/configuracion/models.py
from django.db import models
from django.contrib.auth.models import User

class ConfiguracionAlertas(models.Model):
    TIPO_ALERTA_CHOICES = [
        ('presupuesto', 'Presupuesto excedido'),
        ('gasto', 'Gasto elevado'),
        ('meta', 'Meta próxima a vencer'),
        ('deuda', 'Deuda pendiente'),
        ('tarea', 'Tarea vencida'),
        ('tarjeta', 'Pago de tarjeta'),
        ('paylater', 'Pago Pay Later'),
    ]
    
    CANAL_CHOICES = [
        ('email', 'Correo electrónico'),
        ('sms', 'Mensaje de texto'),
        ('ambos', 'Ambos'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='configuracion_alertas')
    tipo_alerta = models.CharField('Tipo de alerta', max_length=20, choices=TIPO_ALERTA_CHOICES)
    activa = models.BooleanField('Activa', default=True)
    canal = models.CharField('Canal de envío', max_length=10, choices=CANAL_CHOICES, default='email')
    dias_anticipacion = models.IntegerField('Días de anticipación', default=3)
    umbral_porcentaje = models.DecimalField('Umbral %', max_digits=5, decimal_places=2, default=80.00)
    email_notificacion = models.EmailField('Email para notificaciones', blank=True, null=True)
    telefono_notificacion = models.CharField('Teléfono para SMS', max_length=20, blank=True, null=True)
    created_at = models.DateTimeField('Creado el', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado el', auto_now=True)
    
    class Meta:
        verbose_name = 'Configuración de Alerta'
        verbose_name_plural = 'Configuraciones de Alertas'
        unique_together = ['usuario', 'tipo_alerta']


class LogAlerta(models.Model):
    """Registro de alertas enviadas"""
    ESTADO_CHOICES = [
        ('enviado', 'Enviado'),
        ('error', 'Error'),
        ('pendiente', 'Pendiente'),
    ]
    
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='logs_alertas')
    tipo_alerta = models.CharField('Tipo', max_length=50)
    mensaje = models.TextField('Mensaje')
    canal = models.CharField('Canal', max_length=10)
    estado = models.CharField('Estado', max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    error = models.TextField('Error', blank=True)
    fecha_envio = models.DateTimeField('Fecha de envío', auto_now_add=True)
    
    class Meta:
        verbose_name = 'Log de Alerta'
        verbose_name_plural = 'Logs de Alertas'
        ordering = ['-fecha_envio']
    
    def __str__(self):
        return f"{self.usuario.username} - {self.tipo_alerta} - {self.fecha_envio}"