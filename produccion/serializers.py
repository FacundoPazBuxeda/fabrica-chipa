from rest_framework import serializers

from produccion.models import Lote, OrdenProduccion, Receta, RecetaItem


class OrdenProduccionSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrdenProduccion
        fields = '__all__'


class RecetaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Receta
        fields = '__all__'


class RecetaItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecetaItem
        fields = '__all__'


class LoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lote
        fields = '__all__'
