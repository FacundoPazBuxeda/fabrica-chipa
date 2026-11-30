from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.models import Sucursal


@login_required
def listar_sucursales(request):
    sucursales = Sucursal.objects.filter(activo=True)
    return render(request, "sucursales/listar.html", {"sucursales": sucursales})


@login_required
def crear_sucursal(request):
    if request.method == "POST":
        nombre = request.POST.get("nombre")
        direccion = request.POST.get("direccion")
        ciudad = request.POST.get("ciudad")
        provincia = request.POST.get("provincia")
        codigo_postal = request.POST.get("codigo_postal")
        tipo = request.POST.get("tipo")

        Sucursal.objects.create(
            nombre=nombre,
            direccion=direccion,
            ciudad=ciudad,
            provincia=provincia,
            codigo_postal=codigo_postal,
            tipo=tipo,
            activo=True,
        )

        messages.success(request, "Sucursal creada correctamente.")
        return redirect("listar_sucursales")

    return render(request, "sucursales/crear.html")


@login_required
def editar_sucursal(request, sucursal_id):
    sucursal = get_object_or_404(Sucursal, pk=sucursal_id)

    if request.method == "POST":
        sucursal.nombre = request.POST.get("nombre")
        sucursal.direccion = request.POST.get("direccion")
        sucursal.ciudad = request.POST.get("ciudad")
        sucursal.provincia = request.POST.get("provincia")
        sucursal.codigo_postal = request.POST.get("codigo_postal")
        sucursal.tipo = request.POST.get("tipo")
        sucursal.save()

        messages.success(request, "Sucursal actualizada.")
        return redirect("listar_sucursales")

    return render(request, "sucursales/editar.html", {"sucursal": sucursal})


@login_required
@require_POST
def eliminar_sucursal(request, sucursal_id):
    sucursal = get_object_or_404(Sucursal, pk=sucursal_id)
    sucursal.activo = False
    sucursal.save()
    messages.success(request, "Sucursal eliminada.")
    return redirect("listar_sucursales")
