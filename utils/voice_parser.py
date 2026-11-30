"""Rule-based parser for Spanish voice commands.

Turns a transcript such as "ingresar 20 kilos de harina de mandioca" into
{action, quantity, unit, product}. It is the offline baseline and the fallback
for the LLM extractor in `utils.voice_llm`.

Output keys stay in Spanish because the voice UI and forms already use them.
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from collections.abc import Iterable

# Spoken unit -> canonical unit
UNIT_ALIASES = {
    "kilos": "kg", "kilo": "kg", "kilogramos": "kg", "kilogramo": "kg", "kg": "kg",
    "gramos": "g", "gramo": "g", "gr": "g", "grs": "g", "g": "g",
    "litros": "litro", "litro": "litro", "lt": "litro", "lts": "litro", "l": "litro",
    "mililitros": "ml", "ml": "ml",
    "unidades": "unidad", "unidad": "unidad",
    "docenas": "docena", "docena": "docena",
    "paquetes": "paquete", "paquete": "paquete",
    "bolsas": "bolsa", "bolsa": "bolsa",
    "cajas": "caja", "caja": "caja",
    "sacos": "saco", "saco": "saco",
}

# Verb stem -> action. Matched as word prefixes so conjugations are covered
# ("ingresá", "ingresamos", "descontar", "descuento", ...).
ACTION_STEMS = {
    "ingres": "ingreso", "agreg": "ingreso", "sum": "ingreso", "carg": "ingreso",
    "entr": "ingreso", "recib": "ingreso", "compr": "ingreso",
    "egres": "egreso", "descont": "egreso", "descuent": "egreso", "rest": "egreso",
    "sac": "egreso", "us": "egreso", "consum": "egreso", "retir": "egreso",
    "merm": "egreso", "tir": "egreso", "venc": "egreso",
    "produc": "produccion", "produj": "produccion", "fabric": "produccion",
    "elabor": "produccion", "horne": "produccion",
}

NUMBER_WORDS = {
    "cero": 0, "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4,
    "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
    "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
    "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19,
    "veinte": 20, "veinticinco": 25, "treinta": 30, "cuarenta": 40,
    "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80,
    "noventa": 90, "cien": 100, "ciento": 100, "doscientos": 200,
    "trescientos": 300, "quinientos": 500, "mil": 1000,
}
FRACTION_WORDS = {"medio": 0.5, "media": 0.5, "cuarto": 0.25}

FILLER_WORDS = {
    "de", "del", "la", "el", "los", "las", "y", "a", "al", "en", "por", "para",
    "quiero", "queremos", "necesito", "hay", "que", "por favor", "favor",
    "registrar", "registra", "registro", "registrá", "anotar", "anota", "anotá",
    "hacer", "hace", "hacé", "poner", "pone", "poné", "stock", "inventario",
    "materia", "prima", "materias", "primas", "producto", "productos",
    "ingreso", "egreso", "orden", "lote", "kilo", "kilos",
}


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def _normalize(text: str) -> str:
    t = text.lower()
    t = re.sub(r"(\d),(\d)", r"\1.\2", t)          # decimal comma -> dot
    t = re.sub(r"[,;:!?¡¿]", " ", t)
    t = re.sub(r"\.(?!\d)", " ", t)                 # keep decimal points only
    return re.sub(r"\s+", " ", t).strip()


def _words(text: str) -> list[str]:
    return _normalize(text).split()


def detect_action(text: str) -> str | None:
    for word in _words(text):
        if word in UNIT_ALIASES:
            continue
        plain = _strip_accents(word)
        for stem, action in ACTION_STEMS.items():
            if plain.startswith(stem) and len(plain) > len(stem):
                return action
    return None


def extract_quantity(text: str) -> float | None:
    words = _words(text)
    for i, w in enumerate(words):
        if re.fullmatch(r"\d+(?:\.\d+)?", w):
            value = float(w)
            nxt = words[i + 1] if i + 1 < len(words) else ""
            if nxt in ("y", "con") and i + 2 < len(words) and words[i + 2] in FRACTION_WORDS:
                value += FRACTION_WORDS[words[i + 2]]
            return value
    for i, w in enumerate(words):
        plain = _strip_accents(w)
        if plain in FRACTION_WORDS:
            return FRACTION_WORDS[plain]
        if plain in NUMBER_WORDS and plain not in ("un", "una"):
            value = float(NUMBER_WORDS[plain])
            # "veinte y cinco", "ciento cincuenta", "dos y medio"
            j = i + 1
            while j < len(words):
                nxt = _strip_accents(words[j])
                if nxt == "y":
                    j += 1
                    continue
                if nxt in NUMBER_WORDS and NUMBER_WORDS[nxt] < value:
                    value += NUMBER_WORDS[nxt]
                elif nxt in FRACTION_WORDS:
                    value += FRACTION_WORDS[nxt]
                else:
                    break
                j += 1
            return value
    # "un kilo", "una docena": the article is the quantity
    for i, w in enumerate(words[:-1]):
        if w in ("un", "una") and words[i + 1] in UNIT_ALIASES:
            return 1.0
    return None


def extract_unit(text: str) -> str | None:
    for w in _words(text):
        if w in UNIT_ALIASES:
            return UNIT_ALIASES[w]
    return None


def match_catalog(candidate: str, catalog: Iterable[str]) -> str | None:
    """Map free text to the closest catalog name (accent- and case-insensitive)."""
    names = list(catalog)
    if not candidate or not names:
        return None
    by_plain = {_strip_accents(n.lower()): n for n in names}
    cand = _strip_accents(candidate.lower())
    if cand in by_plain:
        return by_plain[cand]
    # substring match either way ("queso" -> "Queso Paraguay")
    contains = [n for p, n in by_plain.items() if cand in p or p in cand]
    if len(contains) == 1:
        return contains[0]
    close = difflib.get_close_matches(cand, list(by_plain), n=1, cutoff=0.6)
    return by_plain[close[0]] if close else None


def extract_product(text: str, catalog: Iterable[str] | None = None) -> str | None:
    kept = []
    for w in _words(text):
        plain = _strip_accents(w)
        if re.fullmatch(r"\d+(?:\.\d+)?", w) or w in UNIT_ALIASES:
            continue
        if plain in NUMBER_WORDS or plain in FRACTION_WORDS or w in FILLER_WORDS:
            continue
        if any(plain.startswith(stem) and len(plain) > len(stem) for stem in ACTION_STEMS):
            continue
        kept.append(w)
    free_text = " ".join(kept).strip()
    if catalog is not None:
        return match_catalog(free_text, catalog)
    return free_text or None


def parse_voice_command(texto: str, catalog: Iterable[str] | None = None) -> dict:
    """Parse a transcript. `catalog` (product / raw-material names) is optional;
    when given, the product is mapped to the closest catalog entry or None."""
    texto = (texto or "").strip()
    catalog = list(catalog) if catalog is not None else None
    return {
        "texto_original": texto,
        "accion": detect_action(texto) if texto else None,
        "cantidad": extract_quantity(texto) if texto else None,
        "unidad": extract_unit(texto) if texto else None,
        "producto": extract_product(texto, catalog) if texto else None,
    }
