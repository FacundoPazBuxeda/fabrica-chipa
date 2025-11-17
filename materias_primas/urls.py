# materias_primas/urls.py

from django.urls import path
from materias_primas import views

urlpatterns = [
    path('', views.listar_materias_primas, name='listar_materias_primas'),
    path('crear/', views.crear_materia_prima, name='crear_materia_prima'),
    path('ingresar/<int:materia_id>/', views.ingresar_materia_prima, name='ingresar_materia_prima'),
    path('detalle/<int:materia_id>/', views.detalle_materia_prima, name='detalle_materia_prima'),
]
