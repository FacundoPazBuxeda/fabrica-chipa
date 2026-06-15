# logistica/views.py

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from core.models import Sucursal


@login_required
def logistica_form(request):
    """
    Muestra el formulario para elegir hasta 3 sucursales
    y escribir qué se está llevando.
    """
    sucursales = Sucursal.objects.filter(activo=True)

    return render(request, "logistica/form.html", {
        "sucursales": sucursales
    })


@login_required
def generar_ruta(request):
    """
    Genera un link de Google Maps con el trazado.
    """
    if request.method != "POST":
        return redirect("logistica_form")

    # Sucursales seleccionadas
    s1 = request.POST.get("sucursal1")
    s2 = request.POST.get("sucursal2")
    s3 = request.POST.get("sucursal3")
    descripcion = request.POST.get("descripcion")

    sucursales_ids = [s1, s2, s3]
    sucursales_ids = [s for s in sucursales_ids if s not in [None, "", "0"]]

    if not sucursales_ids:
        messages.error(request, "Debe seleccionar al menos una sucursal.")
        return redirect("logistica_form")

    # Obtener direcciones reales
    direcciones = []
    for sid in sucursales_ids:
        suc = Sucursal.objects.get(pk=sid)
        direcciones.append(f"{suc.direccion}, {suc.ciudad}, {suc.provincia}")

    # Generar URL de Google Maps (simplificada)
    base_url = "https://www.google.com/maps/dir/"
    destinos = "/".join([d.replace(" ", "+") for d in direcciones])

    url_final = base_url + destinos

    return render(request, "logistica/ruta_generada.html", {
    "link": url_final,
    "descripcion": descripcion
})

