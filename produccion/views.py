from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from produccion.models import OrdenProduccion, Receta, Lote
from produccion.services import confirmar_produccion
from django.contrib.auth.decorators import login_required
from decimal import Decimal, InvalidOperation
from datetime import date

@login_required
def listar_ordenes(request):
    ordenes = (
        OrdenProduccion.objects
        .select_related("id_producto", "id_usuario_creador")
        .prefetch_related("lote_set")
        .order_by("-id")
    )
    return render(request, "produccion/listar_op.html", {"ordenes": ordenes})


@login_required
def crear_orden_produccion(request):
    from productos.models import Producto
    productos = Producto.objects.filter(activo=True)

    if request.method == "POST":
        prod_id = request.POST.get("producto_id")
        cantidad_raw = request.POST.get("cantidad")
        # Si la fecha queda en blanco, se usa la fecha de hoy.
        fecha = request.POST.get("fecha") or date.today()

        if not prod_id or not cantidad_raw:
            messages.error(request, "Debe completar producto y cantidad.")
            return redirect("crear_orden_produccion")

        try:
            cantidad = Decimal(cantidad_raw.replace(",", "."))
        except (InvalidOperation, AttributeError):
            messages.error(request, "La cantidad ingresada no es válida.")
            return redirect("crear_orden_produccion")

        OrdenProduccion.objects.create(
            id_producto_id=prod_id,
            cantidad_programada=cantidad,
            fecha_produccion=fecha,
            id_usuario_creador=request.user
        )

        messages.success(request, "Orden creada correctamente.")
        return redirect("listar_ordenes")

    return render(request, "produccion/crear_op.html", {
        "productos": productos,
        "hoy": date.today(),
    })



@login_required
def confirmar_orden(request, orden_id):
    op = get_object_or_404(OrdenProduccion, pk=orden_id)

    if request.method == "POST":
        if op.cantidad_producida is not None:
            messages.warning(request, "Esta orden ya fue confirmada anteriormente.")
            return redirect("listar_ordenes")
        try:
            lote = confirmar_produccion(orden_id, request.user)
            messages.success(request, f"Producción confirmada. Lote generado: {lote.codigo_lote}")
        except Exception as e:
            messages.error(request, f"Error al confirmar: {str(e)}")
        return redirect("listar_ordenes")

    # Cargar receta activa para mostrar qué se va a consumir
    receta = Receta.objects.filter(id_producto=op.id_producto, es_activa=True).first()
    from produccion.models import RecetaItem
    receta_items = (
        RecetaItem.objects.filter(id_receta=receta).select_related("id_materia_prima")
        if receta else []
    )

    return render(request, "produccion/confirmar_op.html", {
        "op": op,
        "receta": receta,
        "receta_items": receta_items,
        "ya_confirmada": op.cantidad_producida is not None,
    })
