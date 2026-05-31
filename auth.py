# auth.py — Utilidades de autenticación JWT para el panel de administración
#
# Usa python-jose para la firma/verificación de tokens y passlib[bcrypt]
# para el hashing seguro de contraseñas.

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from database import get_db
import models

# --- Configuración ---
SECRET_KEY      = os.getenv("SECRET_KEY", "cambia_esta_clave_en_produccion_URGENTE")
ALGORITHM       = "HS256"
# Duración del token: 8 horas por defecto, configurable vía .env
ACCESS_TOKEN_EXPIRE_HOURS = int(os.getenv("ACCESS_TOKEN_EXPIRE_HOURS", "8"))

# Contexto de hashing — bcrypt con factor de costo por defecto (12 rondas)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# El tokenUrl apunta al endpoint de login del router admin
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/admin/login")


# ===========================================================================
# FUNCIONES DE CONTRASEÑA
# ===========================================================================

def verificar_password(password_plano: str, password_hash: str) -> bool:
    """Compara una contraseña en texto plano contra su hash almacenado."""
    return pwd_context.verify(password_plano, password_hash)


def hashear_password(password: str) -> str:
    """Genera el hash bcrypt de una contraseña en texto plano."""
    return pwd_context.hash(password)


# ===========================================================================
# FUNCIONES DE TOKEN JWT
# ===========================================================================

def crear_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Genera un JWT firmado con los datos proporcionados.
    
    Args:
        data:           Payload a incluir en el token (ej: {"sub": "admin"})
        expires_delta:  Tiempo de vida personalizado. Si None, usa el valor de config.
    
    Returns:
        Token JWT como string.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verificar_token(token: str) -> Optional[str]:
    """
    Decodifica y valida un JWT.
    
    Returns:
        El username (campo 'sub') si el token es válido, None en caso contrario.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        return username
    except JWTError:
        return None


# ===========================================================================
# DEPENDENCIA DE FASTAPI — Admin autenticado
# ===========================================================================

def get_admin_actual(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> models.Admin:
    """
    Dependencia de FastAPI que extrae y valida el admin autenticado.
    Se inyecta en cualquier endpoint del panel admin que requiera autenticación.
    
    Raises:
        HTTPException 401: Si el token es inválido, expirado o el admin no existe/está inactivo.
    """
    credenciales_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar las credenciales. Inicie sesión nuevamente.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    username = verificar_token(token)
    if not username:
        raise credenciales_exception

    admin = db.query(models.Admin).filter(
        models.Admin.username == username,
        models.Admin.activo == True
    ).first()

    if not admin:
        raise credenciales_exception

    return admin
