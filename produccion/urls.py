# produccion/urls.py

from django.urls import path

from produccion import views

urlpatterns = [
    path('', views.listar_ordenes, name='listar_ordenes'),
    path('crear/', views.crear_orden_produccion, name='crear_orden_produccion'),
    path('confirmar/<int:orden_id>/', views.confirmar_orden, name='confirmar_orden'),

    # Recetas (a partir del producto)
    path('receta/<int:producto_id>/', views.ver_receta, name='ver_receta'),
    path('receta/<int:producto_id>/editar/', views.editar_receta, name='editar_receta'),
]
