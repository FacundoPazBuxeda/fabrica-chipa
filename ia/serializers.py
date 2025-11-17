from rest_framework import serializers
from ia.models import (
    DemandaHistoricaIA,
    PrediccionDemandaIA,
    PrediccionDemandaDetalleIA
)


class DemandaHistoricaIASerializer(serializers.ModelSerializer):
    class Meta:
        model = DemandaHistoricaIA
        fields = '__all__'


class PrediccionDemandaIASerializer(serializers.ModelSerializer):
    class Meta:
        model = PrediccionDemandaIA
        fields = '__all__'


class PrediccionDemandaDetalleIASerializer(serializers.ModelSerializer):
    class Meta:
        model = PrediccionDemandaDetalleIA
        fields = '__all__'
