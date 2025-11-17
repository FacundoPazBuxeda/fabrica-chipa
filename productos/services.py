from django.db import transaction
from django.db.models import Sum
from productos.models import Producto, MovimientoProducto
from produccion.models import Lote


def obtener_stock_producto(producto_id):
    """
    Devuelve el stock actual del producto (todas las sucursales).
    """
    total = MovimientoProducto.objects.filter(
        id_producto=producto_id
    ).aggregate(total=Sum('cantidad'))['total']

    return total or 0


@transaction.atomic
def registrar_egreso_producto(producto_id, cantidad, usuario, lote_id=None, destino_texto=""):
    """
    Registra un egreso de producto terminado.
    """
    prod = Producto.objects.get(pk=producto_id)
    lote = None

    if lote_id:
        lote = Lote.objects.get(pk=lote_id)

    mov = MovimientoProducto.objects.create(
        id_producto=prod,
        id_lote=lote,
        cantidad=-abs(cantidad),
        tipo=MovimientoProducto.TipoMovimiento.EGRESO,
        observaciones=destino_texto,
        id_usuario=usuario
    )

    return mov
