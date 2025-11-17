from django.db import transaction
from ia.models import (
    DemandaHistoricaIA,
    PrediccionDemandaIA,
    PrediccionDemandaDetalleIA
)
from django.utils import timezone
import random


@transaction.atomic
def generar_prediccion_dummy(producto, dias=7):
    """
    Genera una predicción simple/dummy.
    Ejemplo de TFG: modelo ficticio.
    """
    pred = PrediccionDemandaIA.objects.create(
        id_producto=producto,
        modelo="holt_winters_dummy",
        horizonte_dias=dias,
        fuente_datos="dataset_sintetico_tfg"
    )

    fecha_inicio = timezone.now().date()

    # Genera valores ficticios (+10%, -10%)
    for i in range(dias):
        fecha = fecha_inicio + timezone.timedelta(days=i)
        cantidad = random.randint(20, 60)

        PrediccionDemandaDetalleIA.objects.create(
            id_prediccion=pred,
            fecha=fecha,
            cantidad_predicha=cantidad
        )

    return pred
