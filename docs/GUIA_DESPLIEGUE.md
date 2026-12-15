# Guía de despliegue de la API tienda-api-py

Módulo 5 · Testing Automatizado y Calidad de Software. Verificada el 14/12/2026.

Al terminar esta guía tendrá en su equipo la API de pedidos en http://localhost:8000,
su base PostgreSQL y el servicio de precios, listos para los laboratorios de las tres sesiones.

```
Equipo del estudiante                Docker Compose
┌──────────────────────┐  HTTP   ┌───────────────────────┐  SQL  ┌──────────────────┐
│ Navegador / Swagger  │ ──────> │ api · puerto 8000     │ ────> │ db · PostgreSQL  │
│ pytest y Playwright  │         └───────────────────────┘       └──────────────────┘
│ Locust · curl        │  HTTP   ┌───────────────────────┐
│ (entorno .venv)      │ ──────> │ precios · puerto 8001 │
└──────────────────────┘         └───────────────────────┘
```

Hay dos formas de desplegar: la **Opción A** (recomendada) levanta los tres servicios con
Docker Compose; la **Opción B** ejecuta la API con uvicorn y deja solo PostgreSQL en Docker.
Las pruebas de integración de la Sesión 2 no usan este despliegue: crean su propio
PostgreSQL temporal con Testcontainers.

## Requisitos previos

| Herramienta | Versión mínima | Para qué se usa | Dónde obtenerla |
| --- | --- | --- | --- |
| Python | 3.12 | API, pruebas y Locust | python.org/downloads (Windows: marcar «Add python.exe to PATH») |
| Git | 2.40 | Clonar el repositorio y registrar commits | git-scm.com |
| Docker Desktop | 4.30 | PostgreSQL, Testcontainers y Docker Compose | docker.com/products/docker-desktop (Windows requiere WSL 2) |
| Editor | VS Code o PyCharm | Editar y ejecutar pruebas | code.visualstudio.com + extensión Python |

```bash
python --version        # 3.12 o superior (macOS/Linux: python3)
git --version
docker --version
docker compose version
```

Docker Desktop debe estar **abierto** antes de ejecutar cualquier comando `docker`.

## Pasos 1 a 3: obtener el repositorio y preparar Python

**Paso 1. Obtener el repositorio.** Con GitHub, haga un *fork* y clónelo:

```bash
git clone https://github.com/<su-usuario>/tienda-api-py.git
cd tienda-api-py
```

Con el ZIP, descomprímalo, abra una terminal en la carpeta `tienda-api-py` y ejecute:

```bash
git init
git add .
git commit -m "Estado inicial del repositorio base"
```

**Paso 2. Crear y activar el entorno virtual.**

```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# macOS y Linux
python3 -m venv .venv
source .venv/bin/activate
```

Debe verse `(.venv)` al inicio de la línea. Actívelo en cada terminal nueva. Si PowerShell
lo bloquea: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

**Paso 3. Instalar dependencias y navegador de pruebas.**

```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
playwright install chromium
pytest tests/unit -q          # salida esperada: 41 passed
```

## Opción A (recomendada): Docker Compose

**Paso 4A.** `docker compose up -d --build --wait` (la primera vez tarda de 2 a 5 minutos).

**Paso 5A.** `docker compose ps` debe mostrar:

```text
SERVICE   STATUS                    PORTS
api       Up 3 seconds (healthy)    0.0.0.0:8000->8000/tcp
db        Up 11 seconds (healthy)   5432/tcp
precios   Up 11 seconds             0.0.0.0:8001->8001/tcp
```

| Servicio | Dirección | Contenido |
| --- | --- | --- |
| api | http://localhost:8000 | API de pedidos y front de la tienda |
| api | http://localhost:8000/docs | Swagger UI |
| precios | http://localhost:8001/precios/p1 | Servicio de precios |
| db | solo dentro de Docker | PostgreSQL 16, usuario y clave `tienda` |

Productos sembrados: `p1` Teclado mecánico (85.000), `p2` Mouse inalámbrico (45.000),
`p3` Monitor 24 pulgadas (620.000).

```bash
docker compose logs -f api      # registros de la API
docker compose stop             # detener sin borrar datos
docker compose start            # reanudar
docker compose down -v          # borrar contenedores y datos
```

## Opción B: uvicorn local y PostgreSQL en contenedor

Si la Opción A está activa, ejecute antes `docker compose stop`.

```bash
docker run --name tienda-db -e POSTGRES_USER=tienda -e POSTGRES_PASSWORD=tienda -e POSTGRES_DB=tienda -p 5432:5432 -d postgres:16-alpine
```

```bash
# Windows (PowerShell)
$env:DATABASE_URL = "postgresql+psycopg://tienda:tienda@localhost:5432/tienda"
uvicorn tienda.app.asgi:app --app-dir src --reload --port 8000

# macOS y Linux
export DATABASE_URL="postgresql+psycopg://tienda:tienda@localhost:5432/tienda"
uvicorn tienda.app.asgi:app --app-dir src --reload --port 8000
```

Salida esperada: `Uvicorn running on http://127.0.0.1:8000` y `Application startup complete.`
Servicio de precios (otra terminal): `uvicorn servicio_precios.app:app --app-dir src --port 8001`.
Detener: `Ctrl+C`, `docker stop tienda-db`; reanudar: `docker start tienda-db`.

## Paso 6: verificar la API

En el navegador:

1. http://localhost:8000/salud → `{"estado":"ok"}`.
2. http://localhost:8000/docs → `POST /clientes`, *Try it out*:
   `{"correo": "ana@correo.test", "nombre": "Ana", "clave": "Clave-Segura-123"}` → 201.
3. `POST /auth/token` con `{"correo": "ana@correo.test", "clave": "Clave-Segura-123"}` → copie `token`.
4. `POST /pedidos`: en el campo **authorization** escriba `Bearer <token>` y envíe
   `{"items": [{"producto_id": "p1", "cantidad": 3}], "cupon": "PRIMERA"}` → 201, `"total": 229500`.
5. http://localhost:8000/tienda → front que recorren las pruebas E2E.

macOS y Linux:

```bash
curl -X POST localhost:8000/clientes -H "Content-Type: application/json" \
     -d '{"correo":"ana@correo.test","nombre":"Ana","clave":"Clave-Segura-123"}'
curl -X POST localhost:8000/auth/token -H "Content-Type: application/json" \
     -d '{"correo":"ana@correo.test","clave":"Clave-Segura-123"}'
TOKEN="pegue-aqui-el-token"
curl -X POST localhost:8000/pedidos -H "Authorization: Bearer $TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"items":[{"producto_id":"p1","cantidad":3}],"cupon":"PRIMERA"}'
```

Windows PowerShell:

```powershell
$cuerpo = '{"correo":"ana@correo.test","nombre":"Ana","clave":"Clave-Segura-123"}'
Invoke-RestMethod -Method Post -Uri http://localhost:8000/clientes -ContentType "application/json" -Body $cuerpo
$r = Invoke-RestMethod -Method Post -Uri http://localhost:8000/auth/token -ContentType "application/json" -Body '{"correo":"ana@correo.test","clave":"Clave-Segura-123"}'
$h = @{ Authorization = "Bearer $($r.token)" }
Invoke-RestMethod -Method Post -Uri http://localhost:8000/pedidos -Headers $h -ContentType "application/json" -Body '{"items":[{"producto_id":"p1","cantidad":3}],"cupon":"PRIMERA"}'
```

Errores esperados: sin token → 401; correo repetido → 409; 11 unidades de `p3` → 409.

Crear un administrador (para `PATCH /pedidos/{id}/estado` y la prueba del 403):

```bash
docker compose exec db psql -U tienda -d tienda -c "UPDATE clientes SET rol = 'admin' WHERE correo = 'ana@correo.test';"   # Opción A
docker exec tienda-db psql -U tienda -d tienda -c "UPDATE clientes SET rol = 'admin' WHERE correo = 'ana@correo.test';"     # Opción B
```

## Paso 7: qué ejecutar en cada sesión

| Sesión | Ejercicio | Comando | Necesita |
| --- | --- | --- | --- |
| 1 | Kata TDD | `pytest talleres/s1-lab1-kata -v` | Python |
| 1 | Dobles y cobertura | `pytest tests/unit --cov=tienda.pedidos --cov-branch --cov-report=html` | Python |
| 1 | Mutación | `mutmut run` y `mutmut results` (Windows: en WSL) | Python |
| 1 | Mini-reto | `pytest talleres/s1-minireto -v` | Python |
| 2 | Integración | `pytest -m integration` | Docker abierto |
| 2 | Contrato | `pytest tests/contract/test_consumidor_precios.py` y luego `pytest tests/contract/test_proveedor_precios.py` | Python |
| 2 | E2E | `pytest -m e2e --base-url http://localhost:8000` | API desplegada + Chromium |
| 2 | Trazas | `... --tracing on` y `playwright show-trace test-results/<carpeta>/trace.zip` | Igual |
| 3 | Estático y seguridad | `ruff check .`, `mypy`, `bandit -r src -ll`, `pip-audit` | Python |
| 3 | Carga | `locust -f carga/locustfile.py --headless -H http://localhost:8000 -u 50 -r 10 -t 2m` | Opción A |
| 3 | Pipeline | `git push` a su fork | GitHub y SonarCloud |

Datos del laboratorio de rendimiento:

```bash
docker compose exec -T db psql -U tienda -d tienda < talleres/s3-lab2-carga/sembrar_productos.sql            # macOS/Linux
Get-Content talleres/s3-lab2-carga/sembrar_productos.sql | docker compose exec -T db psql -U tienda -d tienda  # PowerShell
```

Ejecute las E2E **antes** de cargar estos datos o después de `docker compose down -v`.
Locust con interfaz: `locust -f carga/locustfile.py -H http://localhost:8000` y abra http://localhost:8089.

## Problemas frecuentes

| Síntoma | Solución |
| --- | --- |
| `Cannot connect to the Docker daemon` | Abrir Docker Desktop y repetir |
| `port is already allocated` | `docker compose down` o `docker rm -f tienda-db`; en Opción B usar `--port 8010` |
| `pytest`/`uvicorn` no se reconoce | Activar `.venv` |
| `No module named 'tienda'` | `pip install -e ".[dev]"` |
| `connection refused` a `localhost:5432` (Opción B) | `docker start tienda-db` y definir `DATABASE_URL` |
| `Executable doesn't exist` (Playwright) | `playwright install chromium` |
| `pytest` sin argumentos falla en E2E | Ejecutar por carpetas o marcadores |
| Prueba del proveedor `skipped` | Ejecutar antes la del consumidor |
| `mutmut` falla en Windows | Usar WSL 2 |
| E2E muy lentas | `docker compose down -v` y volver a levantar |

Apagar todo: `docker compose down -v`, `docker rm -f tienda-db`, `deactivate`.
