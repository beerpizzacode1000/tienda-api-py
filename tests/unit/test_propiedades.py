"""Pruebas basadas en propiedades con Hypothesis (extensión propia de la versión Python).

En lugar de elegir ejemplos a mano, se enuncian PROPIEDADES que deben cumplirse
para cualquier entrada válida; Hypothesis genera cientos de casos y, si uno
falla, lo reduce al contraejemplo mínimo.
"""

from hypothesis import given
from hypothesis import strategies as st

from tienda.precios import Item, calcular_subtotal, calcular_total, calcular_total_con_iva

# Estrategia: listas de hasta 20 ítems con precio y cantidad no negativos.
items_validos = st.lists(
    st.builds(Item, precio=st.integers(0, 5_000_000), cantidad=st.integers(0, 100)),
    max_size=20,
)


@given(items_validos)
def test_el_descuento_nunca_supera_el_subtotal(items):
    total = calcular_total(items)
    assert 0 <= total <= calcular_subtotal(items)


@given(items_validos)
def test_el_orden_de_los_items_no_cambia_el_total(items):
    assert calcular_total(items) == calcular_total(list(reversed(items)))


@given(items_validos, st.sampled_from([None, "PRIMERA"]))
def test_el_iva_siempre_aumenta_o_mantiene_el_total(items, cupon):
    assert calcular_total_con_iva(items, cupon) >= calcular_total(items, cupon)
