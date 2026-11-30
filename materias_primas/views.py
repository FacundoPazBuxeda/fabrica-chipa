from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from materias_primas.models import MateriaPrima, MovimientoMateriaPrima
from materias_primas.services import obtener_stock_materia_prima, registrar_ingreso_materia_prima


@login_required
def listar_materias_primas(request):
    q = request.GET.get("q", "").strip()
    materias_qs = MateriaPrima.objects.filter(activo=True)
    if q:
        materias_qs = materias_qs.filter(nombre__icontains=q)
    materias_qs = materias_qs.order_by("nombre")

    materias_con_stock = [
        {"mp": m, "stock": obtener_stock_materia_prima(m.id)}
        for m in materias_qs
    ]

    return render(request, "materias_primas/listar.html", {
        "materias_con_stock": materias_con_stock,
        "q": q,
    })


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
        cantidad_raw = request.POST.get("cantidad", "").replace(",", ".")
        try:
            cantidad = float(cantidad_raw)
            if cantidad <= 0:
                raise ValueError
        except (ValueError, TypeError):
            messages.error(request, "La cantidad debe ser un número mayor a cero.")
            return render(request, "materias_primas/ingresar.html", {"mp": mp})

        observaciones = request.POST.get("observaciones")
        registrar_ingreso_materia_prima(
            materia_id=mp.id,
            cantidad=cantidad,
            usuario=request.user,
            observaciones=observaciones
        )
        messages.success(request, f"Ingreso de {cantidad} {mp.unidad_medida} registrado correctamente.")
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

@login_required
def editar_materia_prima(request, materia_id):
    materia = get_object_or_404(MateriaPrima, pk=materia_id, activo=True)

    if request.method == "POST":
        materia.nombre = request.POST.get("nombre")
        materia.unidad_medida = request.POST.get("unidad")
        materia.descripcion = request.POST.get("descripcion") or ""
        stock_minimo = request.POST.get("stock_minimo")

        try:
            materia.stock_minimo = float(stock_minimo) if stock_minimo not in [None, ""] else None
        except ValueError:
            materia.stock_minimo = None

        materia.save()
        messages.success(request, "Materia prima actualizada correctamente.")
        return redirect("listar_materias_primas")

    return render(request, "materias_primas/editar.html", {"materia": materia})


@login_required
@require_POST
def eliminar_materia_prima(request, materia_id):
    materia = get_object_or_404(MateriaPrima, pk=materia_id, activo=True)
    materia.activo = False
    materia.save()
    messages.success(request, "Materia prima eliminada (inactivada) correctamente.")
    return redirect("listar_materias_primas")