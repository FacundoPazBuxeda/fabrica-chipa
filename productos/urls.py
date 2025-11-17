# productos/urls.py

from django.urls import path
from productos import views

urlpatterns = [
    path('', views.listar_productos, name='listar_productos'),
    path('crear/', views.crear_producto, name='crear_producto'),
    path('egreso/<int:producto_id>/', views.egreso_producto, name='egreso_producto'),
]
