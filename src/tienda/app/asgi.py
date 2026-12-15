"""Punto de entrada ASGI para uvicorn y Docker Compose.

uvicorn tienda.app.asgi:app --app-dir src
"""

from tienda.app.main import app_desde_entorno

app = app_desde_entorno()
