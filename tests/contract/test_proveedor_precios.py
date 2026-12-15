"""Verificación del contrato por el PROVEEDOR (equipo «precios»), Laboratorio 2, Sesión 2.

El proveedor levanta su API REAL (uvicorn en un hilo), Pact reproduce cada
interacción del contrato contra ella y compara las respuestas. Los «estados del
proveedor» preparan los datos que cada interacción supone («el producto p1 existe»).

Ejercicio de ruptura: renombre ``valor`` a ``precio`` en servicio_precios/app.py
y ejecute ``pytest -m contract``: esta prueba debe fallar señalando el campo.
"""

import socket
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
import uvicorn
from pact import Verifier

from servicio_precios import app as servicio

pytestmark = pytest.mark.contract

CONTRATO = Path(__file__).resolve().parents[2] / "pacts" / "pedidos-precios.json"


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="module")
def url_proveedor() -> Iterator[str]:
    """Arranca el servicio de precios real en un puerto libre y lo detiene al final."""
    puerto = _puerto_libre()
    servidor = uvicorn.Server(uvicorn.Config(servicio.app, port=puerto, log_level="warning"))
    hilo = threading.Thread(target=servidor.run, daemon=True)
    hilo.start()
    while not servidor.started:  # espera activa breve hasta que acepte conexiones
        time.sleep(0.05)
    yield f"http://127.0.0.1:{puerto}"
    servidor.should_exit = True
    hilo.join()


# Estados del proveedor: cada función deja el repositorio como el contrato supone.
def producto_p1_existe(**_: object) -> None:
    servicio.PRECIOS["p1"] = 85_000


def producto_p999_no_existe(**_: object) -> None:
    servicio.PRECIOS.pop("p999", None)


@pytest.mark.skipif(not CONTRATO.exists(), reason="Ejecute primero la prueba del consumidor")
def test_el_proveedor_cumple_el_contrato_de_pedidos(url_proveedor):
    verificador = (
        Verifier("precios", host="127.0.0.1")
        .add_transport(url=url_proveedor)
        .add_source(CONTRATO)
        .state_handler(
            {
                "el producto p1 existe": producto_p1_existe,
                "el producto p999 no existe": producto_p999_no_existe,
            },
            teardown=False,
        )
    )

    verificador.verify()  # lanza una excepción con el detalle si algo no cumple
