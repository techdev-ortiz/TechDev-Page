"""Pruebas del panel de administración."""

from __future__ import annotations

import base64

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def test_admin_requires_session(client):
    assert client.get("/admin", follow_redirects=False).status_code == 303
    assert client.get("/admin/api/data").status_code == 401
    assert client.post("/admin/api/services", json={"title": "X"}).status_code == 401


def test_login_page_has_email_only(client):
    page = client.get("/admin/login")
    assert page.status_code == 200
    assert 'name="email"' in page.text
    assert 'type="password"' not in page.text
    assert "Iniciar sesión" in page.text


def test_unknown_email_gets_same_answer(client, outbox):
    response = client.post(
        "/admin/login", data={"email": "otro@example.com"}, follow_redirects=False
    )
    assert response.status_code == 303
    assert "step=code" in response.headers["location"]
    assert "sent=1" in response.headers["location"]
    assert outbox == []


def test_code_flow_creates_long_session(client, outbox):
    response = client.post(
        "/admin/login", data={"email": "dueno@example.com"}, follow_redirects=False
    )
    assert "step=code" in response.headers["location"]
    assert len(outbox) == 1
    assert outbox[0][1].isdigit() and len(outbox[0][1]) == 6

    verified = client.post(
        "/admin/login/code",
        data={"email": "dueno@example.com", "code": outbox[0][1]},
        follow_redirects=False,
    )
    assert verified.status_code == 303
    assert verified.headers["location"] == "/admin"
    cookie = verified.headers["set-cookie"].lower()
    assert "max-age=31536000" in cookie
    assert "httponly" in cookie
    assert client.get("/admin").status_code == 200


def test_code_is_single_use(client, outbox):
    client.post("/admin/login", data={"email": "dueno@example.com"}, follow_redirects=False)
    code = outbox[0][1]
    first = client.post(
        "/admin/login/code",
        data={"email": "dueno@example.com", "code": code},
        follow_redirects=False,
    )
    assert first.headers["location"] == "/admin"
    client.post("/admin/logout", follow_redirects=False)
    second = client.post(
        "/admin/login/code",
        data={"email": "dueno@example.com", "code": code},
        follow_redirects=False,
    )
    assert "error=used" in second.headers["location"]
    assert client.get("/admin/api/data").status_code == 401


def test_code_locks_after_five_attempts(client, outbox):
    client.post("/admin/login", data={"email": "dueno@example.com"}, follow_redirects=False)
    code = outbox[0][1]
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        response = client.post(
            "/admin/login/code",
            data={"email": "dueno@example.com", "code": wrong},
            follow_redirects=False,
        )
    assert "error=locked" in response.headers["location"]
    good = client.post(
        "/admin/login/code",
        data={"email": "dueno@example.com", "code": code},
        follow_redirects=False,
    )
    assert "error=locked" in good.headers["location"]


def test_code_expires_after_ten_minutes(client, outbox):
    from app.db import get_conn

    client.post("/admin/login", data={"email": "dueno@example.com"}, follow_redirects=False)
    code = outbox[0][1]
    with get_conn() as conn:
        conn.execute("UPDATE login_codes SET expires_at = expires_at - 601")
    response = client.post(
        "/admin/login/code",
        data={"email": "dueno@example.com", "code": code},
        follow_redirects=False,
    )
    assert "error=expired" in response.headers["location"]
    assert client.get("/admin/api/data").status_code == 401


def test_send_rate_limited_per_email(client, outbox):
    for _ in range(3):
        client.post("/admin/login", data={"email": "dueno@example.com"}, follow_redirects=False)
    assert len(outbox) == 3
    blocked = client.post(
        "/admin/login", data={"email": "dueno@example.com"}, follow_redirects=False
    )
    assert "error=limit" in blocked.headers["location"]
    assert len(outbox) == 3


def test_send_rate_limited_per_ip(client, outbox):
    for index in range(3):
        client.post(
            "/admin/login",
            data={"email": f"otro{index}@example.com"},
            follow_redirects=False,
        )
    assert outbox == []
    blocked = client.post(
        "/admin/login", data={"email": "dueno@example.com"}, follow_redirects=False
    )
    assert "error=limit" in blocked.headers["location"]
    assert outbox == []


def test_login_and_logout(admin):
    assert admin.get("/admin").status_code == 200
    assert admin.get("/admin").text.count("data-upload-progress") == 3
    data = admin.get("/admin/api/data").json()
    assert len(data["services"]) == 4
    assert "whatsapp" in data["contacts"]

    logout = admin.post("/admin/logout", follow_redirects=False)
    assert logout.status_code == 303
    assert admin.get("/admin/api/data").status_code == 401


def test_create_update_delete_service(admin, service_payload):
    created = admin.post("/admin/api/services", json=service_payload)
    assert created.status_code == 201
    service_id = created.json()["id"]

    public = admin.get("/api/services").json()["services"]
    assert any(item["id"] == service_id for item in public)

    service_payload["title"] = "Automatización avanzada"
    service_payload["sort_order"] = 0
    updated = admin.put(f"/admin/api/services/{service_id}", json=service_payload)
    assert updated.status_code == 200
    assert admin.get("/api/services").json()["services"][0]["title"] == "Automatización avanzada"

    deleted = admin.delete(f"/admin/api/services/{service_id}")
    assert deleted.status_code == 200
    assert all(item["id"] != service_id for item in admin.get("/api/services").json()["services"])


def test_hidden_service_is_not_public(admin, service_payload):
    service_payload["visible"] = False
    service_id = admin.post("/admin/api/services", json=service_payload).json()["id"]
    public_ids = [item["id"] for item in admin.get("/api/services").json()["services"]]
    admin_ids = [item["id"] for item in admin.get("/admin/api/data").json()["services"]]
    assert service_id not in public_ids
    assert service_id in admin_ids


def test_service_requires_title(admin):
    response = admin.post("/admin/api/services", json={"title": "   "})
    assert response.status_code == 400


def test_create_app_with_ordered_images(admin, app_payload):
    created = admin.post("/admin/api/apps", json=app_payload)
    assert created.status_code == 201
    app_id = created.json()["id"]

    apps = admin.get("/api/apps").json()["apps"]
    app = next(item for item in apps if item["id"] == app_id)
    assert app["price"] == "Reservado"
    assert app["images"] == app_payload["images"]
    assert app["tag"] == "Bot de Discord"


def test_update_app_images_replaces_them(admin, app_payload):
    app_id = admin.post("/admin/api/apps", json=app_payload).json()["id"]
    app_payload["images"] = ["https://example.com/nueva.jpg"]
    app_payload["price"] = "25 USD"
    assert admin.put(f"/admin/api/apps/{app_id}", json=app_payload).status_code == 200
    app = next(item for item in admin.get("/api/apps").json()["apps"] if item["id"] == app_id)
    assert app["images"] == ["https://example.com/nueva.jpg"]
    assert app["price"] == "25 USD"


def test_app_price_states(admin):
    cases = (
        ("0", "GRATIS", "free"),
        ("", "RESERVADO", "reserved"),
        ("Reservado", "RESERVADO", "reserved"),
        ("-1", "AGOTADO", "soldout"),
        ("25 USD", "25 USD", "custom"),
    )
    for raw, display, state in cases:
        payload = {
            "tag": "Prueba",
            "title": f"Aplicación {raw}",
            "description": "Descripción",
            "price": raw,
            "contact_url": "",
            "sort_order": 0,
            "visible": True,
            "images": [],
        }
        app_id = admin.post("/admin/api/apps", json=payload).json()["id"]
        app = next(
            item for item in admin.get("/api/apps").json()["apps"] if item["id"] == app_id
        )
        assert app["price_display"] == display
        assert app["price_state"] == state


def test_app_markdown_is_rendered_and_escaped(admin, app_payload):
    app_payload["description"] = (
        "**Rápido** y *seguro*.\n\n- uno\n- dos\n\n<img src=x onerror=alert(1)>"
    )
    app_id = admin.post("/admin/api/apps", json=app_payload).json()["id"]

    detail = admin.get(f"/api/apps/{app_id}").json()["app"]
    assert "<strong>Rápido</strong>" in detail["html"]
    assert "<em>seguro</em>" in detail["html"]
    assert "<ul>" in detail["html"]
    assert "<img" not in detail["html"]
    assert "&lt;img" in detail["html"]

    listed = next(
        item for item in admin.get("/api/apps").json()["apps"] if item["id"] == app_id
    )
    assert listed["excerpt"].startswith("Rápido y seguro.")
    assert "*" not in listed["excerpt"]


def test_app_description_keeps_long_markdown(admin, app_payload):
    app_payload["description"] = ("Línea de prueba " * 250).strip()
    app_id = admin.post("/admin/api/apps", json=app_payload).json()["id"]
    detail = admin.get(f"/api/apps/{app_id}").json()["app"]
    assert len(detail["description"]) > 1200
    assert "<p>" in detail["html"]


def test_delete_app(admin, app_payload):
    app_id = admin.post("/admin/api/apps", json=app_payload).json()["id"]
    assert admin.delete(f"/admin/api/apps/{app_id}").status_code == 200
    assert admin.delete(f"/admin/api/apps/{app_id}").status_code == 404


def test_create_post_and_read_detail(admin, post_payload):
    created = admin.post("/admin/api/posts", json=post_payload)
    assert created.status_code == 201
    post_id = created.json()["id"]

    detail = admin.get(f"/api/blog/{post_id}").json()["post"]
    assert "<strong>negrita</strong>" in detail["html"]
    assert "<em>cursiva</em>" in detail["html"]
    assert "language-python" in detail["html"]
    assert detail["images"] == ["https://example.com/portada.jpg"]


def test_hidden_post_is_not_public(admin, post_payload):
    post_payload["visible"] = False
    post_id = admin.post("/admin/api/posts", json=post_payload).json()["id"]
    assert admin.get(f"/api/blog/{post_id}").status_code == 404
    ids = [item["id"] for item in admin.get("/api/blog").json()["posts"]]
    assert post_id not in ids


def test_post_escapes_html(admin, post_payload):
    post_payload["markdown"] = "<img src=x onerror=alert(1)> **hola**"
    post_id = admin.post("/admin/api/posts", json=post_payload).json()["id"]
    html = admin.get(f"/api/blog/{post_id}").json()["post"]["html"]
    assert "<img" not in html
    assert "&lt;img" in html


def test_contacts_can_be_edited(admin):
    payload = {
        "phone": "+53 5555 0000",
        "email": "nuevo@techdev.cu",
        "whatsapp": "+53 5555 1111",
        "telegram": "@nuevo",
    }
    response = admin.put("/admin/api/contacts", json=payload)
    assert response.status_code == 200

    cards = {card["key"]: card for card in admin.get("/api/contacts").json()["contacts"]}
    assert cards["phone"]["value"] == payload["phone"]
    assert cards["email"]["href"] == "mailto:nuevo@techdev.cu"
    assert cards["whatsapp"]["href"] == "https://wa.me/5355551111"
    assert cards["telegram"]["href"] == "https://t.me/nuevo"


def test_contacts_reject_invalid_email(admin):
    response = admin.put("/admin/api/contacts", json={"email": "sin-arroba"})
    assert response.status_code == 400


def test_upload_and_serve_image(admin):
    response = admin.post(
        "/admin/api/upload",
        files={"file": ("pixel.png", PNG_1X1, "image/png")},
    )
    assert response.status_code == 200
    url = response.json()["url"]
    assert url.startswith("/media/")

    served = admin.get(url)
    assert served.status_code == 200
    assert served.content == PNG_1X1


def test_upload_rejects_non_image(admin):
    response = admin.post(
        "/admin/api/upload",
        files={"file": ("nota.txt", b"hola", "text/plain")},
    )
    assert response.status_code == 400


def test_foreign_origin_is_rejected(admin, service_payload):
    response = admin.post(
        "/admin/api/services",
        json=service_payload,
        headers={"Origin": "https://otro-sitio.example"},
    )
    assert response.status_code == 403


def test_unknown_admin_endpoints_return_404(admin):
    assert admin.put("/admin/api/services/9999", json={"title": "X"}).status_code == 404
    assert admin.delete("/admin/api/posts/9999").status_code == 404
