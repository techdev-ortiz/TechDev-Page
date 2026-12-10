"""Contenido inicial del sitio (editable desde el panel)."""

from __future__ import annotations

DEFAULT_SERVICES = (
    {
        "title": "Sitios y aplicaciones web",
        "description": (
            "Diseñamos páginas y sistemas web rápidos, con diseño a medida, panel "
            "de administración y despliegue incluido. Funcionan igual de bien en el "
            "móvil que en el escritorio."
        ),
        "image_url": "",
        "link_url": "#contactos",
        "link_label": "Solicitar información",
        "sort_order": 1,
    },
    {
        "title": "Aplicaciones Android",
        "description": (
            "Creamos aplicaciones para Android conectadas a tus datos, listas para "
            "instalar y pensadas para el trabajo diario: pedidos, inventario, "
            "clientes o lo que tu negocio necesite."
        ),
        "image_url": "",
        "link_url": "#contactos",
        "link_label": "Solicitar información",
        "sort_order": 2,
    },
    {
        "title": "Bots de WhatsApp, Telegram y Discord",
        "description": (
            "Automatizamos la conversación con tus clientes: respuestas inmediatas, "
            "catálogos, pedidos, notificaciones y moderación de comunidades, sin "
            "estar pendiente del teléfono."
        ),
        "image_url": "",
        "link_url": "#contactos",
        "link_label": "Solicitar información",
        "sort_order": 3,
    },
    {
        "title": "Sistemas de automatización",
        "description": (
            "Conectamos tus herramientas para que las tareas repetitivas se hagan "
            "solas: reportes, respaldos, avisos, sincronización de datos y flujos de "
            "trabajo completos."
        ),
        "image_url": "",
        "link_url": "#contactos",
        "link_label": "Solicitar información",
        "sort_order": 4,
    },
)

DEFAULT_APPS = (
    {
        "tag": "Aplicación Android",
        "title": "Gestor de pedidos para tu negocio",
        "description": (
            "Controla pedidos, clientes y productos desde el móvil, con reportes "
            "diarios y sincronización automática cuando vuelve la conexión."
        ),
        "price": "Reservado",
        "contact_url": "",
        "sort_order": 1,
    },
    {
        "tag": "Bot de WhatsApp",
        "title": "Atención automática 24/7",
        "description": (
            "Responde preguntas frecuentes, muestra tu catálogo y toma pedidos "
            "incluso cuando no estás disponible."
        ),
        "price": "Consultar precio",
        "contact_url": "",
        "sort_order": 2,
    },
    {
        "tag": "Sistema web",
        "title": "Panel de inventario y ventas",
        "description": (
            "Consulta existencias, registra ventas y obtén reportes claros desde "
            "cualquier dispositivo, sin instalar nada."
        ),
        "price": "Consultar precio",
        "contact_url": "",
        "sort_order": 3,
    },
)

DEFAULT_POSTS = (
    {
        "tag": "Automatización",
        "title": "Cómo automatizar tareas repetitivas sin complicarte",
        "markdown": (
            "Automatizar no significa reemplazar a las personas: significa quitar de "
            "en medio todo lo que **se repite cada día** y dejar que el tiempo se "
            "dedique a lo importante.\n\n"
            "## Por dónde empezar\n\n"
            "Antes de escribir una sola línea de código, anota las tareas que más "
            "tiempo consumen. Casi siempre las primeras candidatas son las mismas:\n\n"
            "- copiar datos de una hoja a otra\n"
            "- enviar los mismos avisos cada mañana\n"
            "- preparar reportes que nadie lee completos\n\n"
            "Una regla sencilla: si una tarea ocurre *todas las semanas* y siempre "
            "sigue los mismos pasos, se puede automatizar.\n\n"
            "## Un ejemplo real\n\n"
            "Este pequeño script revisa un archivo de pedidos y avisa a quien "
            "corresponde cuando aparece uno nuevo. El texto que ves está escrito con "
            "`Markdown`, así que también puedes usar **negritas**, *cursivas* y "
            "código en línea.\n\n"
            "```python\n"
            "import json\n"
            "from pathlib import Path\n\n"
            "def pedidos_nuevos(ruta: str) -> list[dict]:\n"
            "    datos = json.loads(Path(ruta).read_text())\n"
            "    return [p for p in datos if p.get('estado') == 'nuevo']\n"
            "```\n\n"
            "> La mejor automatización es la que nadie tiene que recordar usar.\n\n"
            "Si quieres saber qué se puede automatizar en tu negocio, escríbenos y "
            "lo revisamos juntos."
        ),
        "sort_order": 1,
    },
    {
        "tag": "Consejos",
        "title": "Tres señales de que tu web necesita una revisión",
        "markdown": (
            "Una web no termina el día que se publica. Estas son las señales que "
            "vemos con más frecuencia:\n\n"
            "1. Tarda en abrir en el móvil.\n"
            "2. Los datos de contacto están escondidos o desactualizados.\n"
            "3. El contenido no se puede cambiar sin llamar a alguien.\n\n"
            "Cualquiera de las tres basta para perder clientes que ya estaban "
            "interesados. La buena noticia es que **todas tienen solución** y no "
            "hace falta rehacer todo desde cero."
        ),
        "sort_order": 2,
    },
)

DEFAULT_CONTACTS = {
    "phone": "+53 51258217",
    "email": "contacto@techdev.cu",
    "whatsapp": "+53 51258217",
    "telegram": "@techdev",
}

# Valores de ejemplo de versiones anteriores: se reemplazan por los reales.
LEGACY_CONTACTS = {
    "phone": "+53 5 555 1234",
    "whatsapp": "+53 5 555 1234",
}
