# apps/metas/urls.py
from django.urls import path
from . import views

app_name = 'metas'

urlpatterns = [
    # Vista principal
    path('', views.index, name='index'),
    path('lista/', views.index, name='lista'),
    
    # CRUD de metas
    path('detalle/<int:meta_id>/', views.detalle_meta, name='detalle'),
    path('crear/', views.crear_meta, name='crear'),
    path('editar/<int:meta_id>/', views.editar_meta, name='editar_meta'),
    path('eliminar/<int:meta_id>/', views.eliminar_meta, name='eliminar_meta'),
    path('api/reordenar/', views.reordenar_metas, name='reordenar_metas'),

    # Objetivos
    path('objetivo/crear/<int:meta_id>/', views.crear_objetivo, name='crear_objetivo'),
    path('objetivo/editar/<int:objetivo_id>/', views.editar_objetivo, name='editar_objetivo'),
    path('objetivo/eliminar/<int:objetivo_id>/', views.eliminar_objetivo, name='eliminar_objetivo'),
    
    # Tareas
    path('tarea/crear/<int:objetivo_id>/', views.crear_tarea, name='crear_tarea'),
    path('tarea/editar/<int:tarea_id>/', views.editar_tarea, name='editar_tarea'),
    path('tarea/eliminar/<int:tarea_id>/', views.eliminar_tarea, name='eliminar_tarea'),
    
    # Subtareas
    path('subtarea/crear/<int:tarea_id>/', views.crear_subtarea, name='crear_subtarea'),
    path('subtarea/editar/<int:subtarea_id>/', views.editar_subtarea, name='editar_subtarea'),
    path('subtarea/eliminar/<int:subtarea_id>/', views.eliminar_subtarea, name='eliminar_subtarea'),
    
    # Checklist Diario
    path('checklist/', views.checklist_diario, name='checklist_diario'),
    path('checklist/historial/', views.historial_checklist, name='historial_checklist'),
    
    # APIs
    path('api/toggle-subtarea/', views.toggle_subtarea_api, name='toggle_subtarea_api'),
    path('api/toggle-tarea-directa/', views.toggle_tarea_directa_api, name='toggle_tarea_directa_api'),
    path('api/agregar-subtarea/', views.agregar_subtarea_api, name='agregar_subtarea_api'),
    path('api/toggle-tarea/', views.toggle_tarea_diaria, name='toggle_tarea_diaria'),
    path('api/reset-checklist/', views.reset_checklist_dia, name='reset_checklist_dia'),

    path('api/reordenar/objetivos/', views.reordenar_objetivos, name='reordenar_objetivos'),
    path('api/reordenar/tareas/', views.reordenar_tareas, name='reordenar_tareas'),
    path('api/reordenar/subtareas/', views.reordenar_subtareas, name='reordenar_subtareas'),
    path('api/reordenar/tareas-checklist/', views.reordenar_tareas_checklist, name='reordenar_tareas_checklist'),


    path('timeline/<int:meta_id>/', views.timeline_meta, name='timeline_meta'),
    path('api/progreso-meta/<int:meta_id>/', views.progreso_meta_api, name='progreso_meta_api'),

    path('timeline-target/<int:meta_id>/', views.timeline_target, name='timeline_target'),
    path('timeline-target/', views.timeline_target_all, name='timeline_target_all'),

]