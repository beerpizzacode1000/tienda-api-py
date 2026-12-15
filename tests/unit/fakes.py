"""Fakes en memoria: implementaciones simplificadas pero FUNCIONALES de los puertos.

A diferencia de un mock, un fake tiene comportamiento real (guarda, cuenta,
descuenta). Las pruebas que lo usan verifican el estado final, no las llamadas,
y por eso sobreviven a refactorizaciones internas.
"""

from __future__ import annotations

from datetime import UTC, datetime

from tienda.pedidos.servicio import PagoRechazado, Pedido


class InventarioEnMemoria:
    def __init__(self, stock: dict[str, int]) -> None:
        self.stock = dict(stock)

    def disponible(self, producto_id: str) -> int:
        return self.stock.get(producto_id, 0)

    def reservar(self, producto_id: str, cantidad: int) -> None:
        self.stock[producto_id] -= cantidad


class CatalogoFijo:
    def __init__(self, precios: dict[str, int]) -> None:
        self.precios = precios

    def precio(self, producto_id: str) -> int:
        return self.precios[producto_id]


class PasarelaFalsa:
    """Aprueba todo salvo que se configure ``rechazar=True``; registra los cobros."""

    def __init__(self, rechazar: bool = False) -> None:
        self.rechazar = rechazar
        self.cobros: list[tuple[int, int]] = []

    def cobrar(self, cliente_id: int, monto: int) -> str:
        if self.rechazar:
            raise PagoRechazado("Fondos insuficientes")
        self.cobros.append((cliente_id, monto))
        return f"tx-{len(self.cobros)}"


class BuzonEnMemoria:
    def __init__(self) -> None:
        self.enviados: list[tuple[int, int]] = []

    def enviar_confirmacion(self, cliente_id: int, pedido_id: int) -> None:
        self.enviados.append((cliente_id, pedido_id))


class ClientesEnMemoria:
    def __init__(self, ids: set[int]) -> None:
        self.ids = ids

    def existe(self, cliente_id: int) -> bool:
        return cliente_id in self.ids


class PedidosEnMemoria:
    def __init__(self) -> None:
        self.guardados: list[Pedido] = []

    def guardar(self, pedido: Pedido) -> Pedido:
        pedido.id = len(self.guardados) + 1
        self.guardados.append(pedido)
        return pedido


class RelojFijo:
    """Reloj inyectable: congela el tiempo para que las pruebas sean repetibles."""

    def __init__(self, instante: datetime | None = None) -> None:
        self.instante = instante or datetime(2026, 11, 2, 10, 0, tzinfo=UTC)

    def ahora(self) -> datetime:
        return self.instante
