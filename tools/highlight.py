#!/usr/bin/env python3
"""Re-highlight code blocks in a built Hugo site with tree-sitter.

usage: highlight.py <public dir>

main
  process_file          per *.html
    process_html        regex over <code class="language-x">
      highlight         parse + nvim-treesitter query -> <span class="ts-*">
        load_query      tools/queries/<lang>/highlights.scm (+ inherits)
        predicate       nvim-only predicates (#lua-match?, #has-ancestor?, ...)

Blocks in languages without a grammar or query keep Hugo's Chroma output.
"""
import html
import re
import string
import sys
from functools import cache
from pathlib import Path

import tree_sitter as ts
import tree_sitter_language_pack as lp

QUERIES = Path(__file__).parent / "queries"

ALIASES = {
    "py": "python", "python3": "python",
    "sh": "bash", "shell": "bash", "zsh": "bash",
    "rs": "rust", "js": "javascript", "mjs": "javascript", "ts": "typescript",
    "yml": "yaml", "c++": "cpp", "cxx": "cpp", "golang": "go",
    "makefile": "make", "docker": "dockerfile", "patch": "diff",
}

# capture -> css class, mirrors onedark.nvim. Lookup strips trailing segments
# (function.method.call -> function.method -> function). "fg" emits no span.
STYLE = {
    "attribute": "cyan",
    "boolean": "orange",
    "character": "orange",
    "character.special": "red",
    "comment": "comment",
    "constant": "orange",
    "constructor": "yellow",
    "diff.delta": "cyan",
    "diff.minus": "red",
    "diff.plus": "green",
    "function": "blue",
    "function.builtin": "cyan",
    "function.macro": "cyan",
    "keyword": "purple",
    "label": "red",
    "markup.heading": "orange",
    "markup.link": "blue",
    "markup.raw": "green",
    "module": "yellow",
    "number": "orange",
    "operator": "fg",
    "property": "cyan",
    "punctuation": "lgrey",
    "punctuation.special": "red",
    "string": "green",
    "string.escape": "red",
    "string.regexp": "orange",
    "string.special.symbol": "cyan",
    "tag": "purple",
    "tag.attribute": "yellow",
    "tag.delimiter": "purple",
    "type": "yellow",
    "type.builtin": "orange",
    "variable": "fg",
    "variable.builtin": "red",
    "variable.member": "cyan",
    "variable.parameter": "red",
}
SKIP_CAPTURES = {"spell", "nospell", "conceal"}
DEFAULT_PRIORITY = 100  # nvim default

CODE_RE = re.compile(r'(<code\b[^>]*\bclass="?language-([\w+#.-]+)"?[^>]*>)(.*?)(</code>)', re.S)
TAG_RE = re.compile(r"<[^>]+>")


def style(capture: str) -> str | None:
    if capture in SKIP_CAPTURES or capture.startswith("_"):
        return None
    if capture == "none":
        return "fg"
    parts = capture.split(".")
    while parts:
        if (s := STYLE.get(".".join(parts))) is not None:
            return s
        parts.pop()
    return None


# --- queries ---------------------------------------------------------------

def query_source(lang: str) -> str:
    text = (QUERIES / lang / "highlights.scm").read_text()
    m = re.match(r";\s*inherits:\s*(.+)", text)
    parents = [p.strip("() ") for p in m.group(1).split(",")] if m else []
    return "".join(query_source(p) + "\n" for p in parents) + text


def split_patterns(src: str) -> list[str]:
    """Split a query into top-level patterns (fields/captures/quantifiers stay attached)."""
    patterns, cur, depth, i = [], [], 0, 0
    while i < len(src):
        c = src[i]
        if c == ";":
            while i < len(src) and src[i] != "\n":
                i += 1
            continue
        if c == "@":  # capture name
            j = i + 1
            while j < len(src) and (src[j].isalnum() or src[j] in "._-"):
                j += 1
            cur.append(src[i:j])
            i = j
            continue
        body = "".join(cur).strip()
        starts = c in '(["_' or c.isalpha()
        if depth == 0 and starts and body and not body.endswith(":"):
            patterns.append("".join(cur))
            cur = []
        if c == '"':
            j = i + 1
            while j < len(src) and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            cur.append(src[i:j + 1])
            i = j + 1
            continue
        if depth == 0 and c.isalpha():  # top-level field name, e.g. `function: (...)`
            j = i
            while j < len(src) and (src[j].isalnum() or src[j] == "_"):
                j += 1
            cur.append(src[i:j])
            i = j
            continue
        depth += (c in "([") - (c in ")]")
        cur.append(c)
        i += 1
    if "".join(cur).strip():
        patterns.append("".join(cur))
    return patterns


def compile_query(language: ts.Language, src: str) -> ts.Query:
    # py-tree-sitter 0.25 overwrites newlines in the passed str with NUL on QueryError
    return ts.Query(language, "".join(list(src)))


@cache
def load_query(lang: str) -> ts.Query | None:
    if not (QUERIES / lang / "highlights.scm").exists():
        return None
    try:
        language = lp.get_language(lang)
    except lp.LanguageNotFoundError:
        return None
    src = query_source(lang)
    try:
        return compile_query(language, src)
    except ts.QueryError:
        pass
    # grammar and query versions drift: keep only the patterns this grammar accepts
    kept, dropped = [], 0
    for p in split_patterns(src):
        for candidate in (p, prune_literals(language, p)):
            try:
                compile_query(language, candidate)
                kept.append(candidate)
                break
            except ts.QueryError:
                pass
        else:
            dropped += 1
    print(f"highlight: {lang}: dropped {dropped} incompatible query patterns", file=sys.stderr)
    return compile_query(language, "\n".join(kept))


LITERAL_RE = re.compile(r'(?<=[\s\[])"(?:[^"\\]|\\.)*"(?=[\s\]])')
PREDICATE_RE = re.compile(r"\(#[^()]*\)")


def prune_literals(language: ts.Language, pattern: str) -> str:
    """Remove anonymous nodes this grammar lacks, e.g. `"let"` from a keyword list."""
    preds = PREDICATE_RE.findall(pattern)  # string args here aren't node names
    body = PREDICATE_RE.sub("\0", pattern)

    def keep(m: re.Match) -> str:
        try:
            compile_query(language, m.group(0) + " @x")
            return m.group(0)
        except ts.QueryError:
            return ""

    body = LITERAL_RE.sub(keep, body)
    for p in preds:
        body = body.replace("\0", p, 1)
    return body


# --- nvim predicates ---------------------------------------------------------

LUA_CLASS = {
    "a": "A-Za-z", "c": r"\x00-\x1f", "d": "0-9", "l": "a-z", "s": r"\s",
    "u": "A-Z", "w": "A-Za-z0-9", "x": "0-9A-Fa-f", "p": re.escape(string.punctuation),
}


@cache
def lua_pattern(pat: str) -> re.Pattern:
    out, in_set, i = [], False, 0
    while i < len(pat):
        c = pat[i]
        if c == "%" and i + 1 < len(pat):
            n = pat[i + 1]
            i += 2
            if n.lower() in LUA_CLASS:
                cls = LUA_CLASS[n.lower()]
                out.append(cls if in_set else (f"[^{cls}]" if n.isupper() else f"[{cls}]"))
            else:
                out.append(re.escape(n))
            continue
        if c == "[":
            in_set = True
        elif c == "]":
            in_set = False
        elif not in_set and c == "-":
            c = "*?"
        elif not in_set and c in "{}|\\":
            c = "\\" + c
        out.append(c)
        i += 1
    return re.compile("".join(out))


def predicate(name, args, _pattern, captures) -> bool:
    negate = name.startswith("not-")
    name = name.removeprefix("not-")
    nodes = captures.get(args[0][0], []) if args else []
    values = [v for v, _ in args[1:]]
    if name == "lua-match?":
        rx = lua_pattern(values[0])
        ok = all(rx.search(n.text.decode()) for n in nodes)
    elif name == "has-ancestor?":
        ok = all(_ancestor_types(n) & set(values) for n in nodes)
    elif name == "has-parent?":
        ok = all(n.parent is not None and n.parent.type in values for n in nodes)
    elif name == "contains?":
        ok = all(any(v in n.text.decode() for v in values) for n in nodes)
    else:
        return True  # unknown predicates/directives don't filter
    return ok != negate


def _ancestor_types(node) -> set[str]:
    types, n = set(), node.parent
    while n is not None:
        types.add(n.type)
        n = n.parent
    return types


# --- rendering ---------------------------------------------------------------

def resolve(lang: str) -> str:
    lang = lang.lower()
    return ALIASES.get(lang, lang)


def highlight(src: str, lang: str) -> str | None:
    lang = resolve(lang)
    if (query := load_query(lang)) is None:
        return None
    data = src.encode()
    tree = lp.get_parser(lang).parse(data)

    spans = []
    for idx, caps in ts.QueryCursor(query).matches(tree.root_node, predicate=predicate):
        prio = int(query.pattern_settings(idx).get("priority") or DEFAULT_PRIORITY)
        for name, nodes in caps.items():
            if (cls := style(name)) is None:
                continue
            for n in nodes:
                spans.append((prio, n.start_byte, -n.end_byte, idx, n.start_byte, n.end_byte, cls))

    # nvim order: priority, then document order (outer before inner), then pattern
    paint: list[str] = ["fg"] * len(data)
    for *_, start, end, cls in sorted(spans):
        paint[start:end] = [cls] * (end - start)

    out, i = [], 0
    while i < len(data):
        j = i
        while j < len(data) and paint[j] == paint[i]:
            j += 1
        text = html.escape(data[i:j].decode(), quote=False)
        out.append(text if paint[i] == "fg" else f'<span class="ts-{paint[i]}">{text}</span>')
        i = j
    return "".join(out)


def process_html(text: str) -> tuple[str, int]:
    count = 0

    def repl(m: re.Match) -> str:
        nonlocal count
        open_tag, lang, body, close = m.groups()
        if 'class="ln' in body or "class=ln" in body:  # line-number tables
            return m.group(0)
        out = highlight(html.unescape(TAG_RE.sub("", body)), lang)
        if out is None:
            return m.group(0)
        count += 1
        return open_tag + out + close

    return CODE_RE.sub(repl, text), count


def process_file(path: Path) -> int:
    text = path.read_text()
    new, count = process_html(text)
    if count:
        path.write_text(new)
    return count


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "public")
    blocks = files = 0
    for path in root.rglob("*.html"):
        if n := process_file(path):
            blocks += n
            files += 1
    print(f"highlight: {blocks} blocks in {files} files")


if __name__ == "__main__":
    main()
