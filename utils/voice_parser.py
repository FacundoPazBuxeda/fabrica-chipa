# utils/voice_parser.py

import re
from typing import Optional, Dict


UNIDADES = [
    "kilos", "kilo", "kg",
    "gramos", "gramo", "gr",
    "litros", "litro", "l",
    "paquetes", "paquete",
    "bolsas", "bolsa",
    "unidades", "unidad",
    "cajas", "caja",
    "sacos", "saco",
]

STOPWORDS = [
    "ingreso", "ingresar", "ingresé",
    "agregar", "agrego", "agregué",
    "sumar", "sumo", "sumé",
    "registrar", "registro", "registré",
    "de", "del", "la", "el", "los", "las",
    "materia", "prima", "materias", "primas",
    "producto", "productos",
    "un", "una",
]

NUMEROS_PALABRAS = {
    "cero": 0,
    "uno": 1,
    "una": 1,
    "dos": 2,
    "tres": 3,
    "cuatro": 4,
    "cinco": 5,
    "seis": 6,
    "siete": 7,
    "ocho": 8,
    "nueve": 9,
    "diez": 10,
    "once": 11,
    "doce": 12,
    "trece": 13,
    "catorce": 14,
    "quince": 15,
    "veinte": 20,
    "treinta": 30,
    "cuarenta": 40,
    "cincuenta": 50,
    "sesenta": 60,
    "setenta": 70,
    "ochenta": 80,
    "noventa": 90,
    "cien": 100,
}


def _extraer_cantidad(texto: str) -> Optional[float]:
    if not texto:
        return None

    t = texto.lower()

    # 1) Buscar número explícito: "10", "10.5", "10,5"
    match = re.search(r"\b(\d+([.,]\d+)?)\b", t)
    if match:
        valor = match.group(1).replace(",", ".")
        try:
            return float(valor)
        except ValueError:
            pass

    # 2) Buscar palabra de número: "cinco", "veinte", etc.
    palabras = re.findall(r"\w+", t)
    for p in palabras:
        if p in NUMEROS_PALABRAS:
            return float(NUMEROS_PALABRAS[p])

    return None


def _extraer_unidad(texto: str) -> Optional[str]:
    if not texto:
        return None

    t = texto.lower()
    for u in UNIDADES:
        if f" {u} " in f" {t} ":
            return u
    return None


def _limpiar_producto(texto: str, cantidad: Optional[float], unidad: Optional[str]) -> str:
    if not texto:
        return ""

    t = texto.lower()

    # Quitar número si estaba en dígitos
    if cantidad is not None:
        # quito tanto la versión con punto como sin
        entero = int(cantidad)
        t = t.replace(str(entero), " ")
        t = t.replace(str(cantidad), " ")

    # Quitar unidad si la hay
    if unidad:
        t = t.replace(unidad, " ")

    # Quitar stopwords
    for sw in STOPWORDS:
        t = t.replace(f" {sw} ", " ")
        if t.startswith(sw + " "):
            t = t[len(sw) + 1 :]

    # Normalizar espacios
    t = re.sub(r"\s+", " ", t).strip()

    return t


def parse_voice_command(texto: str) -> Dict[str, Optional[str]]:
    """
    Recibe una frase tipo:
      "ingreso 10 paquetes de harina 0000"
    y devuelve algo como:
      {
        "texto_original": "...",
        "cantidad": 10.0,
        "unidad": "paquetes",
        "producto": "harina 0000"
      }
    """
    if not texto:
        return {
            "texto_original": "",
            "cantidad": None,
            "unidad": None,
            "producto": "",
        }

    cantidad = _extraer_cantidad(texto)
    unidad = _extraer_unidad(texto)
    producto = _limpiar_producto(texto, cantidad, unidad)

    return {
        "texto_original": texto,
        "cantidad": cantidad,
        "unidad": unidad,
        "producto": producto,
    }
