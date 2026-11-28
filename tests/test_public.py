"""Pruebas del sitio público y su API AJAX."""

from __future__ import annotations


def test_home_delivers_single_page_shell(client):
    response = client.get("/")
    assert response.status_code == 200
    html = response.text
    for tab in ("servicios", "aplicaciones", "blog", "contactos"):
        assert f'data-tab="{tab}"' in html
    assert 'id="post-dialog"' in html
    assert "/static/js/app.js" in html
    assert 'id="panel-contactos"' in html


def test_services_api_matches_seed(client):
    response = client.get("/api/services")
    assert response.status_code == 200
    services = response.json()["services"]
    assert len(services) == 4
    first = services[0]
    assert {"id", "title", "description", "image_url", "link_url", "link_label"} <= set(first)
    assert first["link_url"] == "#contactos"


def test_apps_api_includes_price_and_carousel(client):
    response = client.get("/api/apps")
    assert response.status_code == 200
    apps = response.json()["apps"]
    assert len(apps) == 3
    assert apps[0]["price"] == "Reservado"
    assert apps[0]["images"] == []
    assert apps[0]["contact_href"].startswith("https://wa.me/")
    assert apps[0]["contact_external"] is True


def test_blog_list_hides_markdown_and_exposes_excerpt(client):
    response = client.get("/api/blog")
    assert response.status_code == 200
    posts = response.json()["posts"]
    assert len(posts) == 2
    assert "markdown" not in posts[0]
    assert "html" not in posts[0]
    assert posts[0]["excerpt"]


def test_blog_detail_renders_markdown(client):
    listing = client.get("/api/blog").json()["posts"]
    response = client.get(f"/api/blog/{listing[0]['id']}")
    assert response.status_code == 200
    post = response.json()["post"]
    assert "<strong>" in post["html"]
    assert "md-code" in post["html"]
    assert "markdown" in post


def test_blog_detail_unknown_returns_404(client):
    assert client.get("/api/blog/99999").status_code == 404


def test_contacts_api_builds_links(client):
    response = client.get("/api/contacts")
    assert response.status_code == 200
    data = response.json()
    cards = {card["key"]: card for card in data["contacts"]}
    assert set(cards) == {"phone", "email", "whatsapp", "telegram"}
    assert cards["phone"]["href"].startswith("tel:")
    assert cards["email"]["href"].startswith("mailto:")
    assert cards["whatsapp"]["href"].startswith("https://wa.me/")
    assert cards["telegram"]["href"].startswith("https://t.me/")
    assert cards["whatsapp"]["external"] is True


def test_health_and_media(client):
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/media/no-existe.png").status_code == 404


def test_static_assets_are_served(client):
    css = client.get("/static/css/main.css")
    js = client.get("/static/js/app.js")
    assert css.status_code == 200
    assert js.status_code == 200
    assert "carousel" in css.text
    assert "fetch(" in js.text
