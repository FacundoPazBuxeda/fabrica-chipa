from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from productos.models import Producto, MovimientoProducto
from productos.services import (
    registrar_egreso_producto,
    obtener_stock_producto
)
from produccion.models import Lote
from django.contrib.auth.decorators import login_required


@login_required
def listar_productos(request):
    productos = Producto.objects.filter(activo=True)
    return render(request, "productos/listar.html", {"productos": productos})


@login_required
def crear_producto(request):
    if request.method == "POST":
        nombre = request.POST.get("nombre")
        unidad = request.POST.get("unidad")
        shelf = int(request.POST.get("shelf"))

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
    lotes = Lote.objects.filter(id_producto=prod, activo=True)

    if request.method == "POST":
        cantidad = float(request.POST.get("cantidad"))
        lote_id = request.POST.get("lote_id")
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
def eliminar_producto(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id, activo=True)
    producto.activo = False
    producto.save()
    messages.success(request, "Producto eliminado (inactivado) correctamente.")
    return redirect("listar_productos")