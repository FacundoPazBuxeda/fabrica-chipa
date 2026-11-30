import pytest

from utils.voice_parser import match_catalog, parse_voice_command

CATALOG = ["Harina de Mandioca", "Queso Paraguay", "Huevos", "Leche", "Sal", "Manteca", "Chipa Tradicional"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ingresar 20 kilos de harina de mandioca", ("ingreso", "Harina de Mandioca", 20.0, "kg")),
        ("descontá 250 gramos de sal", ("egreso", "Sal", 250.0, "g")),
        ("producir 30 kilos de chipa tradicional", ("produccion", "Chipa Tradicional", 30.0, "kg")),
        ("sumar medio kilo de sal", ("ingreso", "Sal", 0.5, "kg")),
        ("anotá 2,5 kilos de manteca que entraron", ("ingreso", "Manteca", 2.5, "kg")),
        ("ingresar treinta y cinco kilos de harina", ("ingreso", "Harina de Mandioca", 35.0, "kg")),
        ("compramos una caja de huevos", ("ingreso", "Huevos", 1.0, "caja")),
    ],
)
def test_parses_action_product_quantity_and_unit(text, expected):
    result = parse_voice_command(text, CATALOG)
    assert (result["accion"], result["producto"], result["cantidad"], result["unidad"]) == expected


def test_unit_word_is_not_mistaken_for_an_action():
    # "sacos" starts like "sacar" (egreso) but is a unit here.
    result = parse_voice_command("tres sacos de harina", CATALOG)
    assert result["accion"] is None
    assert result["unidad"] == "saco"


def test_missing_fields_are_none():
    result = parse_voice_command("anotar ingreso de manteca", CATALOG)
    assert result["cantidad"] is None
    assert result["unidad"] is None


def test_unknown_product_is_not_forced_into_the_catalog():
    assert parse_voice_command("ingresar 10 kilos de azúcar", CATALOG)["producto"] is None


def test_without_catalog_returns_free_text_product():
    assert parse_voice_command("agregar 3 kilos de harina de maíz")["producto"] == "harina maíz"


def test_empty_text():
    result = parse_voice_command("", CATALOG)
    assert result["accion"] is None and result["producto"] is None


@pytest.mark.parametrize(
    ("spoken", "name"),
    [
        ("queso", "Queso Paraguay"),
        ("QUESO PARAGUAY", "Queso Paraguay"),
        ("chipá", "Chipa Tradicional"),
        ("aceite", None),
    ],
)
def test_match_catalog(spoken, name):
    assert match_catalog(spoken, CATALOG) == name
