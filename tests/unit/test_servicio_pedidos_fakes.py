"""La misma lógica probada SIN mocks, solo con fakes (paso 4 del Laboratorio 2).

Compárese con ``test_servicio_pedidos_mocks.py``: aquí se verifica el ESTADO
resultante (stock, cobros, buzón) y no la secuencia de llamadas. Si mañana el
servicio agrupa las consultas de otra forma, estas pruebas siguen en verde.
"""

import pytest

from tests.unit.fakes import (
    BuzonEnMemoria,
    CatalogoFijo,
    ClientesEnMemoria,
    InventarioEnMemoria,
    PasarelaFalsa,
    PedidosEnMemoria,
    RelojFijo,
)
from tienda.pedidos.servicio import ServicioPedidos, StockInsuficiente


@pytest.fixture
def entorno():
    """Mundo en memoria con un cliente (7) y 5 teclados (p1) a 85.000."""
    return {
        "clientes": ClientesEnMemoria({7}),
        "inventario": InventarioEnMemoria({"p1": 5}),
        "precios": CatalogoFijo({"p1": 85_000}),
        "pasarela": PasarelaFalsa(),
        "notificador": BuzonEnMemoria(),
        "pedidos": PedidosEnMemoria(),
        "reloj": RelojFijo(),
    }


def test_crear_pedido_descuenta_stock_cobra_y_deja_correo(entorno):
    pedido = ServicioPedidos(**entorno).crear(7, "p1", 3)

    assert entorno["inventario"].stock["p1"] == 2
    # 3 × 85.000 = 255.000 > 200.000, así que aplica 10 %: 229.500
    assert entorno["pasarela"].cobros == [(7, 229_500)]
    assert entorno["notificador"].enviados == [(7, pedido.id)]
    assert pedido.creado_en == entorno["reloj"].instante


def test_sin_stock_suficiente_el_mundo_no_cambia(entorno):
    with pytest.raises(StockInsuficiente):
        ServicioPedidos(**entorno).crear(7, "p1", 6)

    assert entorno["inventario"].stock["p1"] == 5
    assert entorno["pasarela"].cobros == []
