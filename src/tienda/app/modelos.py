"""Modelo de persistencia (SQLAlchemy 2, estilo declarativo con tipos)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base común de todas las tablas."""


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Restricción propia de la base de datos: el correo es único.
    # La prueba de integración del 409 verifica que PostgreSQL la haga cumplir.
    correo: Mapped[str] = mapped_column(String(254), unique=True)
    nombre: Mapped[str] = mapped_column(String(120))
    clave_hash: Mapped[str] = mapped_column(String(200))
    rol: Mapped[str] = mapped_column(String(20), default="cliente")


class Producto(Base):
    __tablename__ = "productos"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    # Sin índice a propósito: el Laboratorio 2 de la Sesión 3 lo descubre con
    # Locust + EXPLAIN y lo agrega como mejora (talleres/s3-lab2/mejora_indice.sql).
    categoria: Mapped[str] = mapped_column(String(60))
    precio: Mapped[int]
    stock: Mapped[int]


class Pedido(Base):
    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"))
    estado: Mapped[str] = mapped_column(String(20), default="pagado")
    items: Mapped[list[dict[str, object]]] = mapped_column(JSON)
    total: Mapped[int]
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
