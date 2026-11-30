# logistica/views.py

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from core.models import Sucursal
from logistica.services import optimizar_recorrido


@login_required
def logistica_form(request):
    """
    Formulario para elegir las sucursales a visitar (en cualquier orden).
    El punto de partida es la fábrica.
    """
    fabrica = Sucursal.objects.filter(activo=True, tipo=Sucursal.Tipo.FABRICA).first()
    sucursales = (
        Sucursal.objects
        .filter(activo=True, tipo=Sucursal.Tipo.SUCURSAL)
        .order_by("nombre")
    )
    return render(request, "logistica/form.html", {
        "fabrica": fabrica,
        "sucursales": sucursales,
    })


@login_required
def generar_ruta(request):
    """
    Calcula el mejor orden de visita (TSP exacto por fuerza bruta, distancia
    Haversine) y genera el link de Google Maps con la ruta ya ordenada.
    """
    if request.method != "POST":
        return redirect("logistica_form")

    seleccionadas = [s for s in request.POST.getlist("sucursales") if s]
    descripcion = request.POST.get("descripcion", "").strip()
    volver = request.POST.get("volver_origen") == "on"

    if not seleccionadas:
        messages.error(request, "Debe seleccionar al menos una sucursal.")
        return redirect("logistica_form")

    fabrica = Sucursal.objects.filter(activo=True, tipo=Sucursal.Tipo.FABRICA).first()
    paradas = list(Sucursal.objects.filter(pk__in=seleccionadas, activo=True))

    # Origen: la fábrica si existe; si no, la primera parada seleccionada.
    origen = fabrica or paradas[0]
    paradas = [p for p in paradas if p.pk != origen.pk]

    if not paradas:
        messages.error(request, "Seleccioná al menos una sucursal distinta de la fábrica.")
        return redirect("logistica_form")

    resultado = optimizar_recorrido(origen, paradas, volver_al_origen=volver)

    # Secuencia completa de puntos (origen primero; y de nuevo al final si es ida y vuelta)
    secuencia = [origen] + resultado["orden"]
    if volver:
        secuencia = secuencia + [origen]

    return render(request, "logistica/ruta_generada.html", {
        "descripcion": descripcion,
        "secuencia": secuencia,
        "distancia_km": resultado["distancia_km"],
        "optimizado": resultado["optimizado"],
        "volver": volver,
        "link": _construir_url_maps(secuencia),
    })


def _construir_url_maps(secuencia):
    """
    Arma una URL de Google Maps Directions con los puntos en orden.
    Usa coordenadas si están disponibles; si no, cae a la dirección de texto.
    """
    puntos = []
    for suc in secuencia:
        if suc.latitud is not None and suc.longitud is not None:
            puntos.append(f"{suc.latitud},{suc.longitud}")
        else:
            partes = [p for p in [suc.direccion, suc.ciudad, suc.provincia] if p]
            puntos.append(", ".join(partes) if partes else suc.nombre)

    destinos = "/".join(p.replace(" ", "+") for p in puntos)
    return "https://www.google.com/maps/dir/" + destinos
