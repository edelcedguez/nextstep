from django.urls import path, include
from . import views

app_name = 'finanzas'

urlpatterns = [
    path('', views.index, name='index'),
    path('presupuestos/', views.presupuestos_lista, name='presupuestos'),
    path('presupuestos/crear/', views.presupuesto_crear, name='presupuesto_crear'),
    path('presupuestos/editar/<int:id>/', views.presupuesto_editar, name='presupuesto_editar'),
    path('presupuestos/eliminar/<int:id>/', views.presupuesto_eliminar, name='presupuesto_eliminar'),
    path('gastos/', views.gastos_lista, name='gastos'),
    path('gastos/crear/', views.gasto_crear, name='gasto_crear'),
    path('gastos/editar/<int:id>/', views.gasto_editar, name='gasto_editar'),
    path('gastos/eliminar/<int:id>/', views.gasto_eliminar, name='gasto_eliminar'),
    path('comparativa/', views.comparativa, name='comparativa'),
    path('alertas/', views.alertas_lista, name='alertas'),
    path('alertas/api/', views.alertas_api, name='alertas_api'),
    path('alertas/marcar/<int:id>/', views.marcar_alerta, name='marcar_alerta'),
    path('historial/', views.historial_lista, name='historial'),
    path('api/items-por-tipo/', views.items_por_tipo, name='items_por_tipo'),

    path('alertas/eliminar/<int:id>/', views.eliminar_alerta, name='eliminar_alerta'),
    path('alertas/eliminar-todas/', views.eliminar_todas_alertas, name='eliminar_todas_alertas'),
 
 # Deudas (integrado dentro de finanzas)
    path('deudas/', views.deudas_dashboard, name='deudas_dashboard'),
    path('deudas/tarjetas/', views.tarjeta_list, name='tarjeta_list'),
    path('deudas/tarjetas/crear/', views.tarjeta_create, name='tarjeta_create'),
    path('deudas/tarjetas/editar/<int:tarjeta_id>/', views.tarjeta_edit, name='tarjeta_edit'),
    path('deudas/tarjetas/eliminar/<int:tarjeta_id>/', views.tarjeta_delete, name='tarjeta_delete'),
    
    path('deudas/personales/', views.deuda_personal_list, name='deuda_personal_list'),
    path('deudas/personales/crear/', views.deuda_personal_create, name='deuda_personal_create'),
    path('deudas/personales/editar/<int:deuda_id>/', views.deuda_personal_edit, name='deuda_personal_edit'),
    path('deudas/personales/eliminar/<int:deuda_id>/', views.deuda_personal_delete, name='deuda_personal_delete'),
    path('deudas/personales/pago/<int:deuda_id>/', views.agregar_pago_deuda, name='agregar_pago_deuda'),
    
    path('deudas/paylater/', views.paylater_list, name='paylater_list'),
    path('deudas/paylater/crear/', views.paylater_create, name='paylater_create'),
    path('deudas/paylater/editar/<int:paylater_id>/', views.paylater_edit, name='paylater_edit'),
    path('deudas/paylater/eliminar/<int:paylater_id>/', views.paylater_delete, name='paylater_delete'),
    path('deudas/paylater/pago/<int:paylater_id>/', views.agregar_pago_paylater, name='agregar_pago_paylater'),
]