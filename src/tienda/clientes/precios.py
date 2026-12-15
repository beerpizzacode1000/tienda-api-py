"""Cliente HTTP del servicio de precios (lado CONSUMIDOR del contrato).

El servicio de pedidos solo necesita tres campos de la respuesta de precios:
``productoId``, ``valor`` y ``moneda``. El contrato Pact documenta exactamente
eso, y nada más, para no acoplarse a campos que no usa.
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx


class PrecioNoEncontrado(Exception):
    """El servicio de precios respondió 404 para el producto."""


@dataclass(frozen=True)
class Precio:
    producto_id: str
    valor: int
    moneda: str


class ClientePrecios:
    def __init__(self, url_base: str, timeout: float = 2.0) -> None:
        self._http = httpx.Client(base_url=url_base, timeout=timeout)

    def obtener(self, producto_id: str) -> Precio:
        respuesta = self._http.get(f"/precios/{producto_id}")
        if respuesta.status_code == httpx.codes.NOT_FOUND:
            raise PrecioNoEncontrado(producto_id)
        respuesta.raise_for_status()
        datos = respuesta.json()
        return Precio(producto_id=datos["productoId"], valor=datos["valor"], moneda=datos["moneda"])
