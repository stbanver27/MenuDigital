# database.py — Configuración de la conexión y sesión de base de datos
# Utiliza SQLAlchemy con SQLite para el entorno de desarrollo/demo.
# Para migrar a PostgreSQL, basta con cambiar DATABASE_URL en el .env.

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

# URL de conexión: SQLite por defecto, overrideable con la variable de entorno
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./menudigital.db")

# --- Motor de base de datos ---
# check_same_thread=False es necesario solo para SQLite en contextos async/multi-hilo.
# Con PostgreSQL, este parámetro se ignora (o se omite directamente).
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    # echo=True  # Descomentar para ver queries SQL en consola (útil para debug)
)

# --- Fábrica de sesiones ---
# autocommit=False: los cambios deben confirmarse explícitamente con session.commit()
# autoflush=False: evita flushes automáticos que pueden causar errores en lecturas parciales
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# --- Clase base para los modelos ORM ---
class Base(DeclarativeBase):
    """
    Clase base declarativa para todos los modelos SQLAlchemy del proyecto.
    Todos los modelos deben heredar de esta clase.
    """
    pass


# --- Dependencia de FastAPI para inyección de sesión ---
def get_db():
    """
    Generador que provee una sesión de base de datos por request.
    Garantiza que la sesión se cierre correctamente al finalizar cada request,
    incluso si ocurre una excepción (patrón context manager implícito de FastAPI).
    
    Uso en un endpoint:
        @router.get("/ruta")
        def mi_endpoint(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
