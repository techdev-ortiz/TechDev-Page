"""Contenido editable de TechDev: servicios, aplicaciones, blog y contactos."""

from __future__ import annotations

import re
import sqlite3
from urllib.parse import quote, quote_plus

from .db import get_conn, utcnow
from .markdown import plain_text, render_markdown
from .seed import (
    DEFAULT_APPS,
    DEFAULT_CONTACTS,
    DEFAULT_POSTS,
    DEFAULT_SERVICES,
    LEGACY_CONTACTS,
)

CONTACT_KEYS = ("phone", "email", "whatsapp", "telegram")
CONTACT_LABELS = {
    "phone": "Teléfono",
    "email": "Correo",
    "whatsapp": "WhatsApp",
    "telegram": "Telegram",
}
CONTACT_HINTS = {
    "phone": "Escríbenos un mensaje y te respondemos.",
    "email": "Cuéntanos qué necesitas por escrito.",
    "whatsapp": "La vía más rápida para empezar.",
    "telegram": "Escríbenos y te respondemos pronto.",
}
CONTACT_ACTIONS = {
    "phone": "Escríbenos",
    "email": "Escribir",
    "whatsapp": "Abrir chat",
    "telegram": "Abrir chat",
}


SMS_MESSAGE = "Hola TechDev, quiero información sobre sus servicios."
PRICE_RESERVED = "RESERVADO"
PRICE_FREE = "GRATIS"
PRICE_SOLD_OUT = "AGOTADO"


# --------------------------------------------------------------------- utils
def _text(value: object, limit: int) -> str:
    return str(value or "").strip()[:limit]


def _sort_order(value: object) -> int:
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0


def _visible(value: object) -> int:
    return 1 if value else 0


def _clean_image(value: object) -> str:
    url = _text(value, 800)
    if not url:
        return ""
    if url.startswith(("/media/", "/static/", "http://", "https://")):
        return url
    return ""


def _clean_link(value: object) -> str:
    url = _text(value, 800)
    if not url:
        return ""
    if url.startswith(("#", "/")) and not url.startswith("//"):
        return url
    if url.startswith(("http://", "https://", "mailto:", "tel:")):
        return url
    return ""


def _price_info(value: object) -> tuple[str, str]:
    """Texto visible del precio y su estado: free, reserved, soldout o custom."""
    raw = _text(value, 60)
    if not raw:
        return PRICE_RESERVED, "reserved"
    if raw.lower() in {"reservado", "reservada"}:
        return PRICE_RESERVED, "reserved"
    try:
        amount = float(raw.lower().replace(",", ".").replace(" ", ""))
    except ValueError:
        return raw, "custom"
    if amount == 0:
        return PRICE_FREE, "free"
    if amount < 0:
        return PRICE_SOLD_OUT, "soldout"
    return raw, "custom"


def _clean_images(value: object, limit: int = 8) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    result: list[str] = []
    for raw in value:
        url = _clean_image(raw)
        if url and url not in result:
            result.append(url)
        if len(result) >= limit:
            break
    return result


def _images_map(scope: str, ids: list[int]) -> dict[int, list[str]]:
    if not ids:
        return {}
    placeholders = ",".join("?" for _ in ids)
    with get_conn() as conn:
        rows = conn.execute(
            f"""SELECT owner_id, url FROM images
                WHERE scope = ? AND owner_id IN ({placeholders})
                ORDER BY sort_order ASC, id ASC""",
            (scope, *ids),
        ).fetchall()
    result: dict[int, list[str]] = {item_id: [] for item_id in ids}
    for row in rows:
        result[row["owner_id"]].append(row["url"])
    return result


def _replace_images(
    conn: sqlite3.Connection, scope: str, owner_id: int, urls: list[str]
) -> None:
    conn.execute(
        "DELETE FROM images WHERE scope = ? AND owner_id = ?", (scope, owner_id)
    )
    if urls:
        conn.executemany(
            "INSERT INTO images (scope, owner_id, url, sort_order) VALUES (?, ?, ?, ?)",
            [(scope, owner_id, url, index) for index, url in enumerate(urls)],
        )


# ------------------------------------------------------------------ contactos
def _contact_href(key: str, value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    if key == "phone":
        digits = re.sub(r"[^\d+]", "", value)
        return f"sms:{digits}?body={quote(SMS_MESSAGE)}" if digits else ""
    if key == "email":
        return f"mailto:{value}"
    if key == "whatsapp":
        digits = re.sub(r"\D", "", value)
        return f"https://wa.me/{digits}" if digits else ""
    if key == "telegram":
        handle = value.lstrip("@").strip()
        handle = re.sub(r"^https?://t\.me/", "", handle, flags=re.IGNORECASE)
        return f"https://t.me/{handle}" if handle else ""
    return ""


def get_contacts_raw() -> dict[str, str]:
    with get_conn() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    stored = {row["key"]: row["value"] for row in rows}
    return {
        key: stored.get(f"contact.{key}", DEFAULT_CONTACTS.get(key, ""))
        for key in CONTACT_KEYS
    }


def save_contacts(values: dict[str, object]) -> dict[str, str]:
    cleaned = {
        key: _text(values.get(key), 120) for key in CONTACT_KEYS
    }
    with get_conn() as conn:
        for key, value in cleaned.items():
            conn.execute(
                """INSERT INTO settings (key, value) VALUES (?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
                (f"contact.{key}", value),
            )
    return get_contacts_raw()


def contact_cards() -> list[dict]:
    raw = get_contacts_raw()
    cards = []
    for key in CONTACT_KEYS:
        value = raw[key]
        cards.append(
            {
                "key": key,
                "label": CONTACT_LABELS[key],
                "hint": CONTACT_HINTS[key],
                "action": CONTACT_ACTIONS[key],
                "value": value or "Sin definir",
                "href": _contact_href(key, value),
                "external": key in ("whatsapp", "telegram"),
            }
        )
    return cards


def whatsapp_href(number: str | None = None, message: str = "") -> str:
    if number is None:
        number = get_contacts_raw()["whatsapp"]
    digits = re.sub(r"\D", "", number or "")
    if not digits:
        return ""
    href = f"https://wa.me/{digits}"
    if message:
        href += f"?text={quote_plus(message)}"
    return href


# ------------------------------------------------------------------ servicios
def list_services(include_hidden: bool = False) -> list[dict]:
    query = "SELECT * FROM services"
    if not include_hidden:
        query += " WHERE visible = 1"
    query += " ORDER BY sort_order ASC, id ASC"
    with get_conn() as conn:
        rows = conn.execute(query).fetchall()
    return [
        {
            "id": row["id"],
            "title": row["title"],
            "description": row["description"],
            "image_url": row["image_url"],
            "link_url": row["link_url"],
            "link_label": row["link_label"] or "Ver más",
            "visible": bool(row["visible"]),
            "sort_order": row["sort_order"],
        }
        for row in rows
    ]


def get_service(service_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM services WHERE id = ?", (service_id,)
        ).fetchone()
    return dict(row) if row else None


def create_service(data: dict) -> int:
    with get_conn() as conn:
        cursor = conn.execute(
            """INSERT INTO services
               (title, description, image_url, link_url, link_label, sort_order,
                visible, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                _text(data.get("title"), 120),
                _text(data.get("description"), 1200),
                _clean_image(data.get("image_url")),
                _clean_link(data.get("link_url")),
                _text(data.get("link_label"), 60),
                _sort_order(data.get("sort_order")),
                _visible(data.get("visible", True)),
                utcnow(),
            ),
        )
        return int(cursor.lastrowid)


def update_service(service_id: int, data: dict) -> bool:
    if not get_service(service_id):
        return False
    with get_conn() as conn:
        cursor = conn.execute(
            """UPDATE services SET
                 title = ?, description = ?, image_url = ?, link_url = ?,
                 link_label = ?, sort_order = ?, visible = ?
               WHERE id = ?""",
            (
                _text(data.get("title"), 120),
                _text(data.get("description"), 1200),
                _clean_image(data.get("image_url")),
                _clean_link(data.get("link_url")),
                _text(data.get("link_label"), 60),
                _sort_order(data.get("sort_order")),
                _visible(data.get("visible", True)),
                service_id,
            ),
        )
        return cursor.rowcount > 0


def delete_service(service_id: int) -> bool:
    with get_conn() as conn:
        cursor = conn.execute("DELETE FROM services WHERE id = ?", (service_id,))
        return cursor.rowcount > 0


# --------------------------------------------------------------- aplicaciones
def list_apps(include_hidden: bool = False) -> list[dict]:
    query = "SELECT * FROM apps"
    if not include_hidden:
        query += " WHERE visible = 1"
    query += " ORDER BY sort_order ASC, id ASC"
    with get_conn() as conn:
        rows = conn.execute(query).fetchall()
    ids = [row["id"] for row in rows]
    images = _images_map("app", ids)
    whatsapp = get_contacts_raw()["whatsapp"]
    return [
        _app_item(row, images.get(row["id"], []), whatsapp)
        for row in rows
    ]


def _app_item(row: sqlite3.Row, images: list[str], whatsapp: str) -> dict:
    override = _text(row["contact_url"], 800)
    href = override or whatsapp_href(
        whatsapp, f"Hola TechDev, me interesa «{row['title']}»."
    )
    price_display, price_state = _price_info(row["price"])
    return {
        "id": row["id"],
        "tag": row["tag"],
        "title": row["title"],
        "description": row["description"],
        "excerpt": plain_text(row["description"], 190),
        "price": row["price"],
        "price_display": price_display,
        "price_state": price_state,
        "contact_url": override,
        "contact_href": href or "#contactos",
        "contact_external": href.startswith(("http://", "https://")),
        "images": images,
        "visible": bool(row["visible"]),
        "sort_order": row["sort_order"],
    }


def get_public_app(app_id: int) -> dict | None:
    """Aplicación visible con su descripción en HTML, para la ventana «Ver más»."""
    for item in list_apps():
        if item["id"] == app_id:
            item["html"] = render_markdown(item["description"])
            return item
    return None


def get_app(app_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM apps WHERE id = ?", (app_id,)).fetchone()
    if not row:
        return None
    item = dict(row)
    item["images"] = _images_map("app", [app_id]).get(app_id, [])
    return item


def create_app(data: dict) -> int:
    images = _clean_images(data.get("images"))
    with get_conn() as conn:
        cursor = conn.execute(
            """INSERT INTO apps
               (tag, title, description, price, contact_url, sort_order, visible,
                created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                _text(data.get("tag"), 60),
                _text(data.get("title"), 120),
                _text(data.get("description"), 20000),
                _text(data.get("price"), 60),
                _clean_image(data.get("contact_url")),
                _sort_order(data.get("sort_order")),
                _visible(data.get("visible", True)),
                utcnow(),
            ),
        )
        app_id = int(cursor.lastrowid)
        _replace_images(conn, "app", app_id, images)
        return app_id


def update_app(app_id: int, data: dict) -> bool:
    if not get_app(app_id):
        return False
    images = _clean_images(data.get("images"))
    with get_conn() as conn:
        cursor = conn.execute(
            """UPDATE apps SET
                 tag = ?, title = ?, description = ?, price = ?, contact_url = ?,
                 sort_order = ?, visible = ?
               WHERE id = ?""",
            (
                _text(data.get("tag"), 60),
                _text(data.get("title"), 120),
                _text(data.get("description"), 20000),
                _text(data.get("price"), 60),
                _clean_image(data.get("contact_url")),
                _sort_order(data.get("sort_order")),
                _visible(data.get("visible", True)),
                app_id,
            ),
        )
        _replace_images(conn, "app", app_id, images)
        return cursor.rowcount > 0


def delete_app(app_id: int) -> bool:
    with get_conn() as conn:
        conn.execute("DELETE FROM images WHERE scope = 'app' AND owner_id = ?", (app_id,))
        cursor = conn.execute("DELETE FROM apps WHERE id = ?", (app_id,))
        return cursor.rowcount > 0


# ----------------------------------------------------------------------- blog
def list_posts(include_hidden: bool = False) -> list[dict]:
    query = "SELECT * FROM posts"
    if not include_hidden:
        query += " WHERE visible = 1"
    query += " ORDER BY sort_order ASC, id ASC"
    with get_conn() as conn:
        rows = conn.execute(query).fetchall()
    ids = [row["id"] for row in rows]
    images = _images_map("post", ids)
    return [
        {
            "id": row["id"],
            "tag": row["tag"],
            "title": row["title"],
            "markdown": row["markdown"],
            "excerpt": plain_text(row["markdown"], 190),
            "images": images.get(row["id"], []),
            "visible": bool(row["visible"]),
            "sort_order": row["sort_order"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def public_posts() -> list[dict]:
    """Listado del blog sin el Markdown completo: la tarjeta solo usa el resumen."""
    return [
        {key: post[key] for key in ("id", "tag", "title", "excerpt", "images")}
        for post in list_posts()
    ]


def get_post(post_id: int, include_hidden: bool = False) -> dict | None:
    query = "SELECT * FROM posts WHERE id = ?"
    params: tuple = (post_id,)
    if not include_hidden:
        query += " AND visible = 1"
    with get_conn() as conn:
        row = conn.execute(query, params).fetchone()
    if not row:
        return None
    images = _images_map("post", [post_id]).get(post_id, [])
    return {
        "id": row["id"],
        "tag": row["tag"],
        "title": row["title"],
        "markdown": row["markdown"],
        "html": render_markdown(row["markdown"]),
        "excerpt": plain_text(row["markdown"], 190),
        "images": images,
        "visible": bool(row["visible"]),
        "sort_order": row["sort_order"],
        "created_at": row["created_at"],
    }


def create_post(data: dict) -> int:
    images = _clean_images(data.get("images"))
    with get_conn() as conn:
        cursor = conn.execute(
            """INSERT INTO posts
               (tag, title, markdown, sort_order, visible, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                _text(data.get("tag"), 60),
                _text(data.get("title"), 120),
                _text(data.get("markdown"), 20000),
                _sort_order(data.get("sort_order")),
                _visible(data.get("visible", True)),
                utcnow(),
            ),
        )
        post_id = int(cursor.lastrowid)
        _replace_images(conn, "post", post_id, images)
        return post_id


def update_post(post_id: int, data: dict) -> bool:
    if not get_post(post_id, include_hidden=True):
        return False
    images = _clean_images(data.get("images"))
    with get_conn() as conn:
        cursor = conn.execute(
            """UPDATE posts SET
                 tag = ?, title = ?, markdown = ?, sort_order = ?, visible = ?
               WHERE id = ?""",
            (
                _text(data.get("tag"), 60),
                _text(data.get("title"), 120),
                _text(data.get("markdown"), 20000),
                _sort_order(data.get("sort_order")),
                _visible(data.get("visible", True)),
                post_id,
            ),
        )
        _replace_images(conn, "post", post_id, images)
        return cursor.rowcount > 0


def delete_post(post_id: int) -> bool:
    with get_conn() as conn:
        conn.execute(
            "DELETE FROM images WHERE scope = 'post' AND owner_id = ?", (post_id,)
        )
        cursor = conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))
        return cursor.rowcount > 0


# ------------------------------------------------------------ datos del panel
def admin_data() -> dict:
    return {
        "services": list_services(include_hidden=True),
        "apps": list_apps(include_hidden=True),
        "posts": list_posts(include_hidden=True),
        "contacts": get_contacts_raw(),
    }


def seed_defaults() -> None:
    """Siembra contenido de ejemplo solo cuando cada sección está vacía."""
    with get_conn() as conn:
        if conn.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
            conn.executemany(
                """INSERT INTO services
                   (title, description, image_url, link_url, link_label, sort_order,
                    visible, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, 1, ?)""",
                [
                    (
                        item["title"],
                        item["description"],
                        item["image_url"],
                        item["link_url"],
                        item["link_label"],
                        item["sort_order"],
                        utcnow(),
                    )
                    for item in DEFAULT_SERVICES
                ],
            )

        if conn.execute("SELECT COUNT(*) FROM apps").fetchone()[0] == 0:
            conn.executemany(
                """INSERT INTO apps
                   (tag, title, description, price, contact_url, sort_order, visible,
                    created_at)
                   VALUES (?, ?, ?, ?, ?, ?, 1, ?)""",
                [
                    (
                        item["tag"],
                        item["title"],
                        item["description"],
                        item["price"],
                        item["contact_url"],
                        item["sort_order"],
                        utcnow(),
                    )
                    for item in DEFAULT_APPS
                ],
            )

        if conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0] == 0:
            conn.executemany(
                """INSERT INTO posts
                   (tag, title, markdown, sort_order, visible, created_at)
                   VALUES (?, ?, ?, ?, 1, ?)""",
                [
                    (
                        item["tag"],
                        item["title"],
                        item["markdown"],
                        item["sort_order"],
                        utcnow(),
                    )
                    for item in DEFAULT_POSTS
                ],
            )

        existing = {row["key"] for row in conn.execute("SELECT key FROM settings")}
        for key, value in DEFAULT_CONTACTS.items():
            setting_key = f"contact.{key}"
            if setting_key not in existing:
                conn.execute(
                    "INSERT INTO settings (key, value) VALUES (?, ?)",
                    (setting_key, value),
                )

        # Sustituye los contactos de ejemplo por los datos reales de TechDev.
        for key, placeholder in LEGACY_CONTACTS.items():
            conn.execute(
                "UPDATE settings SET value = ? WHERE key = ? AND value = ?",
                (DEFAULT_CONTACTS[key], f"contact.{key}", placeholder),
            )
