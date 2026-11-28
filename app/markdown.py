"""Conversor Markdown mínimo y seguro para las publicaciones del blog.

Admite negrita, cursiva, monoespaciado, enlaces, listas, citas, encabezados y
bloques de código. Todo el texto se escapa antes de generar el HTML, así que el
contenido escrito en el panel nunca puede inyectar etiquetas.
"""

from __future__ import annotations

import html
import re
from urllib.parse import urlparse

FENCE_RE = re.compile(r"^```([A-Za-z0-9_+#.\-]*)\s*$")
HEADING_RE = re.compile(r"^(#{1,4})\s+(.*)$")
UL_RE = re.compile(r"^\s*[-*+]\s+(.*)$")
OL_RE = re.compile(r"^\s*\d+[.)]\s+(.*)$")
QUOTE_RE = re.compile(r"^\s*>\s?(.*)$")
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
LINK_RE = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
BOLD_RE = re.compile(r"\*\*([^*\n]+)\*\*")
ITALIC_STAR_RE = re.compile(r"(?<![*\w])\*([^*\n]+)\*(?![*\w])")
ITALIC_UNDER_RE = re.compile(r"(?<![\w_])_([^_\n]+)_(?![\w_])")

SAFE_SCHEMES = {"http", "https", "mailto", "tel"}


def _safe_url(url: str) -> str:
    """Devuelve una URL escapada y solo si su esquema es seguro."""
    url = url.strip()
    if not url:
        return ""
    if url.startswith(("/", "#")):
        return html.escape(url, quote=True)
    parsed = urlparse(url)
    if parsed.scheme.lower() in SAFE_SCHEMES:
        return html.escape(url, quote=True)
    return ""


def _inline(text: str) -> str:
    codes: list[str] = []

    def stash_code(match: re.Match[str]) -> str:
        codes.append(html.escape(match.group(1), quote=False))
        return f"\x00{len(codes) - 1}\x00"

    text = CODE_SPAN_RE.sub(stash_code, text)
    text = html.escape(text, quote=False)

    def link(match: re.Match[str]) -> str:
        label = match.group(1)
        target = _safe_url(html.unescape(match.group(2)))
        if not target:
            return label
        return (
            f'<a href="{target}" target="_blank" rel="noopener noreferrer">'
            f"{label}</a>"
        )

    text = LINK_RE.sub(link, text)
    text = BOLD_RE.sub(r"<strong>\1</strong>", text)
    text = ITALIC_STAR_RE.sub(r"<em>\1</em>", text)
    text = ITALIC_UNDER_RE.sub(r"<em>\1</em>", text)

    for index, code in enumerate(codes):
        text = text.replace(f"\x00{index}\x00", f"<code>{code}</code>")
    return text


def _code_block(code: str, language: str) -> str:
    lang = re.sub(r"[^A-Za-z0-9_+#.\-]", "", language)[:20].lower() or "texto"
    label = html.escape(lang, quote=True)
    return (
        '<div class="md-code">'
        '<div class="md-code__head">'
        f'<span class="md-code__lang">{label}</span>'
        '<button type="button" class="md-code__copy" data-copy-code>Copiar</button>'
        "</div>"
        f'<pre><code class="language-{label}">{html.escape(code, quote=False)}</code></pre>'
        "</div>"
    )


def render_markdown(source: str) -> str:
    """Convierte Markdown a HTML seguro (lista para insertar con innerHTML)."""
    text = str(source or "").replace("\r\n", "\n").replace("\r", "\n")
    if not text.strip():
        return ""

    lines = text.split("\n")
    blocks: list[str] = []
    paragraph: list[str] = []

    def flush_paragraph() -> None:
        if not paragraph:
            return
        joined = "<br>".join(_inline(line) for line in paragraph)
        blocks.append(f"<p>{joined}</p>")
        paragraph.clear()

    index = 0
    total = len(lines)
    while index < total:
        line = lines[index]

        fence = FENCE_RE.match(line)
        if fence:
            flush_paragraph()
            language = fence.group(1)
            code_lines: list[str] = []
            index += 1
            while index < total and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            index += 1
            blocks.append(_code_block("\n".join(code_lines), language))
            continue

        if not line.strip():
            flush_paragraph()
            index += 1
            continue

        heading = HEADING_RE.match(line)
        if heading:
            flush_paragraph()
            level = min(len(heading.group(1)) + 1, 4)
            blocks.append(f"<h{level}>{_inline(heading.group(2))}</h{level}>")
            index += 1
            continue

        if UL_RE.match(line):
            flush_paragraph()
            items: list[str] = []
            while index < total:
                match = UL_RE.match(lines[index])
                if match:
                    items.append(f"<li>{_inline(match.group(1))}</li>")
                    index += 1
                    continue
                # Una línea de continuación mantiene el texto dentro del punto.
                if lines[index].strip() and not lines[index].startswith("```") and items:
                    items[-1] = items[-1][:-5] + f" {_inline(lines[index].strip())}</li>"
                    index += 1
                    continue
                break
            blocks.append(f"<ul>{''.join(items)}</ul>")
            continue

        if OL_RE.match(line):
            flush_paragraph()
            items = []
            while index < total:
                match = OL_RE.match(lines[index])
                if not match:
                    break
                items.append(f"<li>{_inline(match.group(1))}</li>")
                index += 1
            blocks.append(f"<ol>{''.join(items)}</ol>")
            continue

        if QUOTE_RE.match(line):
            flush_paragraph()
            quoted: list[str] = []
            while index < total:
                match = QUOTE_RE.match(lines[index])
                if not match:
                    break
                quoted.append(match.group(1))
                index += 1
            blocks.append(f"<blockquote>{_inline(' '.join(quoted))}</blockquote>")
            continue

        paragraph.append(line.strip())
        index += 1

    flush_paragraph()
    return "\n".join(blocks)


def plain_text(source: str, limit: int = 180) -> str:
    """Resumen sin formato para las tarjetas del blog."""
    text = str(source or "")
    text = re.sub(r"```.*?(```|$)", " ", text, flags=re.DOTALL)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^#{1,4}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\d+[.)]\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*>\s?", "", text, flags=re.MULTILINE)
    text = re.sub(r"[*_~#]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,.;:")
        return f"{cut}…"
    return text
