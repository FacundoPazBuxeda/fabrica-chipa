"""
Optimización del orden de visita de sucursales (TSP).

Variante simple del MVP: como las rutas tienen pocas paradas, se resuelve el
TSP de forma EXACTA por fuerza bruta (se prueban todas las permutaciones) usando
distancia geodésica (Haversine) sobre las coordenadas lat/long de cada sucursal.

No usa dependencias externas (solo la librería estándar). El trazado vial y los
tiempos los resuelve Google Maps con la ruta ya ordenada.
"""

import math
from itertools import permutations


def _haversine_km(lat1, lon1, lat2, lon2):
    """Distancia en km entre dos puntos (lat/long) sobre la superficie terrestre."""
    radio_tierra = 6371.0  # km
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * radio_tierra * math.asin(math.sqrt(a))


def _coords(sucursal):
    """Devuelve (lat, lon) como float, o None si la sucursal no tiene coordenadas."""
    if sucursal is None or sucursal.latitud is None or sucursal.longitud is None:
        return None
    return (float(sucursal.latitud), float(sucursal.longitud))


def optimizar_recorrido(origen, paradas, volver_al_origen=False):
    """
    Calcula el mejor orden para visitar 'paradas' partiendo de 'origen'.

    Devuelve un dict:
      - orden: lista de sucursales en el orden óptimo (sin incluir el origen)
      - distancia_km: distancia total estimada del recorrido (o None si no se pudo)
      - optimizado: True si se optimizó con coordenadas; False si faltan coordenadas
                    (en ese caso se devuelve el orden de entrada sin cambios).
    """
    paradas = list(paradas)
    origen_coord = _coords(origen)

    # Si falta alguna coordenada, no se puede optimizar de forma fiable.
    if origen_coord is None or any(_coords(p) is None for p in paradas) or not paradas:
        return {"orden": paradas, "distancia_km": None, "optimizado": False}

    def distancia_total(secuencia):
        total = 0.0
        actual = origen_coord
        for suc in secuencia:
            destino = _coords(suc)
            total += _haversine_km(actual[0], actual[1], destino[0], destino[1])
            actual = destino
        if volver_al_origen:
            total += _haversine_km(actual[0], actual[1], origen_coord[0], origen_coord[1])
        return total

    mejor = min(permutations(paradas), key=distancia_total)
    return {
        "orden": list(mejor),
        "distancia_km": round(distancia_total(mejor), 1),
        "optimizado": True,
    }
