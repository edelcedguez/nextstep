# apps/configuracion/services.py
from django.core.mail import send_mail
from django.conf import settings
import requests
from .models import ConfiguracionAlertas, LogAlerta
from datetime import datetime

class ServicioAlertas:
    
    @staticmethod
    def enviar_email(destinatario, asunto, mensaje):
        """Enviar alerta por correo electrónico"""
        try:
            send_mail(
                subject=asunto,
                message=mensaje,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[destinatario],
                fail_silently=False,
            )
            return True, "Email enviado"
        except Exception as e:
            return False, str(e)
    
    @staticmethod
    def enviar_sms(telefono, mensaje):
        """Enviar alerta por SMS usando Twilio o servicio similar"""
        # Opción 1: Usar Twilio (requiere configuración)
        # from twilio.rest import Client
        # client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        # message = client.messages.create(body=mensaje, from_=settings.TWILIO_PHONE_NUMBER, to=telefono)
        
        # Opción 2: Usar API de SMS (ejemplo con TextLocal)
        # Opción 3: Log para pruebas
        print(f"[SMS] Enviando a {telefono}: {mensaje}")
        return True, "SMS enviado (simulado)"
    
    @classmethod
    def procesar_alertas(cls, usuario, tipo_alerta, mensaje, asunto=None):
        """Procesar y enviar alerta según configuración del usuario"""
        try:
            config = ConfiguracionAlertas.objects.get(usuario=usuario, tipo_alerta=tipo_alerta, activa=True)
        except ConfiguracionAlertas.DoesNotExist:
            return None
        
        if not config.activa:
            return None
        
        resultados = []
        
        # Enviar por email
        if config.canal in ['email', 'ambos'] and config.email_notificacion:
            asunto_email = asunto or f"Alerta: {mensaje[:50]}"
            exito, error = cls.enviar_email(config.email_notificacion, asunto_email, mensaje)
            resultados.append(('email', exito, error))
            
            LogAlerta.objects.create(
                usuario=usuario,
                tipo_alerta=tipo_alerta,
                mensaje=mensaje,
                canal='email',
                estado='enviado' if exito else 'error',
                error=error if not exito else ''
            )
        
        # Enviar por SMS
        if config.canal in ['sms', 'ambos'] and config.telefono_notificacion:
            exito, error = cls.enviar_sms(config.telefono_notificacion, mensaje[:160])  # SMS limitado a 160 caracteres
            resultados.append(('sms', exito, error))
            
            LogAlerta.objects.create(
                usuario=usuario,
                tipo_alerta=tipo_alerta,
                mensaje=mensaje[:160],
                canal='sms',
                estado='enviado' if exito else 'error',
                error=error if not exito else ''
            )
        
        return resultados