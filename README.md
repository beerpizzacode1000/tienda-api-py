# tienda-api-py · Repositorio base del Módulo 5

Repositorio de trabajo del módulo **Testing Automatizado y Calidad de Software**
(Diplomado en Desarrollo de Software Avanzado). Todo el código es Python 3.12.

| Componente | Ruta | Sesión |
| --- | --- | --- |
| Lógica de precios (kata TDD) | `src/tienda/precios.py` | 1 |
| Servicio de pedidos con puertos inyectables | `src/tienda/pedidos/servicio.py` | 1 |
| API REST FastAPI + PostgreSQL y front mínimo | `src/tienda/app/` | 2, 3 |
| Cliente del servicio de precios (consumidor) | `src/tienda/clientes/precios.py` | 2 |
| Servicio de precios (proveedor) | `src/servicio_precios/app.py` | 2 |
| Pruebas unitarias, integración, contrato y E2E | `tests/` | 1, 2 |
| Prueba de carga (Locust) | `carga/locustfile.py` | 3 |
| Pipeline de CI | `.github/workflows/ci.yml` | 3 |
| Material de laboratorio (puntos de partida) | `talleres/` | 1-3 |
| Soluciones del docente | `docente/` | 1 |

## Instalación

Guía completa paso a paso para estudiantes (Windows, macOS y Linux): [docs/GUIA_DESPLIEGUE.md](docs/GUIA_DESPLIEGUE.md).

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
playwright install chromium                           # solo para E2E
```

Requiere Docker Desktop (Testcontainers, Docker Compose).

## Comandos por sesión

```bash
# Sesión 1: unitarias, cobertura de ramas y mutación
pytest tests/unit --cov=tienda.precios --cov=tienda.pedidos --cov=tienda.validaciones --cov-report=html
mutmut run && mutmut results
pytest talleres/s1-minireto -v                        # mini-reto: 7 pruebas en rojo

# Sesión 2: integración (Docker), contrato y E2E
pytest -m integration
pytest tests/contract/test_consumidor_precios.py      # genera pacts/pedidos-precios.json
pytest tests/contract/test_proveedor_precios.py       # verifica el contrato
docker compose up -d --build --wait
pytest -m e2e --base-url http://localhost:8000 --tracing on

# Sesión 3: calidad estática, carga y seguridad
ruff check . && ruff format --check . && mypy
locust -f carga/locustfile.py --headless -H http://localhost:8000 -u 100 -r 20 -t 2m
pip-audit && bandit -r src -ll
```

## Resultados de referencia (verificados el 14/12/2026)

- 41 pruebas unitarias en verde; cobertura de ramas de la lógica de negocio: 99 %.
- Mutación sobre `precios.py`: 54 de 59 mutantes eliminados (91,5 %); los 5
  sobrevivientes señalan casos de redondeo y del IVA con cupón aún sin probar.
- 8 pruebas de integración contra PostgreSQL 16 en contenedor (≈ 5 s).
- Contrato pedidos-precios verificado; al renombrar `valor` a `precio` el
  proveedor falla con «Actual map is missing the following keys: valor».
- 2 flujos E2E en Chromium headless (Playwright 1.66).
- Ruff, mypy (modo estricto) y Bandit sin hallazgos en `src/`.
