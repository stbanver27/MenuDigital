# models.py — Modelos ORM del sistema MenuDigital
#
# Diagrama de relaciones:
#   Categoria (1) ──< Plato (N)
#   Pedido    (1) ──< ItemPedido (N) >── Plato (1)
#   Mesa      (1) ──< Pedido (N)
#   Admin     (independiente, solo para autenticación)

from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Boolean,
    DateTime, ForeignKey, Text, Enum
)
from sqlalchemy.orm import relationship
import enum

from database import Base


# ===========================================================================
# ENUMERACIONES
# ===========================================================================

class EstadoPedido(str, enum.Enum):
    """
    Estados posibles de un pedido, en orden cronológico de flujo de trabajo:
    pendiente → en_preparacion → entregado → pagado
    También puede terminar en cancelado en cualquier momento.
    """
    PENDIENTE       = "pendiente"
    EN_PREPARACION  = "en_preparacion"
    ENTREGADO       = "entregado"
    PAGADO          = "pagado"
    CANCELADO       = "cancelado"


# ===========================================================================
# MODELO: Administrador
# ===========================================================================

class Admin(Base):
    """
    Usuario administrador del sistema.
    Por simplicidad del demo, se usa un único usuario admin.
    En producción, considerar roles y permisos más granulares.
    """
    __tablename__ = "admins"

    id             = Column(Integer, primary_key=True, index=True)
    username       = Column(String(50), unique=True, nullable=False, index=True)
    # La contraseña se almacena como hash bcrypt — nunca en texto plano
    password_hash  = Column(String(255), nullable=False)
    nombre         = Column(String(100), nullable=True)
    activo         = Column(Boolean, default=True, nullable=False)
    creado_en      = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<Admin(id={self.id}, username='{self.username}')>"


# ===========================================================================
# MODELO: Categoría
# ===========================================================================

class Categoria(Base):
    """
    Agrupa platos del menú bajo una etiqueta común.
    Ejemplos: 'Entradas', 'Platos de fondo', 'Bebidas', 'Postres'.
    El campo 'orden' permite controlar la secuencia de visualización en el menú.
    """
    __tablename__ = "categorias"

    id          = Column(Integer, primary_key=True, index=True)
    nombre      = Column(String(100), unique=True, nullable=False)
    descripcion = Column(Text, nullable=True)
    orden       = Column(Integer, default=0, nullable=False)
    activa      = Column(Boolean, default=True, nullable=False)
    creado_en   = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relación: una categoría tiene muchos platos
    platos = relationship("Plato", back_populates="categoria", lazy="select")

    def __repr__(self):
        return f"<Categoria(id={self.id}, nombre='{self.nombre}')>"


# ===========================================================================
# MODELO: Plato
# ===========================================================================

class Plato(Base):
    """
    Ítem individual del menú de un restaurante.
    La imagen se referencia como URL externa para simplificar el almacenamiento.
    En producción, considerar subida de archivos a S3/Cloudinary.
    """
    __tablename__ = "platos"

    id           = Column(Integer, primary_key=True, index=True)
    nombre       = Column(String(150), nullable=False)
    descripcion  = Column(Text, nullable=True)
    precio       = Column(Float, nullable=False)
    imagen_url   = Column(String(500), nullable=True)   # URL de imagen del plato
    activo       = Column(Boolean, default=True, nullable=False)
    destacado    = Column(Boolean, default=False, nullable=False)  # Para mostrar en banner
    creado_en    = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    actualizado_en = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    # FK hacia Categoría
    categoria_id = Column(Integer, ForeignKey("categorias.id"), nullable=False)
    categoria    = relationship("Categoria", back_populates="platos")

    # Relación inversa hacia ítems de pedido
    items_pedido = relationship("ItemPedido", back_populates="plato")

    def __repr__(self):
        return f"<Plato(id={self.id}, nombre='{self.nombre}', precio={self.precio})>"


# ===========================================================================
# MODELO: Mesa
# ===========================================================================

class Mesa(Base):
    """
    Representa una mesa física del local.
    Cada mesa tiene un identificador único que se embebe en el QR.
    La URL generada será: /menu/{numero}
    """
    __tablename__ = "mesas"

    id       = Column(Integer, primary_key=True, index=True)
    numero   = Column(Integer, unique=True, nullable=False, index=True)  # Ej: 1, 2, 3...
    nombre   = Column(String(50), nullable=True)    # Ej: "Mesa VIP", "Terraza 3"
    activa   = Column(Boolean, default=True, nullable=False)

    # Relación: una mesa tiene muchos pedidos
    pedidos = relationship("Pedido", back_populates="mesa", lazy="select")

    def __repr__(self):
        return f"<Mesa(id={self.id}, numero={self.numero})>"


# ===========================================================================
# MODELO: Pedido
# ===========================================================================

class Pedido(Base):
    """
    Representa un pedido completo realizado por un cliente desde una mesa.
    
    Flujo de estados:
        pendiente → en_preparacion → entregado → pagado
    
    El campo `mp_preference_id` almacena el ID de la preferencia creada en
    Mercado Pago, para poder asociar el webhook de pago con este pedido.
    El campo `mp_payment_id` se llena cuando el pago es confirmado por el webhook.
    """
    __tablename__ = "pedidos"

    id                 = Column(Integer, primary_key=True, index=True)
    nombre_cliente     = Column(String(100), nullable=False)
    estado             = Column(
                            Enum(EstadoPedido),
                            default=EstadoPedido.PENDIENTE,
                            nullable=False,
                            index=True
                         )
    total              = Column(Float, nullable=False, default=0.0)
    notas              = Column(Text, nullable=True)         # Observaciones del cliente
    creado_en          = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    actualizado_en     = Column(
                            DateTime(timezone=True),
                            default=lambda: datetime.now(timezone.utc),
                            onupdate=lambda: datetime.now(timezone.utc)
                         )

    # Integración Mercado Pago
    mp_preference_id   = Column(String(255), nullable=True)  # ID de preferencia MP
    mp_payment_id      = Column(String(255), nullable=True)  # ID de pago confirmado
    mp_status          = Column(String(50), nullable=True)   # Estado retornado por MP

    # FK hacia Mesa
    mesa_id = Column(Integer, ForeignKey("mesas.id"), nullable=False)
    mesa    = relationship("Mesa", back_populates="pedidos")

    # Relación: un pedido tiene muchos ítems
    items = relationship("ItemPedido", back_populates="pedido", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Pedido(id={self.id}, cliente='{self.nombre_cliente}', estado='{self.estado}')>"


# ===========================================================================
# MODELO: ItemPedido
# ===========================================================================

class ItemPedido(Base):
    """
    Línea individual dentro de un pedido.
    Se almacena el precio al momento de la compra (precio_unitario) para evitar
    inconsistencias si el precio del plato cambia posteriormente.
    """
    __tablename__ = "items_pedido"

    id              = Column(Integer, primary_key=True, index=True)
    cantidad        = Column(Integer, nullable=False, default=1)
    precio_unitario = Column(Float, nullable=False)   # Precio capturado al momento del pedido
    subtotal        = Column(Float, nullable=False)   # cantidad * precio_unitario

    # FK hacia Pedido y Plato
    pedido_id = Column(Integer, ForeignKey("pedidos.id"), nullable=False)
    plato_id  = Column(Integer, ForeignKey("platos.id"), nullable=False)

    pedido = relationship("Pedido", back_populates="items")
    plato  = relationship("Plato",  back_populates="items_pedido")

    def __repr__(self):
        return f"<ItemPedido(pedido={self.pedido_id}, plato={self.plato_id}, cantidad={self.cantidad})>"
