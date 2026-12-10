# TechDev · Servicios, aplicaciones y blog

Webapp de una sola carga para promocionar los servicios de TechDev. Comparte el
encabezado y la barra de pestañas de **TechDev Deploy**, y carga el contenido por
AJAX sin recargar el navegador.

- **Sitio público:** `http://localhost:4300/`
- **Panel:** `http://localhost:4300/admin`
- **Salud del servicio:** `http://localhost:4300/health`

## Secciones

| Pestaña | Contenido |
| --- | --- |
| Servicios | Tarjetas con imagen, título, descripción y enlace de acceso. |
| Aplicaciones | Fichas con carrusel de imágenes, etiqueta de tipo, título, descripción en Markdown, precio y botón de contacto. **Ver más** abre la ficha completa. |
| Blog | Tarjetas con resumen y botón **Ver más**, que abre una ventana desde abajo con carrusel automático, título y texto completo en Markdown. |
| Contactos | Teléfono (abre un mensaje de texto listo), correo, WhatsApp y Telegram en tarjetas editables. |

El precio de una aplicación se escribe libremente en el panel, pero estos valores
tienen un significado especial: `0` se muestra en verde como **GRATIS**, dejarlo
vacío (o escribir «Reservado») se muestra en naranja como **RESERVADO** y `-1` en
gris como **AGOTADO**. Cualquier otro texto se muestra tal cual.

## Stack

| Capa | Tecnología |
| --- | --- |
| Backend | Python 3.11+ · FastAPI · Uvicorn |
| Plantillas | Jinja2 para el armazón de la página y el panel |
| Frontend | JavaScript vanilla (pestañas AJAX, carruseles, modal) + CSS propio |
| Persistencia | SQLite + carpeta de imágenes subidas |
| Dependencias | [uv](https://docs.astral.sh/uv/) (`pyproject.toml` + `uv.lock`) |
| Pruebas | pytest + httpx |
| Contenedores | Dockerfile multi-stage + docker compose (puerto 4300) |

## Desarrollo local

```bash
uv sync
export TECHDEV_PASSWORD=clave-local
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 4300
```

Si modificas dependencias:

```bash
uv add <paquete>
```

## Pruebas

```bash
uv run pytest
```

Las pruebas usan una base de datos temporal y cubren la API pública, el panel,
la autenticación, la subida de imágenes y el conversor Markdown.

## Despliegue con Docker (puerto 4300)

1. Crea el archivo de entorno:

   ```bash
   cp .env.example .env
   ```

2. Define al menos una contraseña segura:

   ```env
   TECHDEV_PASSWORD=una-clave-larga-y-segura
   APP_BASE_URL=https://tu-dominio.com
   PORT=4300
   ```

3. Levanta el servicio:

   ```bash
   docker compose up --build -d
   docker compose ps
   ```

4. Abre `http://localhost:4300/` y el panel en `http://localhost:4300/admin`.

El contenedor escucha en el puerto **4300** (`EXPOSE 4300`) y `docker compose`
lo publica en el mismo puerto salvo que cambies `PORT`. Para publicar el sitio
con un dominio (por ejemplo, delante de Nginx Proxy Manager) apunta el proxy al
puerto 4300 del servidor.

El volumen `techdev_data` guarda SQLite y las imágenes subidas, por lo que los
cambios del panel sobreviven a reinicios y rebuilds (`docker compose down -v`
sí borra los datos).

## SEO y verificación de Google

| Ajuste | Variable |
| --- | --- |
| URL canónica del sitio (canónicos, `robots.txt`, `sitemap.xml`, JSON-LD) | `TECHDEV_SITE_URL` (por defecto `https://techdev.cu`) |
| Código de verificación de Search Console | `GOOGLE_SITE_VERIFICATION` |
| Archivo con el código de verificación | `TECHDEV_GOOGLE_VERIFICATION_FILE` (por defecto `data/google-site-verification.txt`) |

El `meta` de verificación solo se escribe cuando hay un código. Páginas de
contenido indexables: `/servicios`, `/desarrollo-de-software-en-cuba`,
`/techdev-deploy` y `/contacto`; `/admin` y `/api/` quedan fuera de `robots.txt`.
La imagen para compartir es `app/static/img/og-techdev.jpg` (1200x630).

## Panel de administración

`/admin` pide la contraseña de `TECHDEV_PASSWORD`. Dentro puedes:

- **Servicios:** crear, editar, ordenar, ocultar y eliminar tarjetas; subir una
  imagen o indicar una URL; definir el enlace de acceso.
- **Aplicaciones:** etiqueta de tipo, título, descripción en Markdown (negrita,
  cursiva, monoespaciado, código, listas, citas y enlaces), precio (`0` GRATIS,
  vacío RESERVADO, `-1` AGOTADO), enlace de contacto opcional, hasta 8 imágenes
  en carrusel y visibilidad. La tarjeta muestra un resumen sin formato.
- **Blog:** publicar tarjetas con etiqueta, título, hasta 8 imágenes y una
  descripción en Markdown (negrita, cursiva, monoespaciado, código, listas,
  citas y enlaces). La tarjeta muestra un resumen; «Ver más» abre la ventana
  con el texto completo.
- **Contactos:** teléfono, correo, WhatsApp y Telegram. Los botones de contacto
  de las aplicaciones usan el WhatsApp configurado con el nombre del producto.

Las imágenes se validan por tipo y firma de archivo, con un máximo de 5 MB
(ajustable con `TECHDEV_MAX_UPLOAD_MB`). Mientras se suben, el panel muestra una
barra con el progreso de la transferencia.

## API

| Ruta | Uso |
| --- | --- |
| `GET /api/services` | Servicios visibles. |
| `GET /api/apps` | Aplicaciones visibles con imágenes, precio y enlace de contacto. |
| `GET /api/apps/{id}` | Aplicación completa con HTML Markdown, usada por la ventana «Ver más». |
| `GET /api/blog` | Publicaciones visibles con resumen. |
| `GET /api/blog/{id}` | Publicación completa con HTML Markdown. |
| `GET /api/contacts` | Tarjetas de contacto y enlaces directos. |
| `GET /health` | Estado del servicio. |
| `GET /media/{archivo}` | Imágenes subidas. |

El panel usa `/admin/api/*` con la cookie de sesión firmada.

## Estructura

```
.
├── app/
│   ├── main.py              # FastAPI, estáticos y cabeceras
│   ├── config.py            # variables de entorno
│   ├── db.py                # esquema SQLite
│   ├── store.py             # servicios, aplicaciones, blog y contactos
│   ├── seed.py              # contenido inicial de ejemplo
│   ├── markdown.py          # Markdown seguro para el blog y las aplicaciones
│   ├── security.py          # sesión, firma y anti fuerza bruta
│   ├── routers/
│   │   ├── site.py          # webapp y API pública
│   │   └── admin.py         # login, CRUD y subidas
│   ├── templates/           # index.html + admin/
│   └── static/              # css, js, fuentes e imágenes
├── tests/
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── uv.lock
```

## Seguridad

- Cambia `TECHDEV_PASSWORD` y define `TECHDEV_SESSION_SECRET` antes de publicar.
- Publica detrás de HTTPS y pasa las cabeceras `X-Forwarded-*`; Uvicorn arranca
  con `--proxy-headers`.
- El panel limita los intentos de acceso, usa cookie `HttpOnly`/`SameSite=Lax`
  y rechaza escrituras desde otros orígenes.
- El Markdown del blog y de las aplicaciones escapa todo el HTML y solo permite
  enlaces `http`, `https`, `mailto` y `tel`.
