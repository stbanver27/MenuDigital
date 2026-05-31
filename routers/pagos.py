# routers/pagos.py — Integración con Mercado Pago
#
# Flujo de pago:
#   1. POST /pagos/preferencia  → Crea la preferencia en MP y retorna el init_point
#   2. Cliente paga en MP       → MP redirige a /pagos/retorno con query params
#   3. MP envía webhook         → POST /pagos/webhook actualiza el pedido en BD
#
# Documentación SDK: https://github.com/mercadopago/sdk-python

import os
import hmac
import hashlib
import logging
from fastapi import APIRouter, Depends, HTTPException, Request, Header
from sqlalchemy.orm import Session
import mercadopago

from database import get_db
import models
import schemas

router = APIRouter(prefix="/pagos", tags=["Pagos"])
logger = logging.getLogger(__name__)

# --- Inicialización del SDK de Mercado Pago ---
MP_ACCESS_TOKEN = os.getenv("MP_ACCESS_TOKEN", "")
APP_BASE_URL    = os.getenv("APP_BASE_URL", "http://localhost:8000")

# El SDK se inicializa con el access token de la cuenta (sandbox o producción)
sdk = mercadopago.SDK(MP_ACCESS_TOKEN) if MP_ACCESS_TOKEN else None


def _verificar_sdk():
    """Lanza excepción si el SDK no está configurado."""
    if not sdk:
        raise HTTPException(
            status_code=503,
            detail="El módulo de pagos no está configurado. "
                   "Defina MP_ACCESS_TOKEN en las variables de entorno."
        )


# ===========================================================================
# CREAR PREFERENCIA DE PAGO
# ===========================================================================

@router.post(
    "/preferencia",
    response_model=schemas.PreferenciaResponse,
    summary="Crear preferencia de pago en Mercado Pago"
)
def crear_preferencia(payload: schemas.PreferenciaRequest, db: Session = Depends(get_db)):
    """
    Crea una preferencia de pago en Mercado Pago para un pedido existente.
    
    Retorna el `init_point` (URL de checkout) al que se redirige al cliente.
    En sandbox, se usa `sandbox_init_point`.
    
    La URL base se usa para construir los endpoints de retorno y notificación.
    """
    _verificar_sdk()

    # Verificar que el pedido existe y está pendiente
    pedido = db.query(models.Pedido).filter(models.Pedido.id == payload.pedido_id).first()
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado.")
    if pedido.estado == models.EstadoPedido.PAGADO:
        raise HTTPException(status_code=409, detail="Este pedido ya fue pagado.")

    # Construir los ítems para la preferencia de MP
    # Mercado Pago requiere unit_price como float y quantity como int
    items_mp = []
    for item in pedido.items:
        nombre_plato = item.plato.nombre if item.plato else f"Ítem #{item.plato_id}"
        items_mp.append({
            "title":       nombre_plato,
            "quantity":    item.cantidad,
            "unit_price":  item.precio_unitario,
            "currency_id": "CLP",  # Pesos chilenos
        })

    url_base = payload.url_base.rstrip("/")

    # Construir la preferencia según la API de Mercado Pago
    preferencia_data = {
        "items": items_mp,
        "payer": {
            "name": pedido.nombre_cliente,
        },
        # URLs de retorno después del pago
        "back_urls": {
            "success": f"{url_base}/pagos/retorno?status=approved&pedido_id={pedido.id}",
            "failure": f"{url_base}/pagos/retorno?status=failure&pedido_id={pedido.id}",
            "pending": f"{url_base}/pagos/retorno?status=pending&pedido_id={pedido.id}",
        },
        # URL para recibir notificaciones IPN/webhook
        "notification_url": f"{url_base}/pagos/webhook",
        # Referencia interna para identificar el pedido en el webhook
        "external_reference": str(pedido.id),
        # Redirección automática tras el pago
        "auto_return": "approved",
        # Metadata adicional para trazabilidad
        "metadata": {
            "pedido_id":  pedido.id,
            "mesa_id":    pedido.mesa_id,
        },
    }

    respuesta = sdk.preference().create(preferencia_data)

    # Verificar que la creación fue exitosa
    if respuesta["status"] not in (200, 201):
        logger.error(f"Error al crear preferencia MP: {respuesta}")
        raise HTTPException(
            status_code=502,
            detail=f"Error al crear la preferencia de pago: {respuesta.get('response', {})}"
        )

    preference_id  = respuesta["response"]["id"]
    init_point     = respuesta["response"]["init_point"]
    sandbox_url    = respuesta["response"]["sandbox_init_point"]

    # Guardar el ID de preferencia en el pedido para poder asociarlo en el webhook
    pedido.mp_preference_id = preference_id
    db.commit()

    return schemas.PreferenciaResponse(
        preference_id=preference_id,
        init_point=init_point,
        sandbox_url=sandbox_url,
    )


# ===========================================================================
# WEBHOOK DE MERCADO PAGO
# ===========================================================================

@router.post(
    "/webhook",
    summary="Webhook IPN/Notifications de Mercado Pago"
)
async def webhook_mercadopago(request: Request, db: Session = Depends(get_db)):
    """
    Recibe notificaciones de pago de Mercado Pago (IPN o Notifications API).
    
    Mercado Pago envía un POST con el tipo de evento y el ID del recurso.
    Se consulta la API de MP para obtener el estado real del pago y
    se actualiza el pedido en la base de datos.
    
    ⚠️ Para producción: verificar la firma x-signature del header.
    """
    _verificar_sdk()

    try:
        body = await request.json()
    except Exception:
        # Algunos webhooks llegan con body vacío; no es error crítico
        return {"status": "ok"}

    logger.info(f"Webhook MP recibido: {body}")

    tipo  = body.get("type") or body.get("topic")
    datos = body.get("data", {})

    # Solo procesamos notificaciones de tipo "payment"
    if tipo not in ("payment", "payment.updated"):
        return {"status": "ignorado", "tipo": tipo}

    payment_id = datos.get("id") or body.get("id")
    if not payment_id:
        return {"status": "ok", "mensaje": "Sin payment_id"}

    # Consultar detalles del pago en la API de Mercado Pago
    pago_response = sdk.payment().get(payment_id)
    if pago_response["status"] != 200:
        logger.warning(f"No se pudo obtener pago {payment_id}: {pago_response}")
        return {"status": "error", "detail": "No se pudo consultar el pago"}

    pago = pago_response["response"]
    mp_status         = pago.get("status")          # approved, rejected, pending, etc.
    external_reference = pago.get("external_reference")  # Este es nuestro pedido_id

    if not external_reference:
        logger.warning("Webhook sin external_reference, no se puede asociar pedido.")
        return {"status": "ok"}

    try:
        pedido_id = int(external_reference)
    except (ValueError, TypeError):
        return {"status": "ok"}

    pedido = db.query(models.Pedido).filter(models.Pedido.id == pedido_id).first()
    if not pedido:
        logger.warning(f"Pedido {pedido_id} no encontrado en webhook.")
        return {"status": "ok"}

    # Actualizar el pedido según el estado de MP
    pedido.mp_payment_id = str(payment_id)
    pedido.mp_status     = mp_status

    if mp_status == "approved":
        pedido.estado = models.EstadoPedido.PAGADO
        logger.info(f"Pedido {pedido_id} marcado como PAGADO (MP payment {payment_id})")

    elif mp_status in ("rejected", "cancelled"):
        pedido.estado = models.EstadoPedido.CANCELADO
        logger.info(f"Pedido {pedido_id} CANCELADO por MP (status: {mp_status})")

    # Para "pending" u otros estados, no cambiamos el estado del pedido

    db.commit()
    return {"status": "ok"}


# ===========================================================================
# RETORNO DESDE MERCADO PAGO
# ===========================================================================

@router.get(
    "/retorno",
    summary="Página de retorno post-pago (redirige al frontend)"
)
def retorno_pago(
    status: str = "unknown",
    pedido_id: int = None,
    payment_id: str = None,
    db: Session = Depends(get_db)
):
    """
    Endpoint al que Mercado Pago redirige al cliente después del pago.
    
    Actualiza el estado del pedido si viene aprobado directamente por URL
    (como respaldo al webhook, que puede llegar con delay).
    
    Redirige al frontend de confirmación con los parámetros necesarios.
    """
    from fastapi.responses import RedirectResponse

    if pedido_id and status == "approved":
        pedido = db.query(models.Pedido).filter(models.Pedido.id == pedido_id).first()
        if pedido and pedido.estado != models.EstadoPedido.PAGADO:
            if payment_id:
                pedido.mp_payment_id = payment_id
                pedido.mp_status = "approved"
            pedido.estado = models.EstadoPedido.PAGADO
            db.commit()

    # Redirigir al frontend con el resultado
    mesa_id = None
    if pedido_id:
        pedido = db.query(models.Pedido).filter(models.Pedido.id == pedido_id).first()
        if pedido and pedido.mesa:
            mesa_id = pedido.mesa.numero

    url = f"/static/menu/index.html?confirmacion=true&status={status}&pedido_id={pedido_id or ''}"
    if mesa_id:
        url += f"&mesa={mesa_id}"

    return RedirectResponse(url=url)
