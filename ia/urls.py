# ia/urls.py

from django.urls import path

from ia import views

urlpatterns = [
    # Dashboard de predicción
    path('', views.ia_dashboard, name='ia_dashboard'),
    path('prediccion/<int:prediccion_id>/', views.ver_prediccion, name='ver_prediccion'),

    # Endpoint para Speech-to-Text (usado por JS)
    path('stt/', views.transcribir_audio, name='transcribir_audio'),

    # Parseo del texto reconocido por la Web Speech API del navegador
    path('parse-voz/', views.parsear_voz, name='parsear_voz'),
]
