"""Suite de la kata TDD «calculadora de precios» (Laboratorio 1, Sesión 1).

Cada prueba sigue el patrón AAA y su nombre describe el COMPORTAMIENTO esperado.
El orden de las pruebas reproduce el orden en que se escribieron durante la kata.
"""

from decimal import Decimal

import pytest

from tienda.precios import Item, calcular_total, calcular_total_con_iva


# Regla 1 ---------------------------------------------------------------------
def test_el_total_de_una_lista_vacia_es_cero():
    # Arrange
    items: list[Item] = []
    # Act
    total = calcular_total(items)
    # Assert
    assert total == 0


# Regla 2 ---------------------------------------------------------------------
def test_el_total_es_la_suma_de_precio_por_cantidad():
    items = [Item(precio=10_000, cantidad=3), Item(precio=5_000, cantidad=2)]

    assert calcular_total(items) == 40_000


# Regla 3: parametrización para recorrer los valores frontera -----------------
@pytest.mark.parametrize(
    ("subtotal", "esperado"),
    [
        (199_999, 199_999),  # justo por debajo del umbral: sin descuento
        (200_000, 200_000),  # en el umbral: «superior a» excluye el 200.000
        (200_001, 180_001),  # justo por encima: 10 % (180.000,9 se redondea)
        (300_000, 270_000),  # el ejemplo del plan del curso
    ],
    ids=["bajo-umbral", "en-umbral", "sobre-umbral", "ejemplo-plan"],
)
def test_aplica_10_por_ciento_a_compras_superiores_a_200_mil(subtotal, esperado):
    assert calcular_total([Item(precio=subtotal, cantidad=1)]) == esperado


# Regla 4 ---------------------------------------------------------------------
def test_el_cupon_primera_da_5_por_ciento_en_compras_pequenas():
    assert calcular_total([Item(100_000, 1)], cupon="PRIMERA") == 95_000


def test_el_cupon_no_se_acumula_con_el_descuento_por_volumen():
    # 10 % gana a 5 %: se aplica el mayor, no 15 %.
    assert calcular_total([Item(300_000, 1)], cupon="PRIMERA") == 270_000


def test_el_cupon_no_distingue_mayusculas():
    assert calcular_total([Item(100_000, 1)], cupon="primera") == 95_000


def test_un_cupon_desconocido_se_ignora():
    assert calcular_total([Item(100_000, 1)], cupon="FALSO") == 100_000


# Regla 5 ---------------------------------------------------------------------
def test_el_iva_se_calcula_despues_del_descuento():
    # 300.000 − 10 % = 270.000; 270.000 × 1,19 = 321.300
    assert calcular_total_con_iva([Item(150_000, 2)]) == Decimal("321300")


# Regla 6 ---------------------------------------------------------------------
def test_lanza_error_si_la_cantidad_es_negativa():
    with pytest.raises(ValueError, match="cantidad"):
        calcular_total([Item(precio=1_000, cantidad=-1)])


def test_lanza_error_si_el_precio_es_negativo():
    with pytest.raises(ValueError, match="precio"):
        calcular_total([Item(precio=-1, cantidad=1)])


def test_el_resultado_es_decimal_exacto_y_no_float():
    # Prueba de diseño: el dinero no debe representarse en coma flotante.
    assert isinstance(calcular_total([Item(1, 1)]), Decimal)
