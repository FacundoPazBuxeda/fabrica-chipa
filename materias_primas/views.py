from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from materias_primas.models import MateriaPrima, MovimientoMateriaPrima
from materias_primas.services import (
    registrar_ingreso_materia_prima,
    obtener_stock_materia_prima
)
from django.contrib.auth.decorators import login_required


@login_required
def listar_materias_primas(request):
    materias = MateriaPrima.objects.filter(activo=True)
    return render(request, "materias_primas/listar.html", {"materias": materias})


@login_required
def crear_materia_prima(request):
    if request.method == "POST":
        nombre = request.POST.get("nombre")
        unidad = request.POST.get("unidad")
        descripcion = request.POST.get("descripcion")

        MateriaPrima.objects.create(
            nombre=nombre,
            unidad_medida=unidad,
            descripcion=descripcion,
            activo=True
        )

        messages.success(request, "Materia prima creada correctamente.")
        return redirect("listar_materias_primas")

    return render(request, "materias_primas/crear.html")


@login_required
def ingresar_materia_prima(request, materia_id):
    mp = get_object_or_404(MateriaPrima, pk=materia_id)

    if request.method == "POST":
        cantidad = float(request.POST.get("cantidad"))
        observaciones = request.POST.get("observaciones")

        registrar_ingreso_materia_prima(
            materia_id=mp.id,
            cantidad=cantidad,
            usuario=request.user,
            observaciones=observaciones
        )

        messages.success(request, "Ingreso registrado correctamente.")
        return redirect("listar_materias_primas")

    return render(request, "materias_primas/ingresar.html", {"mp": mp})


@login_required
def detalle_materia_prima(request, materia_id):
    mp = get_object_or_404(MateriaPrima, pk=materia_id)
    stock = obtener_stock_materia_prima(mp.id)
    movimientos = MovimientoMateriaPrima.objects.filter(id_materia_prima=mp).order_by("-fecha")

    return render(request, "materias_primas/detalle.html", {
        "mp": mp,
        "stock": stock,
        "movimientos": movimientos
    })
