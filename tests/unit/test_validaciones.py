"""Ejercicios de práctica 1 y 2 de la Sesión 1: casos límite y reloj inyectado."""

from datetime import UTC, datetime

import pytest

from tests.unit.fakes import RelojFijo
from tienda.validaciones import es_correo_valido, es_horario_de_despacho


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("ana@correo.co", True),
        ("ana.perez+tienda@ucc.edu.co", True),
        ("", False),  # vacío
        ("anacorreo.co", False),  # sin arroba
        ("ana@@correo.co", False),  # doble arroba
        ("ana @correo.co", False),  # con espacio
        ("ana@correo", False),  # dominio sin punto
        ("@correo.co", False),  # sin parte local
        ("ana@correo.c", False),  # TLD de una letra
        ("a" * 250 + "@x.co", False),  # demasiado largo (> 254)
    ],
)
def test_es_correo_valido(texto, esperado):
    assert es_correo_valido(texto) is esperado


# Ejercicio 2: con datetime.now() dentro de la función, el resultado dependería
# del día y la hora en que se ejecuta la suite (prueba frágil, no repetible).
# Inyectando un reloj, cada caso es determinista.
@pytest.mark.parametrize(
    ("instante_utc", "esperado"),
    [
        (datetime(2026, 11, 2, 13, 0, tzinfo=UTC), True),  # lunes 8:00 COT
        (datetime(2026, 11, 2, 12, 59, tzinfo=UTC), False),  # lunes 7:59 COT
        (datetime(2026, 11, 2, 23, 0, tzinfo=UTC), False),  # lunes 18:00 COT
        (datetime(2026, 11, 7, 15, 0, tzinfo=UTC), False),  # sábado
    ],
)
def test_horario_de_despacho_con_reloj_inyectado(instante_utc, esperado):
    assert es_horario_de_despacho(RelojFijo(instante_utc)) is esperado
