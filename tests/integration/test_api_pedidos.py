"""Pruebas de integración de la API de pedidos contra PostgreSQL real.

Detectan lo que los dobles ocultan: SQL mal escrito, restricciones UNIQUE,
serialización JSON, transacciones y códigos HTTP reales.
"""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from tests.integration.conftest import auth
from tienda.app.modelos import Pedido, Producto

pytestmark = pytest.mark.integration


def test_post_pedidos_crea_el_pedido_y_lo_persiste(api, motor, un_cliente):
    _, token = un_cliente()

    r = api.post(
        "/pedidos", headers=auth(token), json={"items": [{"producto_id": "p1", "cantidad": 2}]}
    )

    assert r.status_code == 201
    assert r.json()["total"] == 170_000
    with Session(motor) as s:  # se verifica en la BASE, no solo en la respuesta
        assert s.scalar(select(func.count()).select_from(Pedido)) == 1
        assert s.get(Producto, "p1").stock == 48  # y el stock se descontó


def test_rechaza_un_pedido_sin_autenticacion(api):
    assert api.post("/pedidos", json={"items": []}).status_code == 401


def test_consultar_el_pedido_propio(api, un_cliente):
    _, token = un_cliente()
    creado = api.post(
        "/pedidos", headers=auth(token), json={"items": [{"producto_id": "p2", "cantidad": 1}]}
    ).json()

    r = api.get(f"/pedidos/{creado['id']}", headers=auth(token))

    assert r.status_code == 200
    assert r.json()["items"] == [{"producto_id": "p2", "cantidad": 1}]


def test_no_permite_consultar_el_pedido_de_otro_cliente(api, un_cliente):
    _, token_ana = un_cliente()
    _, token_luis = un_cliente()
    pedido = api.post(
        "/pedidos", headers=auth(token_ana), json={"items": [{"producto_id": "p1", "cantidad": 1}]}
    ).json()

    assert api.get(f"/pedidos/{pedido['id']}", headers=auth(token_luis)).status_code == 403


def test_solo_un_administrador_cambia_el_estado(api, un_cliente):
    _, token_cliente = un_cliente()
    _, token_admin = un_cliente(rol="admin")
    pedido = api.post(
        "/pedidos",
        headers=auth(token_cliente),
        json={"items": [{"producto_id": "p1", "cantidad": 1}]},
    ).json()
    url = f"/pedidos/{pedido['id']}/estado"

    assert (
        api.patch(url, headers=auth(token_cliente), json={"estado": "enviado"}).status_code == 403
    )
    r = api.patch(url, headers=auth(token_admin), json={"estado": "enviado"})
    assert r.status_code == 200
    assert r.json()["estado"] == "enviado"


def test_listado_paginado_de_pedidos(api, un_cliente):
    _, token = un_cliente()
    for _ in range(12):
        api.post(
            "/pedidos", headers=auth(token), json={"items": [{"producto_id": "p2", "cantidad": 1}]}
        )

    r = api.get("/pedidos?pagina=2&tamano=5", headers=auth(token))

    cuerpo = r.json()
    assert cuerpo["total"] == 12
    assert [p["id"] for p in cuerpo["items"]] == [6, 7, 8, 9, 10]


def test_correo_duplicado_devuelve_409_por_el_indice_unico(api):
    datos = {"correo": "ana@correo.test", "nombre": "Ana", "clave": "Clave-Segura-123"}

    assert api.post("/clientes", json=datos).status_code == 201
    # Mismo correo con otra capitalización: la app normaliza y PostgreSQL rechaza.
    r = api.post("/clientes", json={**datos, "correo": "ANA@correo.test"})
    assert r.status_code == 409


def test_stock_insuficiente_devuelve_409_y_no_modifica_la_base(api, motor, un_cliente):
    _, token = un_cliente()

    r = api.post(
        "/pedidos", headers=auth(token), json={"items": [{"producto_id": "p3", "cantidad": 11}]}
    )

    assert r.status_code == 409
    with Session(motor) as s:
        assert s.get(Producto, "p3").stock == 10
