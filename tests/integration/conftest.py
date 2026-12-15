"""Infraestructura de las pruebas de integración (Laboratorio 1, Sesión 2).

- Un PostgreSQL 16 REAL en Docker por sesión de pytest (Testcontainers).
- La app FastAPI real, construida con ese motor, servida por TestClient.
- Aislamiento: antes de cada prueba se vacían las tablas y se siembra el catálogo.
- Constructores de datos («builders»): cada prueba crea lo que necesita.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session
from testcontainers.community.postgres import PostgresContainer

from tienda.app.main import crear_app, sembrar_catalogo
from tienda.app.modelos import Cliente
from tienda.app.seguridad import emitir_token, hash_clave

pytestmark = pytest.mark.integration


@pytest.fixture(scope="session")
def motor() -> Iterator[Engine]:
    """Arranca el contenedor una sola vez por ejecución (≈ 2-5 s) y lo destruye al final."""
    with PostgresContainer("postgres:16-alpine", driver="psycopg") as pg:
        engine = create_engine(pg.get_connection_url())
        yield engine
        engine.dispose()


@pytest.fixture(scope="session")
def app(motor: Engine):
    return crear_app(motor)


@pytest.fixture(autouse=True)
def base_limpia(motor: Engine) -> None:
    """Aislamiento entre pruebas: ninguna depende de datos dejados por otra."""
    with motor.begin() as conexion:
        conexion.execute(text("TRUNCATE pedidos, clientes, productos RESTART IDENTITY CASCADE"))
    with Session(motor) as sesion:
        sembrar_catalogo(sesion)


@pytest.fixture
def api(app) -> TestClient:
    return TestClient(app)


_secuencia = itertools.count(1)


@pytest.fixture
def un_cliente(motor: Engine) -> Callable[..., tuple[int, str]]:
    """Builder: crea un cliente directamente en la base y devuelve (id, token).

    Los valores por defecto son válidos; la prueba solo especifica lo relevante:
    ``un_cliente(rol="admin")``.
    """

    def crear(correo: str | None = None, rol: str = "cliente") -> tuple[int, str]:
        correo = correo or f"cliente{next(_secuencia)}@correo.test"
        with Session(motor) as sesion:
            cliente = Cliente(
                correo=correo,
                nombre="Cliente de prueba",
                clave_hash=hash_clave("Clave-Segura-123"),
                rol=rol,
            )
            sesion.add(cliente)
            sesion.commit()
            return cliente.id, emitir_token(cliente.id)

    return crear


def auth(token: str) -> dict[str, str]:
    """Cabecera Authorization lista para usar."""
    return {"Authorization": f"Bearer {token}"}
