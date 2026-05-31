#!/usr/bin/env python3
# seed.py — Carga datos de ejemplo en la base de datos para desarrollo/demo
#
# Uso:
#   python seed.py
#
# El script es idempotente: verifica antes de insertar para no duplicar datos.

import sys
import os
import io

# Configurar encoding UTF-8 para Windows
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from sqlalchemy.orm import Session
from database import engine, SessionLocal, Base
from models import Admin, Categoria, Plato, Mesa
from auth import hashear_password


def seed():
    """Función principal que crea todas las tablas e inserta datos de prueba."""
    
    print("🌱 Iniciando seed de MenuDigital...")
    
    # Crear todas las tablas si no existen
    Base.metadata.create_all(bind=engine)
    print("✅ Tablas creadas/verificadas.")

    db: Session = SessionLocal()

    try:
        # -----------------------------------------------------------------------
        # ADMIN por defecto
        # -----------------------------------------------------------------------
        if not db.query(Admin).filter(Admin.username == "admin").first():
            admin = Admin(
                username="admin",
                password_hash=hashear_password("admin123"),
                nombre="Administrador Demo",
                activo=True
            )
            db.add(admin)
            print("✅ Admin creado: username='admin', password='admin123'")
        else:
            print("⏭️  Admin ya existe, se omite.")

        # -----------------------------------------------------------------------
        # CATEGORÍAS
        # -----------------------------------------------------------------------
        categorias_data = [
            {"nombre": "Entradas",          "descripcion": "Para comenzar con buen pie",         "orden": 1},
            {"nombre": "Platos de fondo",   "descripcion": "Lo mejor de nuestra cocina",         "orden": 2},
            {"nombre": "Ensaladas",         "descripcion": "Frescas y nutritivas",               "orden": 3},
            {"nombre": "Bebidas",           "descripcion": "Frías y calientes",                  "orden": 4},
            {"nombre": "Postres",           "descripcion": "El dulce final que mereces",         "orden": 5},
        ]

        categorias_map = {}
        for cat_data in categorias_data:
            cat = db.query(Categoria).filter(Categoria.nombre == cat_data["nombre"]).first()
            if not cat:
                cat = Categoria(**cat_data)
                db.add(cat)
                db.flush()  # Para obtener el ID antes del commit
                print(f"✅ Categoría creada: {cat.nombre}")
            else:
                print(f"⏭️  Categoría '{cat.nombre}' ya existe.")
            categorias_map[cat_data["nombre"]] = cat

        # -----------------------------------------------------------------------
        # PLATOS
        # -----------------------------------------------------------------------
        # Imágenes de Unsplash (uso libre para demos)
        platos_data = [
            # Entradas
            {
                "nombre":       "Ceviche de corvina",
                "descripcion":  "Corvina fresca marinada en limón, cebolla morada, cilantro y ají amarillo.",
                "precio":       7990.0,
                "imagen_url":   "https://images.unsplash.com/photo-1535399831218-d5bd36d1a6b3?w=400",
                "categoria":    "Entradas",
                "destacado":    True,
            },
            {
                "nombre":       "Empanadas fritas (3 unidades)",
                "descripcion":  "Empanadas de pino tradicionales, doradas y crujientes.",
                "precio":       4500.0,
                "imagen_url":   "https://images.unsplash.com/photo-1628191081676-8f41faea14bc?w=400",
                "categoria":    "Entradas",
                "destacado":    False,
            },
            {
                "nombre":       "Tabla de quesos y fiambres",
                "descripcion":  "Selección de quesos artesanales, jamón serrano y tostadas.",
                "precio":       9500.0,
                "imagen_url":   "https://images.unsplash.com/photo-1615484477778-ca3b77940c25?w=400",
                "categoria":    "Entradas",
                "destacado":    False,
            },
            # Platos de fondo
            {
                "nombre":       "Lomo a lo pobre",
                "descripcion":  "Medallón de lomo liso, papas fritas, cebolla caramelizada y huevo frito.",
                "precio":       12990.0,
                "imagen_url":   "https://images.unsplash.com/photo-1544025162-d76694265947?w=400",
                "categoria":    "Platos de fondo",
                "destacado":    True,
            },
            {
                "nombre":       "Salmón a la plancha",
                "descripcion":  "Filete de salmón con salsa de alcaparras, arroz integral y verduras.",
                "precio":       14500.0,
                "imagen_url":   "https://images.unsplash.com/photo-1467003909585-2f8a72700288?w=400",
                "categoria":    "Platos de fondo",
                "destacado":    True,
            },
            {
                "nombre":       "Pastel de choclo",
                "descripcion":  "El clásico chileno con pino, pollo, aceitunas y huevo duro.",
                "precio":       10990.0,
                "imagen_url":   "https://images.unsplash.com/photo-1574894709920-11b28e7367e3?w=400",
                "categoria":    "Platos de fondo",
                "destacado":    False,
            },
            # Ensaladas
            {
                "nombre":       "Ensalada César",
                "descripcion":  "Lechuga romana, crutones, parmesano rallado y aderezo César casero.",
                "precio":       6500.0,
                "imagen_url":   "https://images.unsplash.com/photo-1546793665-c74683f339c1?w=400",
                "categoria":    "Ensaladas",
                "destacado":    False,
            },
            {
                "nombre":       "Ensalada de la casa",
                "descripcion":  "Mix de hojas verdes, tomate cherry, pepino, zanahoria y vinagreta.",
                "precio":       5500.0,
                "imagen_url":   "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=400",
                "categoria":    "Ensaladas",
                "destacado":    False,
            },
            # Bebidas
            {
                "nombre":       "Agua mineral (500ml)",
                "descripcion":  "Con o sin gas.",
                "precio":       1500.0,
                "imagen_url":   "https://images.unsplash.com/photo-1548839140-29a749e1cf4d?w=400",
                "categoria":    "Bebidas",
                "destacado":    False,
            },
            {
                "nombre":       "Jugo natural del día",
                "descripcion":  "Preparado al momento con frutas de temporada.",
                "precio":       3200.0,
                "imagen_url":   "https://images.unsplash.com/photo-1534353436294-0dbd4bdac845?w=400",
                "categoria":    "Bebidas",
                "destacado":    False,
            },
            {
                "nombre":       "Cerveza artesanal (330ml)",
                "descripcion":  "Rubia o roja, elaborada localmente.",
                "precio":       4500.0,
                "imagen_url":   "https://images.unsplash.com/photo-1608270586620-248524c67de9?w=400",
                "categoria":    "Bebidas",
                "destacado":    True,
            },
            # Postres
            {
                "nombre":       "Leche asada",
                "descripcion":  "El postre chileno por excelencia, cremoso y aromático.",
                "precio":       3500.0,
                "imagen_url":   "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=400",
                "categoria":    "Postres",
                "destacado":    False,
            },
            {
                "nombre":       "Brownie con helado",
                "descripcion":  "Brownie de chocolate amargo tibio con helado de vainilla.",
                "precio":       5200.0,
                "imagen_url":   "https://images.unsplash.com/photo-1564355808539-22fda35bed7e?w=400",
                "categoria":    "Postres",
                "destacado":    True,
            },
        ]

        for plato_data in platos_data:
            cat_nombre = plato_data.pop("categoria")
            categoria_obj = categorias_map.get(cat_nombre)

            if not categoria_obj:
                print(f"⚠️  Categoría '{cat_nombre}' no encontrada. Se omite plato.")
                continue

            existe = db.query(Plato).filter(Plato.nombre == plato_data["nombre"]).first()
            if not existe:
                plato = Plato(**plato_data, categoria_id=categoria_obj.id)
                db.add(plato)
                print(f"✅ Plato creado: {plato_data['nombre']}")
            else:
                print(f"⏭️  Plato '{plato_data['nombre']}' ya existe.")

        # -----------------------------------------------------------------------
        # MESAS
        # -----------------------------------------------------------------------
        for numero in range(1, 11):  # Mesas del 1 al 10
            if not db.query(Mesa).filter(Mesa.numero == numero).first():
                mesa = Mesa(numero=numero, nombre=f"Mesa {numero}")
                db.add(mesa)
                print(f"✅ Mesa {numero} creada.")

        # Commit final
        db.commit()
        print("\n✨ Seed completado exitosamente.")
        print("\n📋 Credenciales de acceso al panel admin:")
        print("   URL:       http://localhost:8000/admin")
        print("   Usuario:   admin")
        print("   Contraseña: admin123")

    except Exception as e:
        db.rollback()
        print(f"\n❌ Error durante el seed: {e}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    seed()
