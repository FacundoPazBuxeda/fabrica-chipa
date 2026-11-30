from django.db import transaction
from django.db.models import Sum

from materias_primas.models import MateriaPrima, MovimientoMateriaPrima


def obtener_stock_materia_prima(materia_id):
    """
    Devuelve el stock actual (suma de movimientos).
    """
    stock = MovimientoMateriaPrima.objects.filter(
        id_materia_prima=materia_id
    ).aggregate(total=Sum('cantidad'))['total']

    return stock or 0


@transaction.atomic
def registrar_ingreso_materia_prima(materia_id, cantidad, usuario, observaciones=""):
    """
    Registra un ingreso simple.
    """
    mp = MateriaPrima.objects.get(pk=materia_id)

    mov = MovimientoMateriaPrima.objects.create(
        id_materia_prima=mp,
        cantidad=cantidad,
        tipo=MovimientoMateriaPrima.TipoMovimiento.INGRESO,
        observaciones=observaciones,
        id_usuario=usuario
    )

    return mov


@transaction.atomic
def registrar_consumo_materia_prima(materia_id, cantidad, usuario, id_orden_produccion, observaciones=""):
    """
    Registra un consumo (cantidad negativa).
    """
    mp = MateriaPrima.objects.get(pk=materia_id)

    mov = MovimientoMateriaPrima.objects.create(
        id_materia_prima=mp,
        cantidad=-abs(cantidad),
        tipo=MovimientoMateriaPrima.TipoMovimiento.CONSUMO,
        observaciones=observaciones,
        id_usuario=usuario,
        id_orden_produccion=id_orden_produccion
    )

    return mov
