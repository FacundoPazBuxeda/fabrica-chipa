from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from produccion.models import OrdenProduccion, Receta, Lote
from produccion.services import confirmar_produccion
from django.contrib.auth.decorators import login_required


@login_required
def listar_ordenes(request):
    ordenes = OrdenProduccion.objects.all().order_by("-id")
    return render(request, "produccion/listar_op.html", {"ordenes": ordenes})


@login_required
def crear_orden_produccion(request):
    from productos.models import Producto  # evitar import cycles
    productos = Producto.objects.filter(activo=True)

    if request.method == "POST":
        prod_id = request.POST.get("producto_id")
        cantidad = float(request.POST.get("cantidad"))
        fecha = request.POST.get("fecha")

        OrdenProduccion.objects.create(
            id_producto_id=prod_id,
            cantidad_programada=cantidad,
            fecha_produccion=fecha,
            id_usuario_creador=request.user
        )

        messages.success(request, "Orden creada correctamente.")
        return redirect("listar_ordenes")

    return render(request, "produccion/crear_op.html", {"productos": productos})


@login_required
def confirmar_orden(request, orden_id):
    op = get_object_or_404(OrdenProduccion, pk=orden_id)

    if request.method == "POST":
        try:
            lote = confirmar_produccion(orden_id, request.user)
            messages.success(request, f"Producción confirmada. Lote generado: {lote.codigo_lote}")
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")

        return redirect("listar_ordenes")

    return render(request, "produccion/confirmar_op.html", {"op": op})
