"""Pruebas E2E con Playwright para Python (Laboratorio 3, Sesión 2).

Requisitos: la app en ejecución (``docker compose up``) y los navegadores de
Playwright (``playwright install chromium``). Ejecución:

    pytest -m e2e --base-url http://localhost:8000
    pytest -m e2e --base-url http://localhost:8000 --tracing on   # visor de trazas

Buenas prácticas aplicadas:
- Selectores accesibles (get_by_label, get_by_role) y data-testid, nunca clases CSS.
- Sin time.sleep(): ``expect`` reintenta automáticamente hasta 5 s.
- Datos propios: cada prueba registra su usuario con un correo único.
"""

import re
import uuid

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e


def correo_unico() -> str:
    """uuid4 evita colisiones aun con ejecuciones en paralelo (mejor que la hora)."""
    return f"user_{uuid.uuid4().hex[:10]}@correo.test"


def registrar(page: Page) -> None:
    page.goto("/registro")
    page.get_by_label("Nombre").fill("Ana Prueba")
    page.get_by_label("Correo").fill(correo_unico())
    page.get_by_label("Contraseña").fill("Clave-Segura-123")
    page.get_by_role("button", name="Crear cuenta").click()


def test_un_usuario_nuevo_se_registra_y_compra(page: Page):
    registrar(page)
    expect(page.get_by_text("Bienvenido")).to_be_visible()

    page.get_by_role("link", name="Teclado mecánico").click()
    page.get_by_role("button", name="Agregar al carrito").click()
    page.get_by_role("button", name="Pagar").click()

    expect(page.get_by_test_id("confirmacion")).to_contain_text("Pedido confirmado")


def test_sin_sesion_al_pagar_se_redirige_al_inicio_de_sesion(page: Page):
    page.goto("/producto/p2")
    page.get_by_role("button", name="Agregar al carrito").click()
    page.get_by_role("button", name="Pagar").click()

    expect(page).to_have_url(re.compile(r"/ingresar\?siguiente=/carrito$"))
    expect(page.get_by_role("heading", name="Iniciar sesión")).to_be_visible()
