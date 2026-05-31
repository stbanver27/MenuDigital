# routers/qr.py — Generación y descarga de códigos QR por mesa
#
# El QR generado apunta a /menu/{mesa_numero}, que es la URL pública del menú.
# Se sirve como imagen PNG descargable directamente desde el panel admin.

import io
import os
import qrcode
from qrcode.image.pure import PyPNGImage

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from database import get_db
from auth import get_admin_actual
import models

router = APIRouter(prefix="/admin/qr", tags=["Códigos QR"])

APP_BASE_URL = os.getenv("APP_BASE_URL", "http://localhost:8000")


@router.get(
    "/{mesa_numero}",
    summary="Generar y descargar QR de una mesa",
    response_class=Response,
    responses={
        200: {
            "content": {"image/png": {}},
            "description": "Imagen PNG del código QR para la mesa solicitada."
        },
        404: {"description": "Mesa no encontrada."}
    }
)
def generar_qr_mesa(
    mesa_numero: int,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """
    Genera un código QR en formato PNG que apunta al menú de la mesa indicada.
    
    La URL embebida en el QR es: {APP_BASE_URL}/menu/{mesa_numero}
    
    El archivo se retorna como descarga directa (Content-Disposition: attachment),
    lo que permite guardarlo con un clic desde el panel admin.
    
    Parámetros:
        mesa_numero: Número de la mesa (no el ID interno, sino el número visible)
    """
    # Verificar que la mesa existe
    mesa = db.query(models.Mesa).filter(models.Mesa.numero == mesa_numero).first()
    if not mesa:
        raise HTTPException(
            status_code=404,
            detail=f"No existe una mesa con el número {mesa_numero}."
        )

    # URL que se codifica en el QR
    url_menu = f"{APP_BASE_URL}/menu/{mesa_numero}"

    # --- Generación del QR ---
    # error_correction=H: 30% de tolerancia a daños, recomendado para uso físico
    # box_size=10: tamaño en píxeles de cada módulo del QR
    # border=4: margen mínimo recomendado por la especificación QR
    qr = qrcode.QRCode(
        version=None,          # Versión automática según el contenido
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(url_menu)
    qr.make(fit=True)

    # Generar imagen con colores personalizados
    # fill_color="black", back_color="white" es lo más compatible con lectores QR
    img = qr.make_image(fill_color="black", back_color="white")

    # Serializar la imagen a bytes en memoria (sin escribir en disco)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    png_bytes = buffer.getvalue()

    # Nombre del archivo descargado
    nombre_archivo = f"qr_mesa_{mesa_numero}.png"

    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={
            "Content-Disposition": f'attachment; filename="{nombre_archivo}"',
            "Cache-Control": "no-cache",
        }
    )


@router.get(
    "/{mesa_numero}/preview",
    summary="Preview del QR en el navegador (no descarga)",
    response_class=Response,
    responses={
        200: {"content": {"image/png": {}}}
    }
)
def preview_qr_mesa(
    mesa_numero: int,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_admin_actual)
):
    """
    Igual que el endpoint de descarga pero con Content-Disposition: inline,
    para mostrar el QR en un <img> dentro del panel admin sin forzar descarga.
    """
    mesa = db.query(models.Mesa).filter(models.Mesa.numero == mesa_numero).first()
    if not mesa:
        raise HTTPException(status_code=404, detail=f"Mesa {mesa_numero} no encontrada.")

    url_menu = f"{APP_BASE_URL}/menu/{mesa_numero}"

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=4,
    )
    qr.add_data(url_menu)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    return Response(
        content=buffer.getvalue(),
        media_type="image/png",
        headers={"Cache-Control": "no-cache"},
    )
