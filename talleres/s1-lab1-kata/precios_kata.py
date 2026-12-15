"""Kata TDD «calculadora de precios» (Sesión 1, Laboratorio 1). Punto de partida VACÍO.

Ciclo ping-pong: A escribe una prueba que falla (ROJO) -> B escribe el código
mínimo que la pasa (VERDE) -> ambos refactorizan -> se intercambian los roles.
Haga un commit por fase:  git commit -m "rojo: ..." / "verde: ..." / "refactor: ..."
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    precio: int
    cantidad: int


def calcular_total(items, cupon=None):
    raise NotImplementedError("Escriba primero la prueba de la regla 1")
