"""Prueba de contrato del CONSUMIDOR (equipo «pedidos»), Laboratorio 2, Sesión 2.

El consumidor declara qué petición hará y qué FORMA de respuesta necesita.
Pact levanta un servidor simulado que responde según esa declaración, se
ejecuta el cliente real contra él y, si todo cuadra, se escribe el contrato
``pacts/pedidos-precios.json`` que se entrega al proveedor.
"""

from pathlib import Path

import pytest
from pact import Pact, match

from tienda.clientes.precios import ClientePrecios, PrecioNoEncontrado

pytestmark = pytest.mark.contract

CARPETA_PACTS = Path(__file__).resolve().parents[2] / "pacts"


@pytest.fixture(scope="module", autouse=True)
def contrato_limpio():
    """Borra el contrato anterior una vez por módulo para regenerarlo desde cero."""
    (CARPETA_PACTS / "pedidos-precios.json").unlink(missing_ok=True)


@pytest.fixture
def pact():
    # Un objeto Pact por prueba: tras arrancar su servidor simulado ya no admite
    # nuevas interacciones. write_file(overwrite=False) FUSIONA cada interacción
    # en el mismo archivo de contrato.
    contrato = Pact("pedidos", "precios").with_specification("V4")
    yield contrato
    contrato.write_file(CARPETA_PACTS, overwrite=False)


def test_consulta_de_precio_de_un_producto_existente(pact):
    (
        pact.upon_receiving("una consulta de precio")
        .given("el producto p1 existe")
        .with_request("GET", "/precios/p1")
        .will_respond_with(200)
        .with_body(
            {
                "productoId": match.str("p1"),
                "valor": match.int(85_000),  # forma (entero), no valor exacto
                "moneda": "COP",  # valor exacto: el consumidor depende de él
            },
            content_type="application/json",
        )
    )

    with pact.serve() as servidor:
        precio = ClientePrecios(str(servidor.url)).obtener("p1")

    assert precio.moneda == "COP"
    assert isinstance(precio.valor, int)


def test_consulta_de_precio_de_un_producto_inexistente(pact):
    (
        pact.upon_receiving("una consulta de precio inexistente")
        .given("el producto p999 no existe")
        .with_request("GET", "/precios/p999")
        .will_respond_with(404)
    )

    with pact.serve() as servidor, pytest.raises(PrecioNoEncontrado):
        ClientePrecios(str(servidor.url)).obtener("p999")
