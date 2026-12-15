"""Primera prueba de la kata: ejecútela y obsérvela FALLAR antes de escribir código.

    pytest talleres/s1-lab1-kata -v
"""

from precios_kata import calcular_total


def test_el_total_de_una_lista_vacia_es_cero():
    assert calcular_total([]) == 0
