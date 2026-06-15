# core/views.py

import json
from datetime import date, timedelta

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum

from materias_primas.models import MateriaPrima, MovimientoMateriaPrima
from productos.models import Producto, MovimientoProducto
from produccion.models import OrdenProduccion
from ia.models import PrediccionDemandaIA, PrediccionDemandaDetalleIA


@login_required
def dashboard(request):
    # --- Contadores ---
    mp_count = MateriaPrima.objects.filter(activo=True).count()
    productos_count = Producto.objects.filter(activo=True).count()

    # --- Última orden de producción ---
    ultima_op = (
        OrdenProduccion.objects
        .select_related("id_producto")
        .order_by("-id")
        .first()
    )

    # --- Última predicción y demanda estimada para hoy ---
    ultima_pred = (
        PrediccionDemandaIA.objects
        .select_related("id_producto")
        .order_by("-fecha_generacion")
        .first()
    )
    demanda_hoy = None
    if ultima_pred:
        primer_detalle = (
            PrediccionDemandaDetalleIA.objects
            .filter(id_prediccion=ultima_pred)
            .order_by("fecha")
            .first()
        )
        if primer_detalle:
            demanda_hoy = int(primer_detalle.cantidad_predicha)

    # --- Movimientos recientes de materias primas (últimos 5) ---
    movimientos_recientes = (
        MovimientoMateriaPrima.objects
        .select_related("id_materia_prima", "id_usuario")
        .order_by("-fecha_creacion")[:5]
    )

    # --- Predicciones recientes (últimas 3) ---
    predicciones_recientes = (
        PrediccionDemandaIA.objects
        .select_related("id_producto")
        .order_by("-fecha_generacion")[:3]
    )

    # --- Datos para el gráfico: producción (kg) de los últimos 7 días ---
    hoy = date.today()
    dias_semana = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
    labels_grafico = []
    datos_grafico = []

    for i in range(6, -1, -1):
        dia = hoy - timedelta(days=i)
        total = (
            MovimientoProducto.objects
            .filter(fecha__date=dia, tipo=MovimientoProducto.TipoMovimiento.PRODUCCION)
            .aggregate(t=Sum("cantidad"))["t"] or 0
        )
        labels_grafico.append(dias_semana[dia.weekday()])
        datos_grafico.append(float(total))

    return render(request, "dashboard.html", {
        "mp_count": mp_count,
        "productos_count": productos_count,
        "ultima_op": ultima_op,
        "demanda_hoy": demanda_hoy,
        "ultima_pred": ultima_pred,
        "movimientos_recientes": movimientos_recientes,
        "predicciones_recientes": predicciones_recientes,
        "labels_grafico": json.dumps(labels_grafico),
        "datos_grafico": json.dumps(datos_grafico),
    })
