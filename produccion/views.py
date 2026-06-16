from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from produccion.models import OrdenProduccion, Receta, RecetaItem, Lote
from produccion.services import confirmar_produccion
from materias_primas.models import MateriaPrima
from productos.models import Producto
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


@login_required
def ver_receta(request, producto_id):
    """Detalle (solo lectura) de la receta de un producto."""
    producto = get_object_or_404(Producto, pk=producto_id)
    receta = Receta.objects.filter(id_producto=producto, es_activa=True).first()
    items = (
        RecetaItem.objects.filter(id_receta=receta).select_related("id_materia_prima")
        if receta else []
    )
    return render(request, "produccion/ver_receta.html", {
        "producto": producto,
        "receta": receta,
        "items": items,
    })


@login_required
def editar_receta(request, producto_id):
    """
    Crea o edita la receta de un producto con una grilla fija: una fila por
    materia prima activa, con su cantidad por unidad de producto terminado.
    """
    producto = get_object_or_404(Producto, pk=producto_id)
    materias = MateriaPrima.objects.filter(activo=True).order_by("nombre")
    receta = Receta.objects.filter(id_producto=producto, es_activa=True).first()

    def render_form(post=None):
        if post is not None:
            filas = [
                {"mp": mp, "cantidad": post.get(f"cantidad_{mp.id}", "")}
                for mp in materias
            ]
        else:
            existentes = {}
            if receta:
                existentes = {
                    it.id_materia_prima_id: it.cantidad_por_unidad_producto
                    for it in RecetaItem.objects.filter(id_receta=receta)
                }
            filas = [
                {"mp": mp, "cantidad": existentes.get(mp.id, "")}
                for mp in materias
            ]
        return render(request, "produccion/editar_receta.html", {
            "producto": producto,
            "receta": receta,
            "filas": filas,
        })

    if request.method == "POST":
        items_a_guardar = []
        for mp in materias:
            raw = request.POST.get(f"cantidad_{mp.id}", "").strip().replace(",", ".")
            if not raw:
                continue
            try:
                cantidad = float(raw)
            except ValueError:
                messages.error(request, f"Cantidad inválida para {mp.nombre}.")
                return render_form(request.POST)
            if cantidad > 0:
                items_a_guardar.append((mp, cantidad))

        if not items_a_guardar:
            messages.error(request, "La receta debe tener al menos un ingrediente con cantidad mayor a cero.")
            return render_form(request.POST)

        with transaction.atomic():
            if not receta:
                receta = Receta.objects.create(
                    id_producto=producto,
                    nombre=f"Receta {producto.nombre}",
                    es_activa=True,
                )
            ids = {mp.id for mp, _ in items_a_guardar}
            RecetaItem.objects.filter(id_receta=receta).exclude(
                id_materia_prima_id__in=ids
            ).delete()
            for mp, cantidad in items_a_guardar:
                RecetaItem.objects.update_or_create(
                    id_receta=receta,
                    id_materia_prima=mp,
                    defaults={
                        "cantidad_por_unidad_producto": cantidad,
                        "unidad_medida": mp.unidad_medida,
                    },
                )

        messages.success(request, "Receta guardada correctamente.")
        return redirect("ver_receta", producto_id=producto.id)

    return render_form()
