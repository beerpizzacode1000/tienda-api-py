"""Cálculo de precios de la tienda (solución de la kata TDD de la Sesión 1).

Reglas implementadas, en el orden en que se desarrollan con TDD:

1. El total de una lista vacía es 0.
2. El total es la suma de precio × cantidad de cada ítem.
3. Las compras superiores a 200.000 COP reciben 10 % de descuento.
4. El cupón «PRIMERA» da 5 %; no se acumula con el anterior: se aplica el mayor.
5. El IVA (19 %) se calcula sobre el valor después del descuento.
6. Los precios o cantidades negativos lanzan ValueError con un mensaje claro.

Se usa ``Decimal`` y no ``float`` porque el dinero exige aritmética decimal
exacta: ``0.1 + 0.2 == 0.30000000000000004`` en coma flotante binaria.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

# Constantes de negocio con nombre: evitan «números mágicos» en el código.
UMBRAL_DESCUENTO = Decimal("200000")
DESCUENTO_VOLUMEN = Decimal("0.10")
CUPONES = {"PRIMERA": Decimal("0.05")}
TASA_IVA = Decimal("0.19")


@dataclass(frozen=True)
class Item:
    """Línea de compra: precio unitario en pesos colombianos y cantidad."""

    precio: int
    cantidad: int


def _redondear(valor: Decimal) -> Decimal:
    """Redondea al peso más cercano (las fracciones de peso no circulan)."""
    return valor.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def _validar(item: Item) -> None:
    """Regla 6: rechaza datos imposibles con un mensaje que nombra el campo."""
    if item.precio < 0:
        raise ValueError(f"El precio no puede ser negativo: {item.precio}")
    if item.cantidad < 0:
        raise ValueError(f"La cantidad no puede ser negativa: {item.cantidad}")


def calcular_subtotal(items: Iterable[Item]) -> Decimal:
    """Reglas 1, 2 y 6: suma de precio × cantidad, validando cada ítem."""
    subtotal = Decimal("0")
    for item in items:
        _validar(item)
        subtotal += Decimal(item.precio) * item.cantidad
    return subtotal


def tasa_descuento(subtotal: Decimal, cupon: str | None = None) -> Decimal:
    """Reglas 3 y 4: devuelve la mayor tasa de descuento aplicable."""
    por_volumen = DESCUENTO_VOLUMEN if subtotal > UMBRAL_DESCUENTO else Decimal("0")
    por_cupon = CUPONES.get((cupon or "").upper(), Decimal("0"))
    return max(por_volumen, por_cupon)  # no se acumulan: gana el mayor


def calcular_total(items: Iterable[Item], cupon: str | None = None) -> Decimal:
    """Total con descuento, antes de impuestos.

    >>> calcular_total([Item(precio=150_000, cantidad=2)])
    Decimal('270000')
    """
    subtotal = calcular_subtotal(items)
    return _redondear(subtotal * (1 - tasa_descuento(subtotal, cupon)))


def calcular_total_con_iva(items: Iterable[Item], cupon: str | None = None) -> Decimal:
    """Regla 5: el IVA se aplica sobre el valor ya descontado.

    >>> calcular_total_con_iva([Item(precio=150_000, cantidad=2)])
    Decimal('321300')
    """
    base = calcular_total(items, cupon)
    return _redondear(base * (1 + TASA_IVA))
