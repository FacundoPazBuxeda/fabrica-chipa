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
    "producir", "producción", "produciré", "produje", "producimos",
    "hacer", "hago", "hice",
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


def _normalizar_texto(texto: str) -> str:
    """
    Minúsculas + quitar signos de puntuación básicos, pero
    dejando números y letras.
    """
    t = texto.lower()
    # Reemplazar comas/puntos sueltos por espacio
    t = re.sub(r"[,\.;:]", " ", t)
    # Normalizar espacios
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _extraer_cantidad(texto: str) -> Optional[float]:
    if not texto:
        return None

    t = _normalizar_texto(texto)

    # 1) Buscar número explícito: "10", "10.5"
    match = re.search(r"\b(\d+(?:[.,]\d+)?)\b", t)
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

    t = _normalizar_texto(texto)

    for u in UNIDADES:
        # Usamos regex con límites de palabra para evitar falsos positivos
        patron = r"\b" + re.escape(u) + r"\b"
        if re.search(patron, t):
            return u
    return None


def _limpiar_producto(
    texto: str,
    cantidad: Optional[float],
    unidad: Optional[str]
) -> str:
    if not texto:
        return ""

    t = _normalizar_texto(texto)

    # Quitar cantidad si estaba como número
    if cantidad is not None:
        # Probamos entero y decimal
        entero = int(cantidad)
        patrones_num = {str(entero)}
        # si la cantidad tenía decimales, agregamos también la variante con punto
        if cantidad != entero:
            patrones_num.add(str(cantidad).replace(",", "."))
        for num in patrones_num:
            t = re.sub(rf"\b{re.escape(num)}\b", " ", t)

    # Quitar unidad si la hay
    if unidad:
        t = re.sub(rf"\b{re.escape(unidad)}\b", " ", t)

    # Quitar stopwords y numeros escritos en palabra (ej: "cinco", "dos")
    palabras = t.split()
    palabras_filtradas = [
        p for p in palabras
        if p not in STOPWORDS and p not in NUMEROS_PALABRAS
    ]
    t = " ".join(palabras_filtradas)

    # Normalizar espacios otra vez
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
