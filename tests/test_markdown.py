"""Pruebas del conversor Markdown."""

from app.markdown import plain_text, render_markdown


def test_inline_formatting():
    html = render_markdown("Esto es **fuerte**, *suave* y `mono`.")
    assert "<strong>fuerte</strong>" in html
    assert "<em>suave</em>" in html
    assert "<code>mono</code>" in html


def test_code_block_with_language():
    html = render_markdown("```python\nprint('<hola>')\n```")
    assert 'class="md-code"' in html
    assert "language-python" in html
    assert "&lt;hola&gt;" in html
    assert "<pre>" in html


def test_html_is_escaped():
    html = render_markdown("<script>alert('x')</script>")
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_unsafe_links_are_not_rendered():
    html = render_markdown("[pulsa](javascript:alert(1))")
    assert "javascript:" not in html
    assert "<a " not in html


def test_lists_and_paragraphs():
    html = render_markdown("Intro\n\n- uno\n- dos\n\nCierre")
    assert html.count("<p>") == 2
    assert "<ul>" in html
    assert "<li>uno</li>" in html


def test_plain_text_strips_markdown():
    text = plain_text("## Título\n\n**Hola** *mundo* con `code` y [enlace](https://x.test).")
    assert "#" not in text
    assert "**" not in text
    assert "Hola mundo" in text
    assert "enlace" in text
    assert "https://x.test" not in text


def test_plain_text_truncates():
    text = plain_text("palabra " * 100, limit=40)
    assert len(text) <= 41
    assert text.endswith("…")
