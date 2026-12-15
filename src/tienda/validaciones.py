"""Funciones auxiliares usadas en los ejercicios de práctica de la Sesión 1."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta, timezone
from typing import Protocol

# Patrón deliberadamente simple: una parte local sin espacios, una arroba y un
# dominio con al menos un punto. RFC 5322 es mucho más permisivo; para una
# tienda basta con rechazar los errores de digitación más frecuentes.
_PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
LONGITUD_MAXIMA_CORREO = 254  # límite práctico de RFC 5321
ZONA_COLOMBIA = timezone(timedelta(hours=-5), "COT")


def es_correo_valido(texto: str) -> bool:
    """Devuelve True si ``texto`` parece una dirección de correo utilizable."""
    if not texto or len(texto) > LONGITUD_MAXIMA_CORREO:
        return False
    return bool(_PATRON_CORREO.match(texto))


class Reloj(Protocol):
    def ahora(self) -> datetime: ...


class RelojSistema:
    """Implementación de producción: consulta la hora real en UTC."""

    def ahora(self) -> datetime:
        return datetime.now(UTC)


def es_horario_de_despacho(reloj: Reloj) -> bool:
    """Los despachos salen de lunes a viernes entre las 8:00 y las 17:59 (UTC-5).

    Recibir el reloj como parámetro, en lugar de llamar a ``datetime.now()``
    dentro de la función, es lo que la hace probable de forma determinista.
    """
    ahora_local = reloj.ahora().astimezone(ZONA_COLOMBIA)
    return ahora_local.weekday() < 5 and 8 <= ahora_local.hour < 18  # 0 = lunes
