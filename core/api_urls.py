# core/api_urls.py

from django.urls import include, path
from rest_framework import routers, viewsets

from core.models import Sucursal
from core.serializers import SucursalSerializer


class SucursalViewSet(viewsets.ModelViewSet):
    queryset = Sucursal.objects.all()
    serializer_class = SucursalSerializer


router = routers.DefaultRouter()
router.register(r'sucursales', SucursalViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
