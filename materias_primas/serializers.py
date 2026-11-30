from rest_framework import serializers

from materias_primas.models import MateriaPrima, MovimientoMateriaPrima


class MateriaPrimaSerializer(serializers.ModelSerializer):
    class Meta:
        model = MateriaPrima
        fields = '__all__'


class MovimientoMateriaPrimaSerializer(serializers.ModelSerializer):
    class Meta:
        model = MovimientoMateriaPrima
        fields = '__all__'
