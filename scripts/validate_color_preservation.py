#!/usr/bin/env python3
"""Ensure the publishing preparation step preserves source color literals exactly."""
from pathlib import Path
import re
import sys

SOURCE = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
BUILT = Path(sys.argv[2] if len(sys.argv) > 2 else "_site").resolve()
EXTENSIONS = {".css", ".html", ".svg", ".js", ".mjs"}
COLOR_LITERAL = re.compile(
    r"#[0-9a-fA-F]{3,8}\\b|(?:rgba?|hsla?)\\(\\s*[^)]*\\)|"
    r"\\b(?:transparent|currentColor|black|white|red|blue|green|gray|grey)\\b",
    re.I,
)
COLOR_PROPERTY = re.compile(
    r"(?:^|[;{\\s])(?:color|background(?:-color)?|border(?:-[a-z-]+)?-color|"
    r"outline-color|text-decoration-color|fill|stroke|stop-color|flood-color|"
    r"lighting-color)\\s*:\\s*([^;{}]+)",
    re.I,
)

def fingerprint(text):
    literals = COLOR_LITERAL.findall(text)
    properties = [re.sub(r"\\s+", " ", value.strip()) for value in COLOR_PROPERTY.findall(text)]
    return literals, properties

errors = []
checked = 0
for built_file in BUILT.rglob("*"):
    if not built_file.is_file() or built_file.suffix.lower() not in EXTENSIONS:
        continue
    relative = built_file.relative_to(BUILT)
    source_file = SOURCE / relative
    if not source_file.is_file():
        continue
    before = fingerprint(source_file.read_text(encoding="utf-8"))
    after = fingerprint(built_file.read_text(encoding="utf-8"))
    checked += 1
    if before != after:
        errors.append(str(relative))

if errors:
    print("Color values changed during build preparation:")
    print("\\n".join(errors))
    raise SystemExit(1)
print(f"Color preservation audit passed: {checked} source assets checked; hex, RGB/RGBA, HSL/HSLA and color declarations unchanged.")
