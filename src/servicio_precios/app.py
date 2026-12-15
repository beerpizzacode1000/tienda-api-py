"""Servicio de precios (lado PROVEEDOR del contrato).

Microservicio independiente con un repositorio en memoria. En el ejercicio de
ruptura del Laboratorio 2 (Sesión 2), el equipo proveedor renombra el campo
``valor`` a ``precio`` y observa cómo la verificación Pact falla.

    uvicorn servicio_precios.app:app --app-dir src --port 8001
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

# Repositorio en memoria: las funciones de «estado del proveedor» de Pact lo
# preparan antes de reproducir cada interacción del contrato.
PRECIOS: dict[str, int] = {"p1": 85_000, "p2": 45_000}

app = FastAPI(title="servicio-precios", version="1.0.0")


@app.get("/precios/{producto_id}")
def obtener_precio(producto_id: str) -> dict[str, object]:
    if producto_id not in PRECIOS:
        raise HTTPException(status_code=404, detail="Producto sin precio")
    return {
        "productoId": producto_id,
        "valor": PRECIOS[producto_id],
        "moneda": "COP",
        "vigenteDesde": "2026-11-01",  # campo extra que el consumidor NO usa
    }
