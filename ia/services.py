# ia/services.py

import random
from datetime import datetime, timedelta

from core.models import Sucursal
from productos.models import Producto
from ia.models import PrediccionDemandaIA, PrediccionDemandaDetalleIA


def generar_prediccion_dummy(
    producto: Producto,
    horizonte_dias: int = 7,
    sucursal: Sucursal | None = None,
    modelo: str = "holt_winters",
    fuente_datos: str = "dataset_sintetico_v1",
):
    """
    Genera una predicción sintética de demanda para un producto dado y un horizonte en días.

    Lógica simple:
    - Demanda base aleatoria entre 80 y 120 unidades.
    - Tendencia creciente o decreciente leve.
    - Ruido aleatorio pequeño en cada día.

    Esto NO entrena ningún modelo real, solo simula resultados con forma razonable
    para poder mostrar el flujo completo (IA -> tablas -> informe).
    """

    if horizonte_dias <= 0:
        horizonte_dias = 7

    ahora = datetime.now()

    pred = PrediccionDemandaIA.objects.create(
        id_producto=producto,
        id_sucursal=sucursal,
        modelo=modelo,
        fecha_generacion=ahora,
        horizonte_dias=horizonte_dias,
        fuente_datos=fuente_datos,
    )

    # Configurar una demanda base y una tendencia
    demanda_base = random.randint(80, 120)
    tendencia = random.choice([-2, -1, 0, 1, 2])  # leve
    fecha_inicio = ahora.date() + timedelta(days=1)

    for i in range(horizonte_dias):
        fecha = fecha_inicio + timedelta(days=i)

        # Demanda diaria sintética
        demanda_dia = demanda_base + tendencia * i + random.randint(-5, 5)
        if demanda_dia < 0:
            demanda_dia = 0

        PrediccionDemandaDetalleIA.objects.create(
            id_prediccion=pred,
            fecha=fecha,
            cantidad_predicha=demanda_dia,
        )

    return pred
