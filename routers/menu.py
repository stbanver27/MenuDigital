# routers/menu.py — Endpoints del menú público
#
# Estos endpoints son de acceso público (sin autenticación).
# Son consumidos directamente por el frontend del menú escaneado desde el QR.

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from database import get_db
import models
import schemas

router = APIRouter(prefix="/menu", tags=["Menú Público"])


# ===========================================================================
# CONSULTA DEL MENÚ
# ===========================================================================

@router.get(
    "/{mesa_id}/platos",
    summary="Obtener menú completo para una mesa"
)
def obtener_menu(mesa_id: int, db: Session = Depends(get_db)):
    """
    Retorna todos los platos activos, agrupados por categoría activa.
    Este es el endpoint principal que consume el frontend del menú público.
    La mesa_id se valida para confirmar que la mesa existe y está activa.
    
    Respuesta:
    {
        "mesa": { "id": 1, "numero": 1, "nombre": "Mesa 1" },
        "categorias": [
            {
                "id": 1,
                "nombre": "Entradas",
                "orden": 1,
                "platos": [ { ... }, { ... } ]
            },
            ...
        ]
    }
    """
    # Validar que la mesa existe y está activa
    mesa = db.query(models.Mesa).filter(
        models.Mesa.numero == mesa_id,
        models.Mesa.activa == True
    ).first()

    if not mesa:
        raise HTTPException(
            status_code=404,
            detail=f"Mesa {mesa_id} no encontrada o no disponible."
        )

    # Obtener categorías activas con sus platos activos, ordenadas
    categorias = db.query(models.Categoria).filter(
        models.Categoria.activa == True
    ).order_by(models.Categoria.orden).all()

    menu_agrupado = []
    for cat in categorias:
        platos_activos = [p for p in cat.platos if p.activo]
        if not platos_activos:
            continue  # Omitir categorías sin platos activos

        platos_out = []
        for plato in platos_activos:
            platos_out.append({
                "id":          plato.id,
                "nombre":      plato.nombre,
                "descripcion": plato.descripcion,
                "precio":      plato.precio,
                "imagen_url":  plato.imagen_url,
                "destacado":   plato.destacado,
            })

        menu_agrupado.append({
            "id":          cat.id,
            "nombre":      cat.nombre,
            "descripcion": cat.descripcion,
            "orden":       cat.orden,
            "platos":      platos_out,
        })

    return {
        "mesa": {
            "id":     mesa.id,
            "numero": mesa.numero,
            "nombre": mesa.nombre,
        },
        "categorias": menu_agrupado,
    }


# ===========================================================================
# PEDIDOS
# ===========================================================================

@router.post(
    "/pedido",
    response_model=schemas.PedidoOut,
    status_code=201,
    summary="Crear un nuevo pedido desde el menú"
)
def crear_pedido(payload: schemas.PedidoCreate, db: Session = Depends(get_db)):
    """
    Crea un pedido con los ítems del carrito del cliente.
    
    El precio de cada ítem se toma del servidor (no del cliente) para
    evitar manipulación de precios desde el frontend.
    
    Una vez creado el pedido, el frontend debe llamar a POST /pagos/preferencia
    para obtener el link de pago de Mercado Pago.
    """
    # Validar que la mesa existe
    mesa = db.query(models.Mesa).filter(
        models.Mesa.id == payload.mesa_id,
        models.Mesa.activa == True
    ).first()
    if not mesa:
        raise HTTPException(status_code=404, detail="Mesa no encontrada o inactiva.")

    # Validar y resolver cada ítem del carrito
    items_db = []
    total = 0.0

    for item_in in payload.items:
        plato = db.query(models.Plato).filter(
            models.Plato.id == item_in.plato_id,
            models.Plato.activo == True
        ).first()

        if not plato:
            raise HTTPException(
                status_code=404,
                detail=f"El plato con id={item_in.plato_id} no existe o no está disponible."
            )

        subtotal = round(plato.precio * item_in.cantidad, 2)
        total += subtotal

        items_db.append(models.ItemPedido(
            plato_id=plato.id,
            cantidad=item_in.cantidad,
            precio_unitario=plato.precio,
            subtotal=subtotal,
        ))

    # Crear el pedido
    pedido = models.Pedido(
        nombre_cliente=payload.nombre_cliente,
        mesa_id=mesa.id,
        total=round(total, 2),
        notas=payload.notas,
        estado=models.EstadoPedido.PENDIENTE,
        items=items_db,
    )

    db.add(pedido)
    db.commit()
    db.refresh(pedido)

    # Serializar respuesta enriquecida
    out = schemas.PedidoOut.model_validate(pedido)
    out.mesa_numero = mesa.numero
    items_out = []
    for item in pedido.items:
        item_out = schemas.ItemPedidoOut.model_validate(item)
        item_out.plato_nombre = item.plato.nombre
        items_out.append(item_out)
    out.items = items_out

    return out


@router.get(
    "/pedido/{pedido_id}",
    response_model=schemas.PedidoOut,
    summary="Consultar estado de un pedido (para confirmación post-pago)"
)
def obtener_pedido(pedido_id: int, db: Session = Depends(get_db)):
    """
    Retorna los datos de un pedido por su ID.
    Se usa en la página de confirmación después del pago para mostrar
    el resumen al cliente.
    """
    pedido = db.query(models.Pedido).filter(models.Pedido.id == pedido_id).first()
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado.")

    out = schemas.PedidoOut.model_validate(pedido)
    out.mesa_numero = pedido.mesa.numero if pedido.mesa else None
    items_out = []
    for item in pedido.items:
        item_out = schemas.ItemPedidoOut.model_validate(item)
        item_out.plato_nombre = item.plato.nombre if item.plato else "Plato eliminado"
        items_out.append(item_out)
    out.items = items_out

    return out
