# Guía de Despliegue Gratuito — Sistema Experto PTAR

Stack: **Frontend → Vercel | Backend → Render | Base de Datos → Neon (PostgreSQL)**

Esta guía asume cero experiencia previa. Sigue los pasos en orden.

---

## 1. Crear cuentas necesarias

1. **GitHub** (https://github.com) — sube aquí el código del proyecto (carpetas `backend/`, `frontend/`, `db/`).
2. **Neon** (https://neon.tech) — crea cuenta gratuita con tu email o GitHub.
3. **Render** (https://render.com) — crea cuenta gratuita con GitHub.
4. **Vercel** (https://vercel.com) — crea cuenta gratuita con GitHub.

---

## 2. Subir el código a GitHub

1. Crea un repositorio nuevo (ej. `ptar-sistema-experto`), público o privado.
2. Desde tu computador, dentro de la carpeta del proyecto:
   ```
   git init
   git add .
   git commit -m "Primer commit"
   git branch -M main
   git remote add origin https://github.com/TU_USUARIO/ptar-sistema-experto.git
   git push -u origin main
   ```

---

## 3. Base de Datos (Neon PostgreSQL)

1. Entra a Neon → "Create a project".
2. Elige nombre del proyecto (ej. `ptar`) y región más cercana.
3. Una vez creado, ve a "Connection Details" y copia la **Connection String** (formato `postgresql://usuario:password@host/dbname?sslmode=require`). Guárdala, la necesitarás en el paso 4.
4. Abre el "SQL Editor" de Neon, pega el contenido completo del archivo `db/schema.sql` y ejecútalo. Esto crea todas las tablas y carga los datos iniciales (variables, rangos, reglas, productos).
5. **Importante**: edita el usuario admin inicial. En el SQL Editor ejecuta (genera un hash real con bcrypt, o usa el endpoint de registro una vez el backend esté arriba — ver paso 6).

---

## 4. Backend (Render)

1. En Render → "New" → "Web Service".
2. Conecta tu repositorio de GitHub y selecciona la carpeta `backend` como "Root Directory".
3. Configuración:
   - **Environment**: Docker (Render detectará el `Dockerfile` en `backend/`).
   - **Region**: la más cercana a Neon.
   - **Instance Type**: Free.
4. En "Environment Variables" agrega:
   - `DATABASE_URL` = la connection string de Neon (paso 3.3)
   - `SECRET_KEY` = una cadena aleatoria larga (puedes generarla en https://djecrety.ir o con `openssl rand -hex 32`)
5. Click "Create Web Service". Espera el build (5-10 min la primera vez).
6. Una vez desplegado, Render te da una URL pública, ej. `https://ptar-backend.onrender.com`.
7. Verifica que funciona: abre `https://ptar-backend.onrender.com/health` → debe responder `{"status":"ok"}`.
8. Abre `https://ptar-backend.onrender.com/docs` (Swagger UI). Usa el endpoint `POST /auth/usuarios` o crea el primer usuario admin directamente: si la tabla `usuarios` ya tiene el admin con hash placeholder, primero genera un hash válido —recomendado: temporalmente comenta el `CHECK (rol IN...)` no es necesario, simplemente usa este truco:
   - Genera un hash bcrypt válido para tu contraseña usando cualquier generador online de bcrypt (costo 12).
   - En el SQL Editor de Neon, actualiza: `UPDATE usuarios SET password_hash='TU_HASH' WHERE email='admin@ptar.local';`
9. Prueba login en `/docs` → `POST /auth/login` con `admin@ptar.local` y tu contraseña.

> **Nota sobre plan gratuito de Render**: el servicio "duerme" tras ~15 min sin tráfico y demora ~30-60 segundos en despertar con la primera solicitud. Es normal.

---

## 5. Frontend (Vercel)

1. En Vercel → "Add New" → "Project".
2. Importa el repositorio de GitHub, selecciona la carpeta `frontend` como "Root Directory".
3. Framework Preset: Next.js (detectado automáticamente).
4. En "Environment Variables" agrega:
   - `NEXT_PUBLIC_API_URL` = la URL de tu backend en Render (ej. `https://ptar-backend.onrender.com`)
5. Click "Deploy". Espera 2-5 minutos.
6. Vercel te da una URL pública, ej. `https://ptar-sistema-experto.vercel.app`.

---

## 6. Configuración de CORS

En `backend/app/main.py`, el middleware CORS tiene `allow_origins=["*"]`. Para producción, reemplázalo por la URL real de tu frontend:

```python
allow_origins=["https://ptar-sistema-experto.vercel.app"]
```

Sube el cambio a GitHub; Render re-despliega automáticamente.

---

## 7. Dominio gratuito (opcional)

- Vercel asigna automáticamente un subdominio `.vercel.app` gratuito — no requiere configuración adicional.
- Si quieres un dominio propio gratuito tipo `.tk`/`.ml` (Freenom) o usar un subdominio gratuito de servicios como `is-a.dev` (para GitHub Pages/Vercel), puedes configurarlo en Vercel → Settings → Domains, apuntando los registros DNS según las instrucciones que Vercel muestra.

---

## 8. Verificación final

1. Abre la URL del frontend.
2. Inicia sesión con el usuario admin creado.
3. Ve a "Nuevo Análisis", ingresa valores de prueba (ej. pH=5.5, Turbidez=600, SST=120, SDT=800, Hierro=0.8).
4. Verifica que se genere el resultado con coagulante/floculante/oxidante/justificación.
5. Ve a "Historial" y confirma que el análisis aparece.
6. Descarga el PDF y el Excel del análisis.
7. Ve a "Dashboard" y confirma que las métricas se actualizan.

¡Listo! El sistema está desplegado y operativo.

---

## Resumen de URLs y costos

| Componente | Proveedor | Costo | Límite plan free |
|---|---|---|---|
| Frontend | Vercel | $0 | 100GB bandwidth/mes |
| Backend | Render | $0 | "duerme" tras inactividad, 750h/mes |
| Base de Datos | Neon | $0 | 0.5 GB storage, branching incluido |
