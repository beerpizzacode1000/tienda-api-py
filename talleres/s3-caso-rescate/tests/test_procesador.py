"""Prueba heredada ROTA: importa una función que ya no existe."""

from pagos.procesador import calcular_comision  # noqa: F401  (ImportError)


def test_comision():
    assert calcular_comision(100) == 3
