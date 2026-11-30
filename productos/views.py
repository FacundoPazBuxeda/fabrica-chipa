from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from produccion.models import Lote
from productos.models import Producto
from productos.services import obtener_stock_producto, registrar_egreso_producto


@login_required
def listar_productos(request):
    productos = Producto.objects.filter(activo=True).order_by("nombre")
    productos_con_stock = [
        {"prod": p, "stock": obtener_stock_producto(p.id)}
        for p in productos
    ]
    return render(request, "productos/listar.html", {
        "productos_con_stock": productos_con_stock,
    })


@login_required
def crear_producto(request):
    if request.method == "POST":
        nombre = request.POST.get("nombre", "").strip()
        unidad = request.POST.get("unidad", "").strip()
        shelf_raw = request.POST.get("shelf", "").strip()

        if not nombre or not unidad:
            messages.error(request, "El nombre y la unidad de medida son obligatorios.")
            return render(request, "productos/crear.html")

        try:
            shelf = int(shelf_raw) if shelf_raw else 7
            if shelf <= 0:
                raise ValueError
        except (ValueError, TypeError):
            messages.error(request, "Los días de vida útil deben ser un número entero positivo.")
            return render(request, "productos/crear.html")

        Producto.objects.create(
            nombre=nombre,
            unidad_medida=unidad,
            shelf_life_dias=shelf,
            activo=True
        )
        messages.success(request, "Producto creado correctamente.")
        return redirect("listar_productos")

    return render(request, "productos/crear.html")


@login_required
def egreso_producto(request, producto_id):
    prod = get_object_or_404(Producto, pk=producto_id)
    # FEFO: lotes ordenados por vencimiento (primero el que vence primero)
    lotes = Lote.objects.filter(id_producto=prod, activo=True).order_by("fecha_vencimiento")

    if request.method == "POST":
        stock = obtener_stock_producto(prod.id)
        cantidad_raw = request.POST.get("cantidad", "").replace(",", ".")
        try:
            cantidad = float(cantidad_raw)
            if cantidad <= 0:
                raise ValueError
        except (ValueError, TypeError):
            messages.error(request, "La cantidad debe ser un número mayor a cero.")
            return render(request, "productos/egreso.html", {
                "producto": prod, "stock": stock, "lotes": lotes
            })

        if cantidad > float(stock):
            messages.error(
                request,
                f"No hay stock suficiente. Disponible: "
                f"{stock} {prod.unidad_medida}."
            )
            return render(request, "productos/egreso.html", {
                "producto": prod, "stock": stock, "lotes": lotes
            })

        # FEFO: si no se eligió lote, se descuenta del que vence primero
        lote_id = request.POST.get("lote_id") or None
        if lote_id is None and lotes.exists():
            lote_id = lotes.first().id

        destino = request.POST.get("destino")
        registrar_egreso_producto(
            producto_id=prod.id,
            cantidad=cantidad,
            usuario=request.user,
            lote_id=lote_id,
            destino_texto=destino
        )
        messages.success(request, "Egreso registrado correctamente.")
        return redirect("listar_productos")

    stock = obtener_stock_producto(prod.id)

    return render(request, "productos/egreso.html", {
        "producto": prod,
        "stock": stock,
        "lotes": lotes
    })

@login_required
def editar_producto(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id, activo=True)

    if request.method == "POST":
        producto.nombre = request.POST.get("nombre")
        producto.descripcion = request.POST.get("descripcion") or ""
        producto.unidad_medida = request.POST.get("unidad")
        shelf_life = request.POST.get("shelf_life")

        try:
            producto.shelf_life_dias = int(shelf_life) if shelf_life not in [None, ""] else None
        except ValueError:
            producto.shelf_life_dias = None

        producto.save()
        messages.success(request, "Producto actualizado correctamente.")
        return redirect("listar_productos")

    return render(request, "productos/editar.html", {"producto": producto})


@login_required
@require_POST
def eliminar_producto(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id, activo=True)
    producto.activo = False
    producto.save()
    messages.success(request, "Producto eliminado (inactivado) correctamente.")
    return redirect("listar_productos")