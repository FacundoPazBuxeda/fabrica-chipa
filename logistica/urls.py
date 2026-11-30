# logistica/urls.py

from django.urls import path

from logistica import views

urlpatterns = [
    path('', views.logistica_form, name='logistica_form'),
    path('ruta/', views.generar_ruta, name='generar_ruta'),
]
