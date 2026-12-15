"""Utilidades mínimas de autenticación, solo con la biblioteca estándar.

Fines didácticos: en producción se usaría un estándar como JWT (PyJWT) y
``argon2``/``bcrypt`` para las claves. Aquí interesa que la API tenga 401 y 403
reales que las pruebas de integración puedan verificar.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets

# La clave se lee del entorno; el valor por defecto solo sirve en desarrollo.
# (El caso de rescate de la Sesión 3 incluye un secreto «quemado» en el código.)
CLAVE_FIRMA = os.environ.get("TIENDA_CLAVE_FIRMA", "solo-para-desarrollo").encode()
ITERACIONES = 100_000


def hash_clave(clave: str, sal: str | None = None) -> str:
    """Deriva un hash PBKDF2-SHA256 con sal aleatoria: ``sal$hash``."""
    sal = sal or secrets.token_hex(8)
    derivada = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal.encode(), ITERACIONES)
    return f"{sal}${derivada.hex()}"


def verificar_clave(clave: str, almacenada: str) -> bool:
    sal, _ = almacenada.split("$", 1)
    # compare_digest evita ataques de temporización al comparar.
    return hmac.compare_digest(hash_clave(clave, sal), almacenada)


def emitir_token(cliente_id: int) -> str:
    """Token = ``id.firma``, con firma HMAC-SHA256 del id."""
    firma = hmac.new(CLAVE_FIRMA, str(cliente_id).encode(), hashlib.sha256).hexdigest()
    return f"{cliente_id}.{firma}"


def leer_token(token: str) -> int | None:
    """Devuelve el id del cliente si la firma es válida; ``None`` si no."""
    try:
        id_texto, firma = token.split(".", 1)
        esperado = emitir_token(int(id_texto)).split(".", 1)[1]
    except ValueError:
        return None
    return int(id_texto) if hmac.compare_digest(firma, esperado) else None
