"""Servicio de dominio para crear pedidos (objeto de estudio del Laboratorio 2, Sesión 1).

``ServicioPedidos`` no conoce bases de datos ni APIs externas: recibe sus
dependencias por el constructor (inyección de dependencias). Cada dependencia
se describe con un ``Protocol``, de modo que en las pruebas se puede sustituir
por un stub, un mock o un fake sin tocar el código de producción.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

from tienda.precios import Item, calcular_total

log = logging.getLogger(__name__)


# --------------------------------------------------------------------------
# Errores de dominio: nombres explícitos facilitan pruebas legibles.
# --------------------------------------------------------------------------
class ErrorPedido(Exception):
    """Base de los errores de negocio del servicio de pedidos."""


class ClienteInexistente(ErrorPedido):
    """El cliente indicado no está registrado."""


class StockInsuficiente(ErrorPedido):
    """No hay unidades suficientes del producto solicitado."""


class PagoRechazado(ErrorPedido):
    """La pasarela de pagos rechazó el cobro."""


# --------------------------------------------------------------------------
# Puertos (dependencias) del servicio.
# --------------------------------------------------------------------------
class Inventario(Protocol):
    def disponible(self, producto_id: str) -> int: ...
    def reservar(self, producto_id: str, cantidad: int) -> None: ...


class CatalogoPrecios(Protocol):
    def precio(self, producto_id: str) -> int: ...


class PasarelaPago(Protocol):
    def cobrar(self, cliente_id: int, monto: int) -> str: ...


class Notificador(Protocol):
    def enviar_confirmacion(self, cliente_id: int, pedido_id: int) -> None: ...


class RepositorioClientes(Protocol):
    def existe(self, cliente_id: int) -> bool: ...


class RepositorioPedidos(Protocol):
    def guardar(self, pedido: Pedido) -> Pedido: ...


class Reloj(Protocol):
    def ahora(self) -> datetime: ...


@dataclass
class Pedido:
    """Pedido ya pagado. ``id`` lo asigna el repositorio al guardar."""

    cliente_id: int
    producto_id: str
    cantidad: int
    total: int
    transaccion: str
    creado_en: datetime
    notificado: bool = False
    estado: str = "pagado"
    id: int | None = field(default=None)


class ServicioPedidos:
    """Orquesta la creación de un pedido: valida, cobra, reserva, guarda y notifica."""

    def __init__(
        self,
        *,
        clientes: RepositorioClientes,
        inventario: Inventario,
        precios: CatalogoPrecios,
        pasarela: PasarelaPago,
        notificador: Notificador,
        pedidos: RepositorioPedidos,
        reloj: Reloj,
    ) -> None:
        self._clientes = clientes
        self._inventario = inventario
        self._precios = precios
        self._pasarela = pasarela
        self._notificador = notificador
        self._pedidos = pedidos
        self._reloj = reloj

    def crear(self, cliente_id: int, producto_id: str, cantidad: int) -> Pedido:
        # 1. Validaciones baratas primero: no se llama a nadie si la entrada es inválida.
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero")
        if not self._clientes.existe(cliente_id):
            raise ClienteInexistente(f"Cliente {cliente_id} no registrado")

        # 2. Stock: si no alcanza, NUNCA se cobra.
        if self._inventario.disponible(producto_id) < cantidad:
            raise StockInsuficiente(f"Stock insuficiente para {producto_id}")

        # 3. Precio y cobro. Si la pasarela rechaza, PagoRechazado se propaga
        #    y no se reserva ni se guarda nada.
        total = int(calcular_total([Item(self._precios.precio(producto_id), cantidad)]))
        transaccion = self._pasarela.cobrar(cliente_id, total)

        # 4. Efectos internos: reservar y persistir.
        self._inventario.reservar(producto_id, cantidad)
        pedido = self._pedidos.guardar(
            Pedido(
                cliente_id=cliente_id,
                producto_id=producto_id,
                cantidad=cantidad,
                total=total,
                transaccion=transaccion,
                creado_en=self._reloj.ahora(),
            )
        )

        # 5. Notificar es «mejor esfuerzo»: un fallo del correo no anula una venta pagada.
        try:
            self._notificador.enviar_confirmacion(cliente_id, pedido.id or 0)
            pedido.notificado = True
        except Exception:  # noqa: BLE001 - se registra y se continúa a propósito
            log.warning("No se pudo notificar el pedido %s", pedido.id, exc_info=True)
        return pedido
