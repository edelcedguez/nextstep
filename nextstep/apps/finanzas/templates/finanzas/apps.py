# apps/deudas/apps.py
from django.apps import AppConfig

class DeudasConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.deudas'  # ← Así debe estar
    verbose_name = 'Gestión de Deudas'