"""Integration tests on the seeded demo data: production, forecasts and key views."""

import io
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.urls import reverse

from core.models import Sucursal
from ia.models import PrediccionDemandaIA
from materias_primas.services import obtener_stock_materia_prima
from produccion.models import Lote, OrdenProduccion, RecetaItem
from produccion.services import confirmar_produccion
from productos.models import Producto

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded(monkeypatch):
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "test-password")
    call_command("seed", stdout=io.StringIO())
    return User.objects.get(username="admin")


@pytest.fixture
def client_logged(client, seeded):
    client.force_login(seeded)
    return client


def pending_order():
    return OrdenProduccion.objects.get(cantidad_producida__isnull=True)


def test_seed_creates_demo_data(seeded):
    assert Sucursal.objects.count() == 8
    assert Producto.objects.filter(nombre="Chipa Tradicional").exists()
    assert PrediccionDemandaIA.objects.filter(mape_modelo__isnull=False).exists()


def test_confirming_an_order_consumes_raw_materials_and_creates_a_lot(seeded):
    order = pending_order()
    items = list(RecetaItem.objects.filter(id_receta__id_producto=order.id_producto))
    before = {i.id_materia_prima_id: obtener_stock_materia_prima(i.id_materia_prima_id) for i in items}

    lot = confirmar_produccion(order.id, seeded)

    assert lot.cantidad_inicial == order.cantidad_programada
    for item in items:
        consumed = Decimal(order.cantidad_programada) * item.cantidad_por_unidad_producto
        after = obtener_stock_materia_prima(item.id_materia_prima_id)
        assert Decimal(str(before[item.id_materia_prima_id])) - Decimal(str(after)) == pytest.approx(consumed)


def test_an_order_cannot_be_confirmed_twice(seeded):
    order = pending_order()
    confirmar_produccion(order.id, seeded)
    with pytest.raises(Exception, match="ya fue confirmada"):
        confirmar_produccion(order.id, seeded)
    assert Lote.objects.filter(id_orden_produccion=order).count() == 1


def test_views_require_login(client):
    response = client.get(reverse("listar_productos"))
    assert response.status_code == 302
    assert "/accounts/login/" in response["Location"]


@pytest.mark.parametrize("url_name", ["listar_productos", "listar_sucursales", "listar_materias_primas"])
def test_list_pages_render(client_logged, url_name):
    assert client_logged.get(reverse(url_name)).status_code == 200


def test_dashboard_renders(client_logged):
    assert client_logged.get("/").status_code == 200


@pytest.mark.parametrize(
    ("url_name", "model"),
    [("eliminar_producto", Producto), ("eliminar_sucursal", Sucursal)],
)
def test_delete_requires_post(client_logged, url_name, model):
    obj = model.objects.filter(activo=True).first()
    url = reverse(url_name, args=[obj.id])

    assert client_logged.get(url).status_code == 405
    obj.refresh_from_db()
    assert obj.activo

    assert client_logged.post(url).status_code == 302
    obj.refresh_from_db()
    assert not obj.activo


def test_prediction_page_shows_backtest_error(client_logged):
    product = Producto.objects.get(nombre="Chipa Tradicional")
    response = client_logged.post(reverse("ia_dashboard"), {"producto_id": product.id, "horizonte": 7})
    assert response.status_code == 302
    page = client_logged.get(response["Location"])
    assert "MAPE" in page.content.decode()


def test_voice_endpoint_returns_structured_command(client_logged):
    response = client_logged.post(reverse("parsear_voz"), {"texto": "descontar 3 litros de leche"})
    data = response.json()
    assert data["accion"] == "egreso"
    assert data["producto"] == "Leche"
    assert data["fuente"] == "reglas"
