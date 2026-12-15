"""Configuración común de las pruebas de contrato."""

import os

# Pact envía telemetría anónima de uso; en el aula y en CI se desactiva.
os.environ.setdefault("PACT_DO_NOT_TRACK", "true")
