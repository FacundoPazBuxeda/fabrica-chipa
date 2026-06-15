from django.db import transaction
from django.utils import timezone
from datetime import timedelta

from produccion.models import OrdenProduccion, Receta, RecetaItem, Lote
from materias_primas.services import (
    registrar_consumo_materia_prima,
    obtener_stock_materia_prima,
)
from productos.models import MovimientoProducto


@transaction.atomic
def confirmar_produccion(orden_id, usuario):
    op = OrdenProduccion.objects.select_for_update().get(pk=orden_id)
    producto = op.id_producto

    # 1. Obtener la receta activa
    receta = Receta.objects.filter(id_producto=producto, es_activa=True).first()
    if not receta:
        raise Exception("El producto no tiene receta activa.")

    receta_items = RecetaItem.objects.filter(id_receta=receta)
    if not receta_items.exists():
        raise Exception("La receta no tiene materias primas cargadas.")

    # Cantidad final producida (si no se ingresó, usar programada)
    cantidad_producida = op.cantidad_producida or op.cantidad_programada

    # 1.b Pre-chequeo de stock: ninguna materia prima puede quedar negativa.
    # Se valida ANTES de consumir para no dejar movimientos a medias y poder
    # mostrar un mensaje claro de qué falta.
    faltantes = []
    for item in receta_items:
        consumo_total = cantidad_producida * item.cantidad_por_unidad_producto
        stock_actual = obtener_stock_materia_prima(item.id_materia_prima.id)
        if stock_actual < consumo_total:
            faltantes.append(
                f"{item.id_materia_prima.nombre} "
                f"(necesita {consumo_total:.2f} {item.id_materia_prima.unidad_medida}, "
                f"hay {stock_actual:.2f})"
            )

    if faltantes:
        raise Exception(
            "Stock insuficiente de materia prima: " + "; ".join(faltantes)
        )

    # 2. Consumir materias primas según la receta
    for item in receta_items:
        consumo_total = cantidad_producida * item.cantidad_por_unidad_producto
        registrar_consumo_materia_prima(
            materia_id=item.id_materia_prima.id,
            cantidad=consumo_total,
            usuario=usuario,
            id_orden_produccion=op,
            observaciones=f"Consumo por OP #{op.id}"
        )

    # 3. Crear lote
    codigo_lote = f"LOTE-{op.id}-{int(timezone.now().timestamp())}"

    fecha_prod = op.fecha_produccion
    fecha_venc = fecha_prod + timedelta(days=producto.shelf_life_dias or 3)

    lote = Lote.objects.create(
        codigo_lote=codigo_lote,
        id_producto=producto,
        id_orden_produccion=op,
        fecha_produccion=fecha_prod,
        fecha_vencimiento=fecha_venc,
        cantidad_inicial=cantidad_producida
    )

    # 4. Registrar ingreso a stock de producto terminado
    MovimientoProducto.objects.create(
        id_producto=producto,
        id_lote=lote,
        cantidad=cantidad_producida,
        tipo=MovimientoProducto.TipoMovimiento.PRODUCCION,
        observaciones=f"Producción OP #{op.id}",
        id_usuario=usuario  # asegurate que el campo se llame así en el modelo
    )

    op.cantidad_producida = cantidad_producida
    op.save()

    return lote
