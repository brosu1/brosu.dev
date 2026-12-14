#!/usr/bin/env python3
"""Vendor nvim-treesitter highlight queries into tools/queries/<lang>/highlights.scm.

Bump COMMIT and rerun to update. `; inherits:` parents are fetched too.
"""
import re
import urllib.request
from pathlib import Path

COMMIT = "194492ac65136f5ad94e1815624cc8c2c59851c1"  # nvim-treesitter main
LANGS = [
    "bash", "c", "cpp", "css", "diff", "dockerfile", "go", "html", "java", "javascript",
    "json", "lua", "make", "nix", "python", "rust", "sql", "toml", "typescript", "yaml",
]
URL = "https://raw.githubusercontent.com/nvim-treesitter/nvim-treesitter/{}/runtime/queries/{}/highlights.scm"
OUT = Path(__file__).parent / "queries"


def parents(text: str) -> list[str]:
    m = re.match(r";\s*inherits:\s*(.+)", text)
    return [p.strip("() ") for p in m.group(1).split(",")] if m else []


def fetch(lang: str, done: set[str]) -> None:
    if lang in done:
        return
    done.add(lang)
    with urllib.request.urlopen(URL.format(COMMIT, lang)) as r:
        text = r.read().decode()
    path = OUT / lang / "highlights.scm"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(lang)
    for p in parents(text):
        fetch(p, done)


if __name__ == "__main__":
    done: set[str] = set()
    for lang in LANGS:
        fetch(lang, done)
    (OUT / "COMMIT").write_text(COMMIT + "\n")
