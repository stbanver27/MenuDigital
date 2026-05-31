# MenuDigital 🍽️

> **Sistema de menú digital con código QR para restaurantes, cafeterías y bares.**  
> Los clientes escanean el QR de su mesa, ven el menú interactivo, agregan al carrito y pagan con Mercado Pago — sin descargar ninguna app.

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.5-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## ✨ Características principales

### 🍴 Para clientes
- **Menú interactivo**: Visualiza platos, precios e imágenes en tiempo real
- **Carrito persistente**: Guarda tu selección en localStorage (no se pierde al recargar)
- **Diseño mobile-first**: Optimizado para pantallas de 375px en adelante
- **Pago seguro**: Integración con Mercado Pago Checkout Pro
- **Confirmación inmediata**: Recibe el número de pedido después del pago

### 👨‍💼 Para administradores
- **Panel intuitivo**: CRUD completo de categorías y platos
- **Gestión de pedidos**: Visualiza, actualiza estados (pendiente → en preparación → entregado → pagado)
- **Generación de QR**: Descarga códigos QR por mesa en PNG
- **Autenticación JWT**: Login seguro con contraseña hasheada
- **API REST documentada**: Swagger UI en `/docs`

### 🏗️ Para desarrolladores
- **Stack simple**: FastAPI + SQLAlchemy + JavaScript vanilla (sin dependencias innecesarias)
- **Base de datos flexible**: SQLite para desarrollo, PostgreSQL para producción (intercambiables)
- **Webhook ready**: Integración completa con notificaciones de Mercado Pago
- **Código comentado**: Todo en español, bien estructurado y fácil de mantener

---

## 📊 Stack tecnológico

| Componente | Tecnología | Versión |
|-----------|-----------|---------|
| **Backend** | FastAPI + Uvicorn | 0.115.5 |
| **ORM** | SQLAlchemy + SQLAlchemy | 2.0.36 |
| **BD (dev)** | SQLite | 3.x |
| **BD (prod)** | PostgreSQL | 12+ |
| **Frontend** | HTML5 + CSS3 + JS vanilla | ES6+ |
| **Autenticación** | JWT (python-jose) + bcrypt | 3.3.0 / 4.0.1 |
| **Pagos** | Mercado Pago SDK | 2.2.3 |
| **Códigos QR** | qrcode + Pillow | 8.0 / 11.0 |

---

## 🚀 Inicio rápido (5 minutos)

### 1️⃣ Requisitos previos
```bash
python --version  # 3.11+
pip --version     # 23+
```

### 2️⃣ Clonar y configurar
```bash
git clone https://github.com/tu-usuario/menudigital.git
cd menudigital

# Crear entorno virtual
python -m venv venv

# Activar (elegir según tu SO)
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate
```

### 3️⃣ Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4️⃣ Configurar variables de entorno
```bash
cp .env.example .env
# Edita .env solo si necesitas cambiar valores (para dev no es necesario)
```

### 5️⃣ Poblar base de datos con datos de ejemplo
```bash
python seed.py
```

Output esperado:
```
🌱 Iniciando seed de MenuDigital...
✅ Tablas creadas/verificadas.
✅ Admin creado: username='admin', password='admin123'
✅ Categoría creada: Entradas
✅ Categoría creada: Platos de fondo
... (13 platos + 10 mesas creadas)
✨ Seed completado exitosamente.
```

### 6️⃣ Iniciar servidor de desarrollo
```bash
uvicorn main:app --reload
```

O alternativamente:
```bash
python main.py
```

El servidor estará disponible en **http://localhost:8000** ✓

---

## 📍 URLs principales

### Cliente (menú público)
| URL | Descripción |
|-----|------------|
| `http://localhost:8000/menu/1` | Menú de la Mesa 1 (simular escaneo QR) |
| `http://localhost:8000/menu/2` | Menú de la Mesa 2 |
| `http://localhost:8000/menu/{mesa}` | Reemplaza `{mesa}` con número 1-10 |

### Administrador
| URL | Usuario | Contraseña |
|-----|---------|-----------|
| `http://localhost:8000/admin` | admin | admin123 |

### Documentación API
| URL | Descripción |
|-----|------------|
| `http://localhost:8000/docs` | Swagger UI (interactivo) |
| `http://localhost:8000/redoc` | ReDoc (documentación alternativa) |
| `http://localhost:8000/` | Estado de la API |
| `http://localhost:8000/health` | Health check |

---

## 📚 Endpoints principales de la API

### Autenticación admin
```bash
# Login
curl -X POST http://localhost:8000/admin/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# Respuesta:
# {
#   "access_token": "eyJhbGciOi...",
#   "token_type": "bearer",
#   "username": "admin"
# }
```

### Menú público
```bash
# Obtener menú completo de una mesa
curl http://localhost:8000/menu/1/platos

# Respuesta (JSON):
# {
#   "mesa": { "id": 1, "numero": 1, "nombre": "Mesa 1" },
#   "categorias": [
#     {
#       "id": 1,
#       "nombre": "Entradas",
#       "orden": 1,
#       "platos": [
#         { "id": 1, "nombre": "Ceviche de corvina", "precio": 7990, ... }
#       ]
#     }
#   ]
# }
```

### Crear pedido
```bash
curl -X POST http://localhost:8000/menu/pedido \
  -H "Content-Type: application/json" \
  -d '{
    "nombre_cliente": "Juan Pérez",
    "mesa_id": 1,
    "items": [
      {"plato_id": 1, "cantidad": 2},
      {"plato_id": 5, "cantidad": 1}
    ],
    "notas": "Sin cebolla"
  }'
```

### Panel admin (requiere token)
```bash
# Listar categorías
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/admin/categorias

# Listar platos
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/admin/platos

# Listar pedidos
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/admin/pedidos

# Generar QR de mesa 1
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/admin/qr/1 -o qr_mesa_1.png
```

---

## 🔄 Flujo completo de un pedido

```
┌─────────────────────────────────────────────────────────────┐
│ 1. CLIENTE ESCANEA QR                                        │
│    → Abre http://localhost:8000/menu/1 en su móvil          │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. VE MENÚ INTERACTIVO                                       │
│    → Categorías y platos activos con imágenes               │
│    → Precio en CLP                                           │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. AGREGA AL CARRITO (localStorage)                          │
│    → Puede agregar/quitar items sin perder progreso         │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│ 4. COMPLETA FORMULARIO                                       │
│    → Nombre del cliente                                      │
│    → Número de mesa (pre-cargado)                           │
│    → Notas especiales (opcional)                            │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│ 5. PRESIONA "PAGAR"                                          │
│    → POST /menu/pedido (crea pedido en BD con estado         │
│      "pendiente")                                            │
│    → POST /pagos/preferencia (genera preferencia MP)        │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│ 6. REDIRIGE A MERCADO PAGO                                   │
│    → Cliente completa pago en sandbox/producción             │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│ 7. WEBHOOK DE CONFIRMACIÓN                                   │
│    → POST /pagos/webhook (desde MP)                         │
│    → Actualiza estado a "pagado"                            │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│ 8. CONFIRMACIÓN AL CLIENTE                                   │
│    → Pantalla de éxito con número de pedido                 │
│    → Puede ver estado en panel admin                        │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔐 Configurar Mercado Pago (Sandbox/Pruebas)

> **Para desarrollo local**, no necesitas empresa ni cuenta verificada. Solo sigue estos pasos:

### 1. Crear cuenta en Mercado Pago
- Ve a [mercadopago.cl](https://mercadopago.cl) (o tu país)
- Regístrate con email y contraseña (gratuito)

### 2. Obtener credenciales sandbox
- Accede a tu [Dashboard de desarrollador](https://www.mercadopago.cl/developers/panel)
- En "Aplicaciones", crea una nueva app de prueba
- Copiar el **Access Token** que comienza con `TEST-`

### 3. Configurar en .env
```env
MP_ACCESS_TOKEN=TEST-0000000000000000-000000-xxxxxxxxxxxxx-000000000
```

### 4. Probar en sandbox
- Ve a http://localhost:8000/menu/1
- Agrega items al carrito y presiona "Pagar"
- Usa estas tarjetas de prueba:

| Tipo | Número | Vencimiento | CVV |
|------|--------|-------------|-----|
| VISA | 4111 1111 1111 1111 | 12/25 | 123 |
| Mastercard | 5555 5555 5555 4444 | 12/25 | 123 |

---

## 🗂️ Estructura del proyecto

```
menudigital/
├── main.py                     # Punto de entrada de FastAPI
├── database.py                 # Configuración SQLAlchemy
├── models.py                   # Modelos ORM (6 tablas)
├── schemas.py                  # Esquemas Pydantic (validación)
├── auth.py                     # JWT + bcrypt
├── seed.py                     # Script de datos de ejemplo
├── requirements.txt            # Dependencias Python
├── .env.example                # Template de variables
├── .gitignore                  # Archivos ignorados por Git
│
├── routers/
│   ├── admin.py               # CRUD admin + login JWT
│   ├── menu.py                # Menú público + pedidos
│   ├── pagos.py               # Mercado Pago + webhook
│   └── qr.py                  # Generación de QR
│
└── static/
    ├── admin/
    │   └── index.html         # SPA Panel de administración (dark theme)
    └── menu/
        └── index.html         # Menú público (light theme, mobile-first)
```

### Descripción de archivos clave

**models.py**: 6 modelos ORM
- `Admin`: Usuario administrador (username, password_hash)
- `Categoria`: Agrupa platos (nombre, orden, activa)
- `Plato`: Ítem del menú (nombre, precio, imagen_url, categoria_id)
- `Mesa`: Identificador físico (numero, nombre, activa)
- `Pedido`: Orden de cliente (estado, total, mesa_id, mp_preference_id)
- `ItemPedido`: Línea del pedido (plato_id, cantidad, precio_unitario)

**routers/admin.py** (362 líneas)
- POST `/admin/login` - Autenticación con JWT
- GET/POST/PUT/DELETE `/admin/categorias` - CRUD
- GET/POST/PUT/DELETE `/admin/platos` - CRUD
- GET/PATCH `/admin/pedidos` - Listar y cambiar estado
- POST `/admin/mesas` - CRUD

**routers/menu.py** (203 líneas)
- GET `/menu/{mesa_id}/platos` - Obtener menú para una mesa
- POST `/menu/pedido` - Crear nuevo pedido
- GET `/menu/pedido/{pedido_id}` - Consultar estado de pedido

**routers/pagos.py** (260 líneas)
- POST `/pagos/preferencia` - Crear preferencia Mercado Pago
- POST `/pagos/webhook` - Recibir notificaciones de pago
- GET `/pagos/retorno` - Retorno post-pago (respaldo)

**routers/qr.py** (142 líneas)
- GET `/admin/qr/{mesa_numero}` - Descargar QR PNG
- GET `/admin/qr/{mesa_numero}/preview` - Ver QR en navegador

---

## 🐘 Migración a PostgreSQL (Producción)

El proyecto está diseñado para soportar ambas bases de datos sin cambios de código.

### Pasos
1. Instalar PostgreSQL en tu servidor
2. Crear base de datos:
   ```sql
   CREATE DATABASE menudigital;
   ```
3. Cambiar en `.env`:
   ```env
   DATABASE_URL=postgresql://usuario:contraseña@localhost:5432/menudigital
   ```
4. Instalar driver Python:
   ```bash
   pip install psycopg2-binary
   ```
5. Ejecutar seed.py (creará tablas):
   ```bash
   python seed.py
   ```

¡Listo! SQLAlchemy maneja automáticamente las diferencias entre SQLite y PostgreSQL.

---

## 🚁 Deployment (Railway, Render, Heroku)

### Opción 1: Railway (recomendado)

```bash
# Instalar CLI
npm install -g @railway/cli

# Login
railway login

# Crear proyecto
railway init

# Configurar variables
railway variables set DATABASE_URL=postgresql://...
railway variables set SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
railway variables set MP_ACCESS_TOKEN=TEST-xxxxx
railway variables set APP_BASE_URL=https://tu-app.railway.app

# Deploy
railway up
```

### Opción 2: Render

1. Conectar repo de GitHub
2. Crear servicio Web
3. Build command: `pip install -r requirements.txt && python seed.py`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Agregar variables de entorno en dashboard
6. Deploy

### Opción 3: Heroku

```bash
# Instalar CLI
npm install -g heroku

# Login y crear app
heroku login
heroku create tu-app-name

# Agregar PostgreSQL
heroku addons:create heroku-postgresql:standard-0 --app tu-app-name

# Push
git push heroku main
```

---

## ⚠️ Notas de seguridad

### Desarrollo
- ✓ Usar `.env.example` como template
- ✓ `.env` debe estar en `.gitignore` (ya incluido)
- ✓ SQLite está bien para desarrollo local

### Producción
- ⚠️ **Cambiar `SECRET_KEY`** (generar con `python -c "import secrets; print(secrets.token_hex(32))"`)
- ⚠️ **Usar HTTPS** (Railway, Render y Heroku lo incluyen automáticamente)
- ⚠️ **Cambiar contraseña admin** (acceso directo a BD o agregar endpoint `/admin/cambiar-contraseña`)
- ⚠️ **Configurar CORS** en `main.py` con dominio específico (no `["*"]`)
- ⚠️ **Rate limiting** en endpoints públicos (`/menu/pedido`, `/pagos/webhook`)
- ⚠️ **Verificar firma del webhook** de Mercado Pago (`x-signature` header)

### Checklist pre-producción
```
[ ] SECRET_KEY es única y fuerte (32+ caracteres aleatorios)
[ ] DATABASE_URL apunta a PostgreSQL
[ ] MP_ACCESS_TOKEN es el token de producción (no TEST-)
[ ] APP_BASE_URL es tu dominio real
[ ] CORS está configurado con dominio específico
[ ] Contraseña admin ha sido cambiada
[ ] SSL/HTTPS está habilitado
[ ] Backups de BD están configurados
[ ] Logs están siendo recolectados
[ ] Rate limiting está en lugar
```

---

## 🐛 Troubleshooting

### "ModuleNotFoundError: No module named 'mercadopago'"
```bash
# Solución: reinstalar dependencias
pip install -r requirements.txt --force-reinstall
```

### "UnicodeEncodeError" en Windows (seed.py)
```bash
# Solución: ya está corregido en seed.py (agrega UTF-8 en Windows)
python seed.py
```

### Puerto 8000 ya está en uso
```bash
# Solución: cambiar puerto
uvicorn main:app --port 8001 --reload
```

### "Database locked" con SQLite
```bash
# Solución: SQLite tiene limitaciones con concurrencia
# Para desarrollo está bien; para producción usar PostgreSQL
```

### Webhook de Mercado Pago no llega
```
1. Verificar que APP_BASE_URL es accesible desde internet (no localhost)
2. Revisar logs en Mercado Pago dashboard
3. Usar webhook.site para testear webhooks localmente
```

### Admin no puede loguearse
```bash
# Regenerar admin:
python seed.py  # Limpia y regenera datos (cuidado con pedidos en prod!)

# O insertar directamente en BD:
# python -c "from models import Admin; from auth import hashear_password; \
#   db.add(Admin(username='nuevo', password_hash=hashear_password('contraseña'))); db.commit()"
```

---

## 📊 Datos de ejemplo incluidos

El script `seed.py` carga automáticamente:

### Categorías
- Entradas (Ceviche, empanadas, tabla de quesos)
- Platos de fondo (Lomo a lo pobre, salmón, pastel de choclo)
- Ensaladas (César, de la casa)
- Bebidas (Agua, jugos, cerveza artesanal)
- Postres (Leche asada, brownie)

### Total
- **13 platos** con imágenes de Unsplash (uso libre)
- **10 mesas** (Mesa 1 a Mesa 10)
- **Admin demo** (usuario: `admin`, contraseña: `admin123`)

---

## 🎯 Casos de uso

### Restaurante clásico
- Menú físico en cada mesa con QR impreso
- Clientes escanean y piden sin camarero
- Admin ve orden en tiempo real

### Cafetería
- QR en la barra o entrada
- Clientes hacen pedido desde el móvil
- Rápido para compras por takeaway

### Delivery/Catering
- Código QR en recibo
- Cliente consulta estado del pedido
- Integración con Mercado Pago para pagos

### Eventos (bodas, conferencias)
- Código QR en cada mesa
- Menú dinámico según evento
- Pagos centralizados

---

## 🤝 Contribuciones

Las contribuciones son bienvenidas! Para cambios importantes:

1. Fork el repositorio
2. Crea una rama (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

---

## 📄 Licencia

Este proyecto está bajo la licencia MIT. Ver archivo `LICENSE` para más detalles.

---

## 📞 Soporte

- 📧 Email: soporte@menudigital.com
- 🐛 Issues: [GitHub Issues](https://github.com/tu-usuario/menudigital/issues)
- 💬 Discussions: [GitHub Discussions](https://github.com/tu-usuario/menudigital/discussions)

---

## 🙌 Créditos

Desarrollado con ❤️ usando:
- [FastAPI](https://fastapi.tiangolo.com/)
- [SQLAlchemy](https://www.sqlalchemy.org/)
- [Mercado Pago](https://www.mercadopago.com.ar/)
- [qrcode](https://github.com/lincolnloop/python-qrcode)

Imágenes de [Unsplash](https://unsplash.com/) (uso libre)

---

## 🚀 Roadmap futuro

- [ ] Autenticación multi-admin con roles y permisos
- [ ] Upload de imágenes a servidor (S3/Cloudinary)
- [ ] Sistema de promociones y descuentos
- [ ] Reportes y analytics (ingresos, platos populares)
- [ ] Notificaciones en tiempo real (WebSocket)
- [ ] Integración con más métodos de pago (PayPal, Stripe)
- [ ] App móvil nativa (React Native)
- [ ] Soporte multi-idioma (i18n)
- [ ] Dark mode automático basado en hora
- [ ] Impresión de comandas en cocina

---

**Última actualización**: Mayo 2026  
**Versión**: 1.0.0  
**Estado**: Producción ready ✓
