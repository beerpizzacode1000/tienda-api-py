"""Carrito de compras: VERSIÓN CORREGIDA (solo para el docente)."""

from dataclasses import dataclass, field

ENVIO_GRATIS_DESDE = 150_000
COSTO_ENVIO = 12_000


@dataclass
class Carrito:
    lineas: dict[str, tuple[int, int]] = field(default_factory=dict)  # id -> (precio, cantidad)

    def agregar(self, producto_id: str, precio: int, cantidad: int = 1) -> None:
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser positiva")
        _, actual = self.lineas.get(producto_id, (precio, 0))
        self.lineas[producto_id] = (precio, actual + cantidad)

    def quitar(self, producto_id: str) -> None:
        self.lineas.pop(producto_id, None)

    def unidades(self) -> int:
        return sum(cantidad for _, cantidad in self.lineas.values())

    def subtotal(self) -> int:
        return sum(precio * cantidad for precio, cantidad in self.lineas.values())

    def envio(self) -> int:
        if not self.lineas:
            return 0
        return 0 if self.subtotal() >= ENVIO_GRATIS_DESDE else COSTO_ENVIO

    def total(self) -> int:
        return self.subtotal() + self.envio()
