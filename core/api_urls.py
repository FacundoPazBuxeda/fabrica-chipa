# core/api_urls.py

from django.urls import path, include
from rest_framework import routers
from core.models import Sucursal
from core.serializers import SucursalSerializer
from rest_framework import viewsets


class SucursalViewSet(viewsets.ModelViewSet):
    queryset = Sucursal.objects.all()
    serializer_class = SucursalSerializer


router = routers.DefaultRouter()
router.register(r'sucursales', SucursalViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
