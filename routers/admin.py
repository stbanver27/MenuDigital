# routers/admin.py — Endpoints del panel de administración
#
# Todos los endpoints (excepto /login) requieren autenticación JWT.
# El token se pasa como header: Authorization: Bearer <token>

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from auth import get_admin_actual, verificar_password, crear_access_token, hashear_password
import models
import schemas

router = APIRouter(prefix="/admin", tags=["Administración"])


# ===========================================================================
# AUTENTICACIÓN
# ===========================================================================

@router.post("/login", response_model=schemas.TokenResponse, summary="Iniciar sesión como admin")
def login(credenciales: schemas.LoginRequest, db: Session = Depends(get_db)):
    """
    Autentica al administrador y retorna un token JWT.
    El token debe incluirse en todas las rutas protegidas del panel.
    """
    admin = db.query(models.Admin).filter(
        models.Admin.username == credenciales.username,
        models.Admin.activo == True
    ).first()

    if not admin or not verificar_password(credenciales.password, admin.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas. Verifique usuario y contraseña."
        )

    token = crear_access_token(data={"sub": admin.username})
    return schemas.TokenResponse(
        access_token=token,
        token_type="bearer",
        username=admin.username
    )


@router.get("/me", summary="Información del admin autenticado")
def obtener_admin_actual(admin: models.Admin = Depends(get_admin_actual)):
    """Retorna los datos del administrador cuyo token se envió en el header."""
    return {"id": admin.id, "username": admin.username, "nombre": admin.nombre}


# ===========================================================================
# CRUD CATEGORÍAS
# ===========================================================================

@router.get(
    "/categorias",
    response_model=List[schemas.CategoriaOut],
    summary="Listar todas las categorías"
)
def listar_categorias(
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """Retorna todas las categorías ordenadas por el campo 'orden'."""
    return db.query(models.Categoria).order_by(models.Categoria.orden).all()


@router.post(
    "/categorias",
    response_model=schemas.CategoriaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear categoría"
)
def crear_categoria(
    payload: schemas.CategoriaCreate,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """Crea una nueva categoría. El nombre debe ser único."""
    if db.query(models.Categoria).filter(models.Categoria.nombre == payload.nombre).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe una categoría con el nombre '{payload.nombre}'."
        )
    categoria = models.Categoria(**payload.model_dump())
    db.add(categoria)
    db.commit()
    db.refresh(categoria)
    return categoria


@router.put(
    "/categorias/{categoria_id}",
    response_model=schemas.CategoriaOut,
    summary="Actualizar categoría"
)
def actualizar_categoria(
    categoria_id: int,
    payload: schemas.CategoriaUpdate,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """Actualiza los campos enviados de una categoría existente."""
    categoria = db.query(models.Categoria).filter(models.Categoria.id == categoria_id).first()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoría no encontrada.")

    # Actualizar solo los campos que vienen en el payload (exclude_unset=True)
    datos = payload.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(categoria, campo, valor)

    db.commit()
    db.refresh(categoria)
    return categoria


@router.delete(
    "/categorias/{categoria_id}",
    response_model=schemas.MensajeResponse,
    summary="Eliminar categoría"
)
def eliminar_categoria(
    categoria_id: int,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """
    Elimina una categoría.
    No se permite eliminar si tiene platos asociados (integridad referencial).
    """
    categoria = db.query(models.Categoria).filter(models.Categoria.id == categoria_id).first()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoría no encontrada.")

    if db.query(models.Plato).filter(models.Plato.categoria_id == categoria_id).count() > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede eliminar la categoría porque tiene platos asociados. "
                   "Reasigne o elimine los platos primero."
        )

    db.delete(categoria)
    db.commit()
    return {"mensaje": f"Categoría '{categoria.nombre}' eliminada correctamente."}


# ===========================================================================
# CRUD PLATOS
# ===========================================================================

@router.get(
    "/platos",
    response_model=List[schemas.PlatoOut],
    summary="Listar todos los platos"
)
def listar_platos(
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """Retorna todos los platos con el nombre de su categoría incluido."""
    platos = db.query(models.Plato).order_by(models.Plato.id).all()
    resultado = []
    for plato in platos:
        p = schemas.PlatoOut.model_validate(plato)
        p.categoria_nombre = plato.categoria.nombre if plato.categoria else None
        resultado.append(p)
    return resultado


@router.post(
    "/platos",
    response_model=schemas.PlatoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear plato"
)
def crear_plato(
    payload: schemas.PlatoCreate,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """Crea un nuevo plato. La categoría referenciada debe existir."""
    if not db.query(models.Categoria).filter(models.Categoria.id == payload.categoria_id).first():
        raise HTTPException(status_code=404, detail="La categoría indicada no existe.")

    plato = models.Plato(**payload.model_dump())
    db.add(plato)
    db.commit()
    db.refresh(plato)

    out = schemas.PlatoOut.model_validate(plato)
    out.categoria_nombre = plato.categoria.nombre
    return out


@router.put(
    "/platos/{plato_id}",
    response_model=schemas.PlatoOut,
    summary="Actualizar plato"
)
def actualizar_plato(
    plato_id: int,
    payload: schemas.PlatoUpdate,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """Actualiza los campos enviados de un plato existente."""
    plato = db.query(models.Plato).filter(models.Plato.id == plato_id).first()
    if not plato:
        raise HTTPException(status_code=404, detail="Plato no encontrado.")

    datos = payload.model_dump(exclude_unset=True)

    # Validar que la nueva categoría exista si se está cambiando
    if "categoria_id" in datos:
        if not db.query(models.Categoria).filter(models.Categoria.id == datos["categoria_id"]).first():
            raise HTTPException(status_code=404, detail="La nueva categoría no existe.")

    for campo, valor in datos.items():
        setattr(plato, campo, valor)

    db.commit()
    db.refresh(plato)

    out = schemas.PlatoOut.model_validate(plato)
    out.categoria_nombre = plato.categoria.nombre
    return out


@router.delete(
    "/platos/{plato_id}",
    response_model=schemas.MensajeResponse,
    summary="Eliminar plato"
)
def eliminar_plato(
    plato_id: int,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """Elimina un plato. Si tiene ítems en pedidos, se recomienda desactivarlo en vez de eliminar."""
    plato = db.query(models.Plato).filter(models.Plato.id == plato_id).first()
    if not plato:
        raise HTTPException(status_code=404, detail="Plato no encontrado.")

    db.delete(plato)
    db.commit()
    return {"mensaje": f"Plato '{plato.nombre}' eliminado correctamente."}


# ===========================================================================
# GESTIÓN DE PEDIDOS
# ===========================================================================

@router.get(
    "/pedidos",
    response_model=List[schemas.PedidoOut],
    summary="Listar pedidos"
)
def listar_pedidos(
    estado: str = None,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """
    Retorna todos los pedidos, ordenados por fecha descendente.
    Se puede filtrar por estado: pendiente, en_preparacion, entregado, pagado, cancelado.
    """
    query = db.query(models.Pedido)
    if estado:
        try:
            estado_enum = models.EstadoPedido(estado)
            query = query.filter(models.Pedido.estado == estado_enum)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Estado inválido: '{estado}'. Valores permitidos: "
                       f"{[e.value for e in models.EstadoPedido]}"
            )

    pedidos = query.order_by(models.Pedido.creado_en.desc()).all()
    resultado = []
    for pedido in pedidos:
        p = schemas.PedidoOut.model_validate(pedido)
        p.mesa_numero = pedido.mesa.numero if pedido.mesa else None
        # Enriquecer los ítems con el nombre del plato
        items_out = []
        for item in pedido.items:
            item_out = schemas.ItemPedidoOut.model_validate(item)
            item_out.plato_nombre = item.plato.nombre if item.plato else "Plato eliminado"
            items_out.append(item_out)
        p.items = items_out
        resultado.append(p)
    return resultado


@router.patch(
    "/pedidos/{pedido_id}/estado",
    response_model=schemas.PedidoOut,
    summary="Actualizar estado de un pedido"
)
def actualizar_estado_pedido(
    pedido_id: int,
    payload: schemas.PedidoUpdateEstado,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """Actualiza el estado de un pedido desde el panel de administración."""
    pedido = db.query(models.Pedido).filter(models.Pedido.id == pedido_id).first()
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado.")

    pedido.estado = payload.estado
    db.commit()
    db.refresh(pedido)

    out = schemas.PedidoOut.model_validate(pedido)
    out.mesa_numero = pedido.mesa.numero if pedido.mesa else None
    return out


# ===========================================================================
# GESTIÓN DE MESAS
# ===========================================================================

@router.get(
    "/mesas",
    response_model=List[schemas.MesaOut],
    summary="Listar mesas"
)
def listar_mesas(
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """Retorna todas las mesas registradas, ordenadas por número."""
    return db.query(models.Mesa).order_by(models.Mesa.numero).all()


@router.post(
    "/mesas",
    response_model=schemas.MesaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear mesa"
)
def crear_mesa(
    payload: schemas.MesaCreate,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """Crea una nueva mesa. El número debe ser único."""
    if db.query(models.Mesa).filter(models.Mesa.numero == payload.numero).first():
        raise HTTPException(
            status_code=409,
            detail=f"Ya existe una mesa con el número {payload.numero}."
        )
    mesa = models.Mesa(**payload.model_dump())
    db.add(mesa)
    db.commit()
    db.refresh(mesa)
    return mesa
