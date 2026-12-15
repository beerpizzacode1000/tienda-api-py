"""API REST de pedidos y front mínimo (sistema bajo prueba de las sesiones 2 y 3).

Se construye con una *fábrica* (``crear_app``) que recibe el motor de base de
datos. Así, las pruebas de integración inyectan el PostgreSQL efímero que
levanta Testcontainers, y producción usa la variable ``DATABASE_URL``.

Ejecución local:
    uvicorn tienda.app.asgi:app --app-dir src --reload
"""

import html
import json
import os
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Form, Header, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import Engine, create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tienda.app.modelos import Base, Cliente, Pedido, Producto
from tienda.app.seguridad import emitir_token, hash_clave, leer_token, verificar_clave
from tienda.precios import Item, calcular_total

CATALOGO_INICIAL = [
    Producto(id="p1", nombre="Teclado mecánico", categoria="perifericos", precio=85_000, stock=50),
    Producto(id="p2", nombre="Mouse inalámbrico", categoria="perifericos", precio=45_000, stock=80),
    Producto(
        id="p3", nombre="Monitor 24 pulgadas", categoria="pantallas", precio=620_000, stock=10
    ),
]
ESTADOS_VALIDOS = {"pagado", "enviado", "entregado", "cancelado"}


# ------------------------------- Esquemas ---------------------------------
class ClienteNuevo(BaseModel):
    correo: str = Field(min_length=3, max_length=254)
    nombre: str = Field(min_length=1, max_length=120)
    clave: str = Field(min_length=8)


class Credenciales(BaseModel):
    correo: str
    clave: str


class LineaPedido(BaseModel):
    producto_id: str
    cantidad: int = Field(gt=0)


class PedidoNuevo(BaseModel):
    items: list[LineaPedido] = Field(min_length=1)
    cupon: str | None = None


class CambioEstado(BaseModel):
    estado: str


def sembrar_catalogo(sesion: Session) -> None:
    """Inserta el catálogo de ejemplo si la tabla está vacía."""
    if sesion.scalar(select(func.count()).select_from(Producto)) == 0:
        sesion.add_all([Producto(**_columnas(p)) for p in CATALOGO_INICIAL])
        sesion.commit()


def _columnas(p: Producto) -> dict[str, object]:
    return {c: getattr(p, c) for c in ("id", "nombre", "categoria", "precio", "stock")}


def _pedido_json(p: Pedido) -> dict[str, object]:
    return {
        "id": p.id,
        "cliente_id": p.cliente_id,
        "estado": p.estado,
        "items": p.items,
        "total": p.total,
    }


api = APIRouter()  # API REST (JSON)
front = APIRouter()  # front mínimo (HTML) para las pruebas E2E


def obtener_sesion(request: Request) -> Iterator[Session]:
    """Una sesión de base de datos por petición, con el motor que guardó la fábrica."""
    with Session(request.app.state.engine) as sesion:
        yield sesion


SesionDep = Annotated[Session, Depends(obtener_sesion)]


def cliente_actual(
    sesion: SesionDep, authorization: Annotated[str | None, Header()] = None
) -> Cliente:
    """Dependencia de autenticación: 401 si falta o es inválido el token."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta el token")
    cliente_id = leer_token(authorization.removeprefix("Bearer "))
    cliente = sesion.get(Cliente, cliente_id) if cliente_id else None
    if cliente is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido")
    return cliente


ClienteDep = Annotated[Cliente, Depends(cliente_actual)]


def registrar_pedido(sesion: Session, cliente: Cliente, datos: PedidoNuevo) -> Pedido:
    """Regla compartida por la API y el front: valida stock, calcula y descuenta."""
    lineas: list[Item] = []
    for linea in datos.items:
        producto = sesion.get(Producto, linea.producto_id)
        if producto is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe {linea.producto_id}")
        if producto.stock < linea.cantidad:
            raise HTTPException(status.HTTP_409_CONFLICT, "Stock insuficiente")
        producto.stock -= linea.cantidad
        lineas.append(Item(producto.precio, linea.cantidad))
    pedido = Pedido(
        cliente_id=cliente.id,
        items=[linea.model_dump() for linea in datos.items],
        total=int(calcular_total(lineas, datos.cupon)),
    )
    sesion.add(pedido)
    sesion.commit()
    sesion.refresh(pedido)
    return pedido


# ------------------------------ API REST ------------------------------
@api.get("/salud")
def salud() -> dict[str, str]:
    return {"estado": "ok"}


@api.post("/clientes", status_code=status.HTTP_201_CREATED)
def crear_cliente(datos: ClienteNuevo, sesion: SesionDep) -> dict[str, object]:
    cliente = Cliente(
        correo=datos.correo.lower(), nombre=datos.nombre, clave_hash=hash_clave(datos.clave)
    )
    sesion.add(cliente)
    try:
        sesion.commit()
    except IntegrityError:  # la restricción UNIQUE de PostgreSQL decide
        sesion.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "El correo ya está registrado") from None
    return {"id": cliente.id, "correo": cliente.correo}


@api.post("/auth/token")
def token(datos: Credenciales, sesion: SesionDep) -> dict[str, str]:
    cliente = sesion.scalar(select(Cliente).where(Cliente.correo == datos.correo.lower()))
    if cliente is None or not verificar_clave(datos.clave, cliente.clave_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciales inválidas")
    return {"token": emitir_token(cliente.id)}


@api.get("/productos")
def productos(sesion: SesionDep, categoria: str | None = None) -> list[dict[str, object]]:
    consulta = select(Producto).order_by(Producto.id)
    if categoria:
        consulta = consulta.where(Producto.categoria == categoria)
    return [_columnas(p) for p in sesion.scalars(consulta)]


@api.post("/pedidos", status_code=status.HTTP_201_CREATED)
def crear_pedido(datos: PedidoNuevo, cliente: ClienteDep, sesion: SesionDep) -> dict[str, object]:
    return _pedido_json(registrar_pedido(sesion, cliente, datos))


@api.get("/pedidos")
def listar_pedidos(
    cliente: ClienteDep,
    sesion: SesionDep,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamano: Annotated[int, Query(ge=1, le=50)] = 10,
) -> dict[str, object]:
    filtro = Pedido.cliente_id == cliente.id
    total = sesion.scalar(select(func.count()).select_from(Pedido).where(filtro))
    filas = sesion.scalars(
        select(Pedido).where(filtro).order_by(Pedido.id).offset((pagina - 1) * tamano).limit(tamano)
    )
    return {"pagina": pagina, "total": total, "items": [_pedido_json(p) for p in filas]}


@api.get("/pedidos/{pedido_id}")
def consultar_pedido(pedido_id: int, cliente: ClienteDep, sesion: SesionDep) -> dict[str, object]:
    pedido = sesion.get(Pedido, pedido_id)
    if pedido is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pedido no encontrado")
    if pedido.cliente_id != cliente.id and cliente.rol != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "No es su pedido")  # autorización
    return _pedido_json(pedido)


@api.patch("/pedidos/{pedido_id}/estado")
def cambiar_estado(
    pedido_id: int, datos: CambioEstado, cliente: ClienteDep, sesion: SesionDep
) -> dict[str, object]:
    if cliente.rol != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo administradores")
    pedido = sesion.get(Pedido, pedido_id)
    if pedido is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pedido no encontrado")
    if datos.estado not in ESTADOS_VALIDOS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Estado inválido")
    pedido.estado = datos.estado
    sesion.commit()
    return _pedido_json(pedido)


# ------------------------- Front mínimo (E2E) -------------------------
# HTML accesible a propósito: <label> asociados y botones con texto, para
# que Playwright pueda usar get_by_label y get_by_role.
def pagina(titulo: str, cuerpo: str) -> HTMLResponse:
    return HTMLResponse(
        f"<!doctype html><html lang='es'><head><meta charset='utf-8'>"
        f"<title>{html.escape(titulo)}</title></head><body><main>"
        f"<h1>{html.escape(titulo)}</h1>{cuerpo}</main></body></html>"
    )


def usuario_cookie(request: Request, sesion: Session) -> Cliente | None:
    cliente_id = leer_token(request.cookies.get("sesion", ""))
    return sesion.get(Cliente, cliente_id) if cliente_id else None


def carrito_cookie(request: Request) -> list[str]:
    try:
        return list(json.loads(request.cookies.get("carrito", "[]")))
    except ValueError:
        return []


def con_sesion(destino: str, cliente_id: int) -> RedirectResponse:
    respuesta = RedirectResponse(destino, status_code=303)
    respuesta.set_cookie("sesion", emitir_token(cliente_id), httponly=True, samesite="lax")
    return respuesta


@front.get("/registro", response_class=HTMLResponse)
def form_registro() -> HTMLResponse:
    return pagina(
        "Crear cuenta",
        """
      <form method='post' action='/registro'>
        <label for='nombre'>Nombre</label><input id='nombre' name='nombre' required>
        <label for='correo'>Correo</label><input id='correo' name='correo' type='email' required>
        <label for='clave'>Contraseña</label>
        <input id='clave' name='clave' type='password' required>
        <button type='submit'>Crear cuenta</button>
      </form>""",
    )


@front.post("/registro")
def registrar(
    sesion: SesionDep,
    nombre: Annotated[str, Form()],
    correo: Annotated[str, Form()],
    clave: Annotated[str, Form()],
) -> RedirectResponse:
    cliente = Cliente(correo=correo.lower(), nombre=nombre, clave_hash=hash_clave(clave))
    sesion.add(cliente)
    sesion.commit()
    return con_sesion("/tienda?bienvenida=1", cliente.id)


@front.get("/ingresar", response_class=HTMLResponse)
def form_ingreso(siguiente: str = "/tienda") -> HTMLResponse:
    return pagina(
        "Iniciar sesión",
        f"""
      <form method='post' action='/ingresar'>
        <input type='hidden' name='siguiente' value='{html.escape(siguiente)}'>
        <label for='correo'>Correo</label><input id='correo' name='correo' type='email' required>
        <label for='clave'>Contraseña</label>
        <input id='clave' name='clave' type='password' required>
        <button type='submit'>Ingresar</button>
      </form>""",
    )


@front.post("/ingresar")
def ingresar(
    sesion: SesionDep,
    correo: Annotated[str, Form()],
    clave: Annotated[str, Form()],
    siguiente: Annotated[str, Form()] = "/tienda",
) -> RedirectResponse:
    cliente = sesion.scalar(select(Cliente).where(Cliente.correo == correo.lower()))
    if cliente is None or not verificar_clave(clave, cliente.clave_hash):
        return RedirectResponse("/ingresar?error=1", status_code=303)
    destino = siguiente if siguiente.startswith("/") else "/tienda"  # evita redirección abierta
    return con_sesion(destino, cliente.id)


@front.get("/tienda", response_class=HTMLResponse)
def tienda(request: Request, sesion: SesionDep, bienvenida: int = 0) -> HTMLResponse:
    cliente = usuario_cookie(request, sesion)
    saludo = f"<p>Bienvenido, {html.escape(cliente.nombre)}</p>" if cliente and bienvenida else ""
    enlaces = "".join(
        f"<li><a href='/producto/{p.id}'>{html.escape(p.nombre)}</a></li>"
        for p in sesion.scalars(select(Producto).order_by(Producto.id))
    )
    return pagina("Tienda", f"{saludo}<ul>{enlaces}</ul><a href='/carrito'>Ver carrito</a>")


@front.get("/producto/{producto_id}", response_class=HTMLResponse)
def producto(producto_id: str, sesion: SesionDep) -> HTMLResponse:
    p = sesion.get(Producto, producto_id)
    if p is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return pagina(
        p.nombre,
        f"""
      <p data-testid='precio'>$ {p.precio:,}</p>
      <form method='post' action='/carrito'>
        <input type='hidden' name='producto_id' value='{p.id}'>
        <button type='submit'>Agregar al carrito</button>
      </form>""",
    )


@front.post("/carrito")
def agregar(request: Request, producto_id: Annotated[str, Form()]) -> RedirectResponse:
    carrito = [*carrito_cookie(request), producto_id]
    respuesta = RedirectResponse("/carrito", status_code=303)
    respuesta.set_cookie("carrito", json.dumps(carrito), samesite="lax")
    return respuesta


@front.get("/carrito", response_class=HTMLResponse)
def ver_carrito(request: Request) -> HTMLResponse:
    filas = "".join(f"<li>{html.escape(pid)}</li>" for pid in carrito_cookie(request))
    return pagina(
        "Carrito",
        f"""<ul data-testid='lineas'>{filas}</ul>
      <form method='post' action='/pagar'><button type='submit'>Pagar</button></form>""",
    )


@front.post("/pagar", response_model=None)
def pagar(request: Request, sesion: SesionDep) -> HTMLResponse | RedirectResponse:
    cliente = usuario_cookie(request, sesion)
    if cliente is None:  # flujo 2 del laboratorio E2E
        return RedirectResponse("/ingresar?siguiente=/carrito", status_code=303)
    carrito = carrito_cookie(request)
    if not carrito:
        return RedirectResponse("/carrito", status_code=303)
    datos = PedidoNuevo(
        items=[
            LineaPedido(producto_id=p, cantidad=carrito.count(p)) for p in dict.fromkeys(carrito)
        ]
    )
    pedido = registrar_pedido(sesion, cliente, datos)
    respuesta = pagina(
        "Confirmación",
        f"""<p data-testid='confirmacion'>
        Pedido confirmado n.º {pedido.id} por $ {pedido.total:,}</p>""",
    )
    respuesta.delete_cookie("carrito")
    return respuesta


def crear_app(engine: Engine) -> FastAPI:
    """Fábrica de la aplicación: todo lo que depende de la base llega por parámetro."""
    Base.metadata.create_all(engine)
    app = FastAPI(title="tienda-api-py", version="1.0.0")
    app.state.engine = engine  # obtener_sesion() lo lee en cada petición
    app.include_router(api)
    app.include_router(front)
    return app


def app_desde_entorno() -> FastAPI:
    """Instancia para uvicorn/Docker Compose: lee DATABASE_URL y siembra el catálogo."""
    url = os.environ.get("DATABASE_URL", "postgresql+psycopg://tienda:tienda@localhost:5432/tienda")
    engine = create_engine(url, pool_size=int(os.environ.get("POOL_SIZE", "5")))
    aplicacion = crear_app(engine)
    with Session(engine) as sesion:
        sembrar_catalogo(sesion)
    return aplicacion
