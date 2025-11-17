from rest_framework import serializers
from productos.models import Producto, MovimientoProducto


class ProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Producto
        fields = '__all__'


class MovimientoProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = MovimientoProducto
        fields = '__all__'
