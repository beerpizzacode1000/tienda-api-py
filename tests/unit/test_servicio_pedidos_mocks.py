"""Pruebas de ServicioPedidos con dobles de ``unittest.mock`` (Laboratorio 2, Sesión 1).

Convención didáctica en los comentarios:
- STUB: solo devuelve datos para que la prueba sea determinista.
- MOCK: además se VERIFICA cómo fue llamado (efectos externos: cobrar, notificar).
- SPY : envuelve un objeto real y registra su uso (``Mock(wraps=...)``).
"""

from unittest.mock import Mock, create_autospec

import pytest

from tests.unit.fakes import PedidosEnMemoria, RelojFijo
from tienda.pedidos.servicio import (
    ClienteInexistente,
    Notificador,
    PagoRechazado,
    PasarelaPago,
    ServicioPedidos,
    StockInsuficiente,
)


@pytest.fixture
def dobles():
    """Fixture: construye un juego de dobles «felices» que cada prueba ajusta."""
    return {
        "clientes": Mock(**{"existe.return_value": True}),  # stub
        "inventario": Mock(**{"disponible.return_value": 10}),  # stub
        "precios": Mock(**{"precio.return_value": 85_000}),  # stub
        # create_autospec respeta la firma del Protocol: si el código llama
        # cobrar() con argumentos incorrectos, la prueba falla. Es más seguro que Mock().
        "pasarela": create_autospec(
            PasarelaPago, instance=True, **{"cobrar.return_value": "tx-1"}
        ),  # mock
        "notificador": create_autospec(Notificador, instance=True),  # mock
        "pedidos": PedidosEnMemoria(),  # fake
        "reloj": RelojFijo(),  # fake
    }


@pytest.fixture
def servicio(dobles):
    return ServicioPedidos(**dobles)


def test_camino_feliz_cobra_el_total_y_notifica_una_vez(servicio, dobles):
    pedido = servicio.crear(cliente_id=7, producto_id="p1", cantidad=2)

    assert pedido.total == 170_000
    assert pedido.notificado is True
    dobles["pasarela"].cobrar.assert_called_once_with(7, 170_000)
    dobles["notificador"].enviar_confirmacion.assert_called_once_with(7, pedido.id)


def test_no_cobra_si_el_stock_es_insuficiente(servicio, dobles):
    dobles["inventario"].disponible.return_value = 0  # stub reconfigurado

    with pytest.raises(StockInsuficiente):
        servicio.crear(cliente_id=7, producto_id="p1", cantidad=3)

    dobles["pasarela"].cobrar.assert_not_called()  # verificación clave


def test_pago_rechazado_no_reserva_ni_guarda(servicio, dobles):
    dobles["pasarela"].cobrar.side_effect = PagoRechazado("Fondos insuficientes")

    with pytest.raises(PagoRechazado):
        servicio.crear(cliente_id=7, producto_id="p1", cantidad=1)

    dobles["inventario"].reservar.assert_not_called()
    assert dobles["pedidos"].guardados == []


def test_cliente_inexistente_se_rechaza_sin_consultar_inventario(servicio, dobles):
    dobles["clientes"].existe.return_value = False

    with pytest.raises(ClienteInexistente):
        servicio.crear(cliente_id=99, producto_id="p1", cantidad=1)

    dobles["inventario"].disponible.assert_not_called()


def test_fallo_del_notificador_no_impide_crear_el_pedido(servicio, dobles, caplog):
    dobles["notificador"].enviar_confirmacion.side_effect = ConnectionError("SMTP caído")

    pedido = servicio.crear(cliente_id=7, producto_id="p1", cantidad=1)

    assert pedido.id is not None  # el pedido existe
    assert pedido.notificado is False  # y queda marcado para reintento
    assert "No se pudo notificar" in caplog.text


@pytest.mark.parametrize("cantidad", [0, -1])
def test_cantidad_no_positiva_se_rechaza(servicio, cantidad):
    with pytest.raises(ValueError, match="mayor que cero"):
        servicio.crear(cliente_id=7, producto_id="p1", cantidad=cantidad)


def test_spy_registra_las_consultas_al_reloj(dobles):
    # SPY: Mock(wraps=objeto_real) delega en el reloj real y además cuenta llamadas.
    espia = Mock(wraps=dobles["reloj"])
    dobles["reloj"] = espia

    ServicioPedidos(**dobles).crear(cliente_id=7, producto_id="p1", cantidad=1)

    assert espia.ahora.call_count == 1
