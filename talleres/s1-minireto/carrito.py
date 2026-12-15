"""Carrito de compras del mini-reto de la Sesión 1.

Este módulo contiene CINCO errores de lógica. Use las pruebas de
test_carrito.py como guía para encontrarlos y corríjalos SIN modificar las
pruebas. Ejecute:  pytest talleres/s1-minireto -v
"""

from dataclasses import dataclass, field

ENVIO_GRATIS_DESDE = 150_000
COSTO_ENVIO = 12_000


@dataclass
class Carrito:
    lineas: dict[str, tuple[int, int]] = field(default_factory=dict)  # id -> (precio, cantidad)

    def agregar(self, producto_id: str, precio: int, cantidad: int = 1) -> None:
        if cantidad < 0:
            raise ValueError("La cantidad debe ser positiva")
        _, actual = self.lineas.get(producto_id, (precio, 0))
        self.lineas[producto_id] = (precio, cantidad)

    def quitar(self, producto_id: str) -> None:
        del self.lineas[producto_id]

    def unidades(self) -> int:
        return len(self.lineas)

    def subtotal(self) -> int:
        return sum(precio * cantidad for precio, cantidad in self.lineas.values())

    def envio(self) -> int:
        return 0 if self.subtotal() > ENVIO_GRATIS_DESDE else COSTO_ENVIO

    def total(self) -> int:
        return self.subtotal() + self.envio()
