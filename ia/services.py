# ia/services.py

import random
from datetime import date, timedelta

from django.utils import timezone

from core.models import Sucursal
from productos.models import Producto
from ia.forecasting import (
    SEASONAL_PERIOD,
    backtest,
    holt_winters_forecast,
    seasonal_naive_forecast,
)
from ia.models import (
    PrediccionDemandaIA,
    PrediccionDemandaDetalleIA,
    DemandaHistoricaIA,
)

HIST_DIAS = 90        # días de historia sintética por producto
BACKTEST_FOLDS = 4    # ventanas de evaluación (rolling origin)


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


def generar_prediccion(producto, horizonte_dias=7, sucursal=None):
    """
    Fits Holt-Winters (statsmodels) on the product's synthetic history, forecasts
    `horizonte_dias` days and stores a rolling-origin backtest (MAPE) for both the
    model and a seasonal-naive baseline. Persists header + detail rows.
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

    pronostico = holt_winters_forecast(serie, horizonte_dias)
    modelo_bt = backtest(serie, holt_winters_forecast, horizon=horizonte_dias, folds=BACKTEST_FOLDS)
    baseline_bt = backtest(serie, seasonal_naive_forecast, horizon=horizonte_dias, folds=BACKTEST_FOLDS)

    pred = PrediccionDemandaIA.objects.create(
        id_producto=producto,
        id_sucursal=sucursal,
        modelo="holt_winters",
        fecha_generacion=timezone.now(),
        horizonte_dias=horizonte_dias,
        fuente_datos=f"Holt-Winters aditivo (m={SEASONAL_PERIOD}, statsmodels) | {len(serie)}d sint.",
        mape_modelo=round(modelo_bt.mape, 2),
        mape_baseline=round(baseline_bt.mape, 2),
        backtest_folds=modelo_bt.folds,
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
