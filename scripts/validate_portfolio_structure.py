#!/usr/bin/env python3
"""Lightweight portfolio QA using only the Python standard library."""
from __future__ import annotations

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".github", "_preview", "node_modules"}
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}

class PortfolioParser(HTMLParser):
    def __init__(self, path: Path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.ids: list[str] = []
        self.refs: list[tuple[str, str]] = []
        self.images_without_alt: list[str] = []
        self.has_viewport = False
        self.errors: list[str] = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        element_id = values.get("id")
        if element_id:
            self.ids.append(element_id)
        if tag == "meta" and (values.get("name") or "").lower() == "viewport":
            self.has_viewport = True
        if tag == "img" and "alt" not in values:
            self.images_without_alt.append(values.get("src", "(imagem sem src)"))
        for attribute in ("href", "src"):
            value = values.get(attribute)
            if value:
                self.refs.append((attribute, value.strip()))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def error(self, message):
        self.errors.append(message)

def html_files():
    return sorted(
        p for p in ROOT.rglob("*.html")
        if not any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts)
    )

def resolve_local_reference(page: Path, raw: str):
    parsed = urlsplit(raw)
    if parsed.scheme or parsed.netloc or raw.startswith("//"):
        return None, parsed.fragment
    path_text = unquote(parsed.path)
    if not path_text:
        return page, parsed.fragment
    candidate = (ROOT / path_text.lstrip("/")) if path_text.startswith("/") else (page.parent / path_text)
    candidate = candidate.resolve()
    try:
        candidate.relative_to(ROOT.resolve())
    except ValueError:
        return "OUTSIDE", parsed.fragment
    if candidate.is_dir():
        candidate = candidate / "index.html"
    return candidate, parsed.fragment

def main():
    failures: list[str] = []
    pages = html_files()
    if not pages:
        print("FAIL: nenhum arquivo HTML encontrado.")
        return 1

    parsed_pages = {}
    for page in pages:
        parser = PortfolioParser(page)
        try:
            parser.feed(page.read_text(encoding="utf-8"))
            parser.close()
        except Exception as exc:
            failures.append(f"{page.relative_to(ROOT)}: erro ao analisar HTML: {exc}")
            continue
        parsed_pages[page.resolve()] = parser

        duplicates = [item for item, count in Counter(parser.ids).items() if count > 1]
        if duplicates:
            failures.append(f"{page.relative_to(ROOT)}: IDs duplicados: {', '.join(duplicates)}")
        if not parser.has_viewport:
            failures.append(f"{page.relative_to(ROOT)}: meta viewport ausente")
        for src in parser.images_without_alt:
            failures.append(f"{page.relative_to(ROOT)}: imagem sem atributo alt: {src}")
        for error in parser.errors:
            failures.append(f"{page.relative_to(ROOT)}: {error}")

    checked_refs = 0
    for page, parser in parsed_pages.items():
        for attribute, raw in parser.refs:
            if raw.startswith(("data:", "blob:", "mailto:", "tel:", "javascript:")):
                continue
            target, fragment = resolve_local_reference(page, raw)
            if target is None:
                continue
            checked_refs += 1
            if target == "OUTSIDE":
                failures.append(f"{page.relative_to(ROOT)}: referência sai do projeto: {raw}")
                continue
            if not target.exists() or not target.is_file():
                failures.append(f"{page.relative_to(ROOT)}: {attribute} local não encontrado: {raw}")
                continue
            if fragment and target.suffix.lower() == ".html":
                target_parser = parsed_pages.get(target.resolve())
                if target_parser is None:
                    target_parser = PortfolioParser(target)
                    target_parser.feed(target.read_text(encoding="utf-8"))
                    target_parser.close()
                    parsed_pages[target.resolve()] = target_parser
                if fragment not in target_parser.ids:
                    failures.append(f"{page.relative_to(ROOT)}: âncora #{fragment} não encontrada em {target.relative_to(ROOT)}")

    css_files = sorted(ROOT.rglob("*.css"))
    css_files = [p for p in css_files if not any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts)]
    responsive_css = []
    for css in css_files:
        content = css.read_text(encoding="utf-8", errors="replace")
        if re.search(r"@media\\s*\\([^)]*(?:max-width|min-width)", content, re.I):
            responsive_css.append(css)

    if not responsive_css:
        failures.append("CSS responsivo: nenhuma media query max-width/min-width encontrada.")

    print(f"HTML analisados: {len(pages)}")
    print(f"Referências locais verificadas: {checked_refs}")
    print(f"Folhas CSS analisadas: {len(css_files)}")
    print(f"Folhas com media queries responsivas: {len(responsive_css)}")

    if failures:
        print(f"\\nFALHAS: {len(failures)}")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print("\\nPASS: estrutura, IDs, referências locais, atributos alt, viewport e CSS responsivo.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
