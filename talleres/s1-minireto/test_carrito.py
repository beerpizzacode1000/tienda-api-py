"""Ocho pruebas que fallan contra carrito.py: son la guía de depuración del mini-reto."""

import pytest

from carrito import COSTO_ENVIO, Carrito


@pytest.fixture
def carrito():
    return Carrito()


def test_agregar_dos_veces_el_mismo_producto_acumula_la_cantidad(carrito):
    carrito.agregar("p1", 10_000, 2)
    carrito.agregar("p1", 10_000, 3)
    assert carrito.lineas["p1"] == (10_000, 5)


def test_agregar_cantidad_cero_lanza_error(carrito):
    with pytest.raises(ValueError, match="positiva"):
        carrito.agregar("p1", 10_000, 0)


def test_unidades_cuenta_las_cantidades_y_no_las_lineas(carrito):
    carrito.agregar("p1", 10_000, 3)
    carrito.agregar("p2", 5_000, 2)
    assert carrito.unidades() == 5


def test_quitar_un_producto_inexistente_no_falla(carrito):
    carrito.quitar("no-existe")
    assert carrito.lineas == {}


def test_un_carrito_vacio_no_paga_envio(carrito):
    assert carrito.envio() == 0


def test_el_envio_es_gratis_desde_exactamente_150_mil(carrito):
    carrito.agregar("p1", 150_000)
    assert carrito.envio() == 0


def test_bajo_el_umbral_se_cobra_el_envio(carrito):
    carrito.agregar("p1", 149_999)
    assert carrito.envio() == COSTO_ENVIO


def test_total_de_compra_acumulada_sobre_el_umbral(carrito):
    carrito.agregar("p1", 50_000, 2)
    carrito.agregar("p1", 50_000, 1)
    assert carrito.total() == 150_000
