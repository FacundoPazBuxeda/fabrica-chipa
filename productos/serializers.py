from rest_framework import serializers

from productos.models import MovimientoProducto, Producto


class ProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Producto
        fields = '__all__'


class MovimientoProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = MovimientoProducto
        fields = '__all__'
