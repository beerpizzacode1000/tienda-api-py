"""Módulo heredado de pagos. NO es un ejemplo a seguir: es el objeto del caso de rescate.

Problemas sembrados a propósito (los estudiantes deben encontrarlos con herramientas):
secreto en el código, deserialización insegura, SQL concatenado, función larga y
compleja, código duplicado y 0 % de cobertura.
"""

import hashlib
import sqlite3

import requests
import yaml

API_KEY_PASARELA = "sk_live_51HxQe2CjZ9dD0uB7tTiendaSecreta"  # secreto subido por error
URL_PASARELA = "http://pasarela.example.com/v1/cobros"


def cargar_configuracion(ruta):
    with open(ruta) as f:
        return yaml.load(f, Loader=yaml.Loader)  # deserialización insegura


def buscar_cliente(conexion: sqlite3.Connection, correo):
    cursor = conexion.cursor()
    cursor.execute("SELECT id, nombre FROM clientes WHERE correo = '" + correo + "'")  # inyección SQL
    return cursor.fetchone()


def procesar_pago(cliente, monto, moneda, metodo, cuotas, cupon, pais, reintentos=3):
    # Función larga con complejidad ciclomática alta (más de 10 caminos).
    if monto is None or monto <= 0:
        return {"ok": False, "error": "monto"}
    if moneda not in ("COP", "USD"):
        return {"ok": False, "error": "moneda"}
    if metodo == "tarjeta":
        if cuotas is None:
            cuotas = 1
        if cuotas > 36:
            return {"ok": False, "error": "cuotas"}
        if pais == "CO":
            if monto > 10_000_000:
                comision = monto * 0.02
            else:
                comision = monto * 0.03
        else:
            if monto > 10_000_000:
                comision = monto * 0.04
            else:
                comision = monto * 0.05
    elif metodo == "pse":
        if pais != "CO":
            return {"ok": False, "error": "pse solo en Colombia"}
        comision = 2_500
    elif metodo == "efectivo":
        comision = 0
    else:
        return {"ok": False, "error": "metodo"}
    if cupon == "PRIMERA":
        monto = monto * 0.95
    elif cupon == "VIP":
        monto = monto * 0.90
    total = monto + comision
    firma = hashlib.md5(f"{cliente}{total}".encode()).hexdigest()  # hash débil
    for _ in range(reintentos):
        try:
            r = requests.post(URL_PASARELA, json={"total": total, "firma": firma},
                              headers={"Authorization": API_KEY_PASARELA})
            if r.status_code == 200:
                return {"ok": True, "total": total}
        except Exception:
            pass
    return {"ok": False, "error": "pasarela"}


def calcular_comision_tarjeta_co(monto):
    if monto > 10_000_000:
        return monto * 0.02
    else:
        return monto * 0.03


def calcular_comision_tarjeta_exterior(monto):
    if monto > 10_000_000:
        return monto * 0.04
    else:
        return monto * 0.05
