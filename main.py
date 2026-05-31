# main.py — Punto de entrada de MenuDigital
#
# Inicializa la aplicación FastAPI, registra los routers,
# configura los archivos estáticos y crea las tablas al iniciar.

import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from database import engine, Base

# Importar routers
from routers import admin, menu, pagos, qr

# Cargar variables de entorno
load_dotenv()

# --- Configuración de logging ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

DEBUG = os.getenv("DEBUG", "True").lower() == "true"


# ===========================================================================
# LIFESPAN — startup y shutdown
# ===========================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Contexto de ciclo de vida de la aplicación.
    En startup: crea las tablas de BD si no existen.
    En shutdown: se pueden liberar recursos si fuera necesario.
    """
    logger.info("🚀 Iniciando MenuDigital...")
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Tablas de BD verificadas/creadas.")
    yield
    logger.info("👋 MenuDigital detenido.")


# ===========================================================================
# INSTANCIA DE LA APLICACIÓN
# ===========================================================================

app = FastAPI(
    title="MenuDigital API",
    description=(
        "API REST para el sistema de menú digital con QR para restaurantes. "
        "Permite gestionar categorías, platos, pedidos y pagos vía Mercado Pago."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    debug=DEBUG,
)


# ===========================================================================
# MIDDLEWARE
# ===========================================================================

# CORS — En producción, reemplazar "*" con el dominio real del frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ===========================================================================
# ROUTERS DE API
# ===========================================================================

app.include_router(admin.router)
app.include_router(menu.router)
app.include_router(pagos.router)
app.include_router(qr.router)


# ===========================================================================
# ARCHIVOS ESTÁTICOS
# ===========================================================================

# Servir archivos de /static/admin y /static/menu como archivos estáticos
# html=True permite que index.html se sirva automáticamente en la raíz del directorio
app.mount("/static", StaticFiles(directory="static"), name="static")


# ===========================================================================
# RUTAS DE ACCESO DIRECTO AL FRONTEND
# ===========================================================================

@app.get("/admin", include_in_schema=False)
def panel_admin():
    """Redirige /admin al HTML del panel de administración."""
    return FileResponse("static/admin/index.html")


@app.get("/menu/{mesa_id}", include_in_schema=False)
def menu_publico(mesa_id: int):
    """
    Sirve el HTML del menú público para cualquier número de mesa.
    El JavaScript del frontend lee el mesa_id desde la URL.
    """
    return FileResponse("static/menu/index.html")


# ===========================================================================
# RAÍZ DE LA API
# ===========================================================================

@app.get("/", tags=["Estado"])
def raiz():
    """Endpoint de verificación de estado del servidor."""
    return {
        "app":     "MenuDigital",
        "version": "1.0.0",
        "estado":  "activo",
        "docs":    "/docs",
    }


@app.get("/health", tags=["Estado"])
def health_check():
    """Health check para herramientas de monitoreo y despliegue."""
    return {"status": "ok"}


# ===========================================================================
# MANEJADORES DE ERRORES GLOBALES
# ===========================================================================

@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"detail": f"Ruta no encontrada: {request.url.path}"}
    )


@app.exception_handler(500)
async def server_error_handler(request, exc):
    logger.error(f"Error interno en {request.url.path}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor. Revise los logs."}
    )


# ===========================================================================
# ENTRADA DIRECTA (uvicorn main:app)
# ===========================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", 8000)),
        reload=DEBUG,
        log_level="info",
    )
