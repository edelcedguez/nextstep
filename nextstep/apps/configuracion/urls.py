from django.urls import path
from . import views

app_name = 'configuracion'

urlpatterns = [
    path('', views.index, name='index'),
    
    # Tipos de Gasto
    path('tipos-gasto/', views.tipos_gasto_lista, name='tipos_gasto'),
    path('tipos-gasto/editar/<int:id>/', views.tipo_gasto_editar, name='tipo_gasto_editar'),
    path('tipos-gasto/eliminar/<int:id>/', views.tipo_gasto_eliminar, name='tipo_gasto_eliminar'),
    
    # Items de Gasto
    path('items-gasto/', views.items_gasto_lista, name='items_gasto'),
    path('items-gasto/editar/<int:id>/', views.item_gasto_editar, name='item_gasto_editar'),
    path('items-gasto/eliminar/<int:id>/', views.item_gasto_eliminar, name='item_gasto_eliminar'),
    
    # Métodos de Pago
    path('metodos-pago/', views.metodos_pago_lista, name='metodos_pago'),
    path('metodos-pago/editar/<int:id>/', views.metodo_pago_editar, name='metodo_pago_editar'),
    path('metodos-pago/eliminar/<int:id>/', views.metodo_pago_eliminar, name='metodo_pago_eliminar'),
    path('metodos-pago/toggle/<int:id>/', views.metodo_pago_toggle, name='metodo_pago_toggle'),
    
    # Ingresos
    path('ingresos/', views.ingresos_lista, name='ingresos'),
    path('ingresos/guardar/', views.ingreso_guardar, name='ingreso_guardar'),
    path('ingresos/eliminar/<int:id>/', views.ingreso_eliminar, name='ingreso_eliminar'),
    
    # Tipos de Meta
    path('tipos-meta/', views.tipo_meta_list, name='tipo_meta_list'),
    path('tipos-meta/crear/', views.tipo_meta_create, name='tipo_meta_create'),
    path('tipos-meta/editar/<int:id>/', views.tipo_meta_edit, name='tipo_meta_edit'),
    path('tipos-meta/eliminar/<int:id>/', views.tipo_meta_delete, name='tipo_meta_delete'),
    path('tipos-meta/toggle/<int:id>/', views.tipo_meta_toggle, name='tipo_meta_toggle'),

    path('alertas/', views.alertas_configuracion, name='alertas_configuracion'),
    #path('alertas/', views.alertas_configuracion, name='alertas_configuracion'),
]