"""Prueba de carga con Locust (Laboratorio 2, Sesión 3): equivalente Python de k6.

Ejecución sin interfaz, con escalones y umbrales de aceptación:

    locust -f carga/locustfile.py --headless -H http://localhost:8000 \
           -u 200 -r 20 -t 3m --csv resultados/carga_200

Para el laboratorio se repite con -u 50, 100, 200 y 400 y se anotan, por
escalón: p95, tasa de errores y peticiones por segundo (RPS).
"""

import random
import uuid

from locust import HttpUser, between, events, task
from locust.env import Environment

# Umbrales de aceptación (los «thresholds» de k6).
P95_MAXIMO_MS = 400
TASA_ERROR_MAXIMA = 0.01


class Comprador(HttpUser):
    """Usuario virtual: navega el catálogo con frecuencia y compra de vez en cuando."""

    wait_time = between(1, 2)  # pausa «humana» entre acciones (el sleep(1) de k6)

    def on_start(self) -> None:
        """Cada usuario virtual crea su propia cuenta: datos propios, sin colisiones."""
        correo = f"carga_{uuid.uuid4().hex[:12]}@correo.test"
        clave = "Clave-Segura-123"
        self.client.post("/clientes", json={"correo": correo, "nombre": "VU", "clave": clave})
        token = self.client.post("/auth/token", json={"correo": correo, "clave": clave}).json()
        self.client.headers["Authorization"] = f"Bearer {token['token']}"

    @task(5)  # peso 5: la consulta más frecuente
    def ver_perifericos(self) -> None:
        with self.client.get("/productos?categoria=perifericos", catch_response=True) as r:
            if r.status_code != 200:
                r.failure(f"estado {r.status_code}")

    @task(1)
    def comprar(self) -> None:
        producto = random.choice(["p1", "p2"])
        self.client.post(
            "/pedidos", name="/pedidos", json={"items": [{"producto_id": producto, "cantidad": 1}]}
        )


@events.quitting.add_listener
def aplicar_umbrales(environment: Environment, **_: object) -> None:
    """Al terminar, falla el proceso (código 1) si no se cumplen los umbrales.

    Así la prueba de carga puede ser un paso de CI que bloquea la integración.
    """
    totales = environment.stats.total
    p95 = totales.get_response_time_percentile(0.95)
    print(
        f"\nResumen: p95={p95:.0f} ms | errores={totales.fail_ratio:.2%} "
        f"| RPS={totales.total_rps:.1f}"
    )
    if p95 > P95_MAXIMO_MS or totales.fail_ratio > TASA_ERROR_MAXIMA:
        print("UMBRALES NO CUMPLIDOS")
        environment.process_exit_code = 1
    else:
        print("Umbrales cumplidos")
