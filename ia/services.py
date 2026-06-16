# ia/services.py

import random
from datetime import datetime, date, timedelta

from core.models import Sucursal
from productos.models import Producto
from ia.models import (
    PrediccionDemandaIA,
    PrediccionDemandaDetalleIA,
    DemandaHistoricaIA,
)

# Hiperparámetros del modelo Holt-Winters aditivo (suavizado exponencial triple).
HW_ALPHA = 0.5    # suavizado del nivel
HW_BETA = 0.1     # suavizado de la tendencia
HW_GAMMA = 0.3    # suavizado de la estacionalidad
HW_PERIODO = 7    # estacionalidad semanal
HIST_DIAS = 90    # días de historia sintética por producto


def _generar_historia(producto, dias=HIST_DIAS):
    """
    Construye una serie diaria sintética y REPRODUCIBLE por producto (semilla
    fija) con: nivel base + tendencia leve + estacionalidad semanal (picos de
    fin de semana) + ruido gaussiano. La serie termina ayer.
    """
    rng = random.Random(producto.id)            # semilla fija -> reproducible
    base = 90 + rng.randint(-10, 10)
    tendencia = rng.uniform(0.05, 0.25)         # leve crecimiento diario
    # Patrón semanal por día (lun=0 ... dom=6): más demanda el fin de semana.
    patron = [-6, -9, -7, -2, 8, 20, 12]

    ayer = date.today() - timedelta(days=1)
    inicio = ayer - timedelta(days=dias - 1)

    filas = []
    for i in range(dias):
        d = inicio + timedelta(days=i)
        valor = base + tendencia * i + patron[d.weekday()] + rng.gauss(0, 4)
        filas.append((d, max(0.0, round(valor, 2))))
    return filas


def _asegurar_historia(producto, dias=HIST_DIAS):
    """Garantiza que exista historia sintética al día (terminando ayer)."""
    ayer = date.today() - timedelta(days=1)
    ultima = (
        DemandaHistoricaIA.objects
        .filter(id_producto=producto)
        .order_by("-fecha")
        .values_list("fecha", flat=True)
        .first()
    )
    if ultima == ayer:
        return
    DemandaHistoricaIA.objects.filter(id_producto=producto).delete()
    filas = _generar_historia(producto, dias)
    DemandaHistoricaIA.objects.bulk_create([
        DemandaHistoricaIA(id_producto=producto, fecha=d, cantidad=v)
        for d, v in filas
    ])


def _holt_winters_aditivo(serie, periodo, alpha, beta, gamma, horizonte):
    """
    Holt-Winters aditivo (triple suavizado exponencial) implementado a mano.

    Ecuaciones de recurrencia (estacionalidad aditiva):
        nivel_t      = a*(y_t - s_{t-m}) + (1-a)*(nivel_{t-1} + tend_{t-1})
        tendencia_t  = b*(nivel_t - nivel_{t-1}) + (1-b)*tend_{t-1}
        estacional_t = g*(y_t - nivel_t) + (1-g)*s_{t-m}
        pronostico_h = nivel_t + h*tend_t + s_{t+h-m}

    Devuelve la lista de 'horizonte' valores pronosticados (>= 0).
    """
    n = len(serie)

    # --- Inicialización ---
    nivel = sum(serie[:periodo]) / periodo
    if n >= 2 * periodo:
        tendencia = sum(
            (serie[periodo + i] - serie[i]) for i in range(periodo)
        ) / (periodo * periodo)
    else:
        tendencia = (serie[-1] - serie[0]) / max(1, n - 1)
    estacional = [serie[i] - nivel for i in range(periodo)]

    # --- Recurrencia sobre la serie observada ---
    for i in range(n):
        y = serie[i]
        idx = i % periodo
        s_old = estacional[idx]
        nivel_ant = nivel
        nivel = alpha * (y - s_old) + (1 - alpha) * (nivel + tendencia)
        tendencia = beta * (nivel - nivel_ant) + (1 - beta) * tendencia
        estacional[idx] = gamma * (y - nivel) + (1 - gamma) * s_old

    # --- Pronóstico ---
    pronostico = []
    for h in range(1, horizonte + 1):
        idx = (n - 1 + h) % periodo
        valor = nivel + h * tendencia + estacional[idx]
        pronostico.append(max(0.0, valor))
    return pronostico


def generar_prediccion(producto, horizonte_dias=7, sucursal=None):
    """
    Ajusta Holt-Winters sobre la serie histórica sintética del producto y
    genera el pronóstico para 'horizonte_dias'. Persiste cabecera + detalle.
    """
    if horizonte_dias <= 0:
        horizonte_dias = 7

    _asegurar_historia(producto)
    serie = [
        float(c) for c in (
            DemandaHistoricaIA.objects
            .filter(id_producto=producto)
            .order_by("fecha")
            .values_list("cantidad", flat=True)
        )
    ]

    pronostico = _holt_winters_aditivo(
        serie, HW_PERIODO, HW_ALPHA, HW_BETA, HW_GAMMA, horizonte_dias
    )

    pred = PrediccionDemandaIA.objects.create(
        id_producto=producto,
        id_sucursal=sucursal,
        modelo="holt_winters",
        fecha_generacion=datetime.now(),
        horizonte_dias=horizonte_dias,
        fuente_datos=(
            f"Holt-Winters aditivo (a={HW_ALPHA} b={HW_BETA} g={HW_GAMMA}, "
            f"m={HW_PERIODO}) | {len(serie)}d sint."
        ),
    )

    fecha_inicio = date.today() + timedelta(days=1)
    PrediccionDemandaDetalleIA.objects.bulk_create([
        PrediccionDemandaDetalleIA(
            id_prediccion=pred,
            fecha=fecha_inicio + timedelta(days=i),
            cantidad_predicha=round(v, 2),
        )
        for i, v in enumerate(pronostico)
    ])
    return pred
