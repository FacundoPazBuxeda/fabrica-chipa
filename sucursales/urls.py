from django.urls import path

from sucursales import views

urlpatterns = [
    path('', views.listar_sucursales, name='listar_sucursales'),
    path('crear/', views.crear_sucursal, name='crear_sucursal'),
    path('editar/<int:sucursal_id>/', views.editar_sucursal, name='editar_sucursal'),
    path('eliminar/<int:sucursal_id>/', views.eliminar_sucursal, name='eliminar_sucursal'),
]
