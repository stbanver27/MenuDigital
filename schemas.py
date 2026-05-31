# schemas.py — Esquemas Pydantic para validación de entrada/salida en la API
#
# Convención de nomenclatura:
#   - <Modelo>Base     → campos comunes, usados como base
#   - <Modelo>Create   → payload para POST (creación)
#   - <Modelo>Update   → payload para PUT/PATCH (actualización parcial)
#   - <Modelo>Out      → respuesta serializada al cliente (incluye id, fechas, etc.)

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
from models import EstadoPedido


# ===========================================================================
# AUTENTICACIÓN
# ===========================================================================

class LoginRequest(BaseModel):
    """Payload de inicio de sesión del administrador."""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)


class TokenResponse(BaseModel):
    """Respuesta al autenticarse correctamente."""
    access_token: str
    token_type: str = "bearer"
    username: str


# ===========================================================================
# CATEGORÍAS
# ===========================================================================

class CategoriaBase(BaseModel):
    nombre:      str            = Field(..., min_length=2, max_length=100)
    descripcion: Optional[str]  = None
    orden:       int            = Field(default=0, ge=0)
    activa:      bool           = True


class CategoriaCreate(CategoriaBase):
    pass


class CategoriaUpdate(BaseModel):
    """Todos los campos son opcionales para soportar actualizaciones parciales."""
    nombre:      Optional[str]  = Field(None, min_length=2, max_length=100)
    descripcion: Optional[str]  = None
    orden:       Optional[int]  = Field(None, ge=0)
    activa:      Optional[bool] = None


class CategoriaOut(CategoriaBase):
    id:         int
    creado_en:  datetime

    model_config = {"from_attributes": True}


# ===========================================================================
# PLATOS
# ===========================================================================

class PlatoBase(BaseModel):
    nombre:       str           = Field(..., min_length=2, max_length=150)
    descripcion:  Optional[str] = None
    precio:       float         = Field(..., gt=0, description="Precio en CLP, debe ser mayor a 0")
    imagen_url:   Optional[str] = Field(None, max_length=500)
    activo:       bool          = True
    destacado:    bool          = False
    categoria_id: int           = Field(..., gt=0)

    @field_validator("precio")
    @classmethod
    def precio_valido(cls, v):
        # Redondear a 2 decimales para evitar problemas de punto flotante
        return round(v, 2)


class PlatoCreate(PlatoBase):
    pass


class PlatoUpdate(BaseModel):
    nombre:       Optional[str]   = Field(None, min_length=2, max_length=150)
    descripcion:  Optional[str]   = None
    precio:       Optional[float] = Field(None, gt=0)
    imagen_url:   Optional[str]   = None
    activo:       Optional[bool]  = None
    destacado:    Optional[bool]  = None
    categoria_id: Optional[int]   = Field(None, gt=0)


class PlatoOut(PlatoBase):
    id:             int
    creado_en:      datetime
    actualizado_en: datetime
    # Se incluye el nombre de la categoría para evitar joins en el frontend
    categoria_nombre: Optional[str] = None

    model_config = {"from_attributes": True}


# ===========================================================================
# MESAS
# ===========================================================================

class MesaBase(BaseModel):
    numero: int  = Field(..., gt=0, description="Número identificador de la mesa")
    nombre: Optional[str] = Field(None, max_length=50)
    activa: bool = True


class MesaCreate(MesaBase):
    pass


class MesaUpdate(BaseModel):
    nombre: Optional[str]  = None
    activa: Optional[bool] = None


class MesaOut(MesaBase):
    id: int

    model_config = {"from_attributes": True}


# ===========================================================================
# PEDIDOS
# ===========================================================================

class ItemCarritoIn(BaseModel):
    """
    Representa un ítem enviado desde el carrito del cliente.
    Se valida que la cantidad sea positiva; el precio se toma del servidor
    para evitar manipulación del lado del cliente.
    """
    plato_id: int = Field(..., gt=0)
    cantidad: int = Field(..., gt=0, le=50)  # Máximo 50 unidades por ítem


class PedidoCreate(BaseModel):
    """Payload que llega desde el formulario del menú público."""
    nombre_cliente: str             = Field(..., min_length=2, max_length=100)
    mesa_id:        int             = Field(..., gt=0)
    items:          List[ItemCarritoIn] = Field(..., min_length=1)
    notas:          Optional[str]   = Field(None, max_length=500)


class ItemPedidoOut(BaseModel):
    id:              int
    plato_id:        int
    cantidad:        int
    precio_unitario: float
    subtotal:        float
    # Nombre del plato para mostrar en la lista de ítems del pedido
    plato_nombre:    Optional[str] = None

    model_config = {"from_attributes": True}


class PedidoOut(BaseModel):
    id:               int
    nombre_cliente:   str
    estado:           EstadoPedido
    total:            float
    notas:            Optional[str]
    creado_en:        datetime
    actualizado_en:   datetime
    mesa_id:          int
    mesa_numero:      Optional[int]   = None
    mp_preference_id: Optional[str]   = None
    mp_payment_id:    Optional[str]   = None
    mp_status:        Optional[str]   = None
    items:            List[ItemPedidoOut] = []

    model_config = {"from_attributes": True}


class PedidoUpdateEstado(BaseModel):
    """Payload para actualizar solo el estado de un pedido desde el panel admin."""
    estado: EstadoPedido


# ===========================================================================
# MERCADO PAGO
# ===========================================================================

class PreferenciaRequest(BaseModel):
    """
    Payload para crear una preferencia de pago en Mercado Pago.
    Se envía el pedido_id previamente creado y la URL base del servidor
    para construir los webhooks de retorno.
    """
    pedido_id:   int = Field(..., gt=0)
    url_base:    str = Field(..., description="URL base del servidor, ej: https://miapp.com")


class PreferenciaResponse(BaseModel):
    """Respuesta con el init_point (URL de checkout) de Mercado Pago."""
    preference_id: str
    init_point:    str      # URL de pago en producción
    sandbox_url:   str      # URL de pago en sandbox


# ===========================================================================
# RESPUESTAS GENÉRICAS
# ===========================================================================

class MensajeResponse(BaseModel):
    """Respuesta simple con un mensaje de texto. Útil para confirmaciones."""
    mensaje: str


class ErrorResponse(BaseModel):
    """Estructura estándar para respuestas de error."""
    detail: str
