"""Tree-sitter highlighting tests. Run: python3 -m unittest discover -s tests

Each sample asserts on tokens whose class depends on parse context
(same text, different role), which regex-based highlighting gets wrong.
"""
import html
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import highlight  # noqa: E402

SPAN_RE = re.compile(r'<span class="ts-(\w+)">(.*?)</span>|([^<]+)', re.S)


def classes(src: str, lang: str) -> list[str]:
    """Per-character class list for highlighted src ("fg" = unstyled)."""
    out = highlight.highlight(src, lang)
    assert out is not None, f"{lang}: no tree-sitter output"
    chars: list[str] = []
    for cls, inner, plain in SPAN_RE.findall(out):
        text = html.unescape(inner or plain)
        chars += [cls or "fg"] * len(text)
    assert len(chars) == len(src), "highlighted text must round-trip to the source"
    return chars


class Sample(unittest.TestCase):
    lang = ""
    src = ""

    @classmethod
    def setUpClass(cls):
        if cls.lang:
            cls.chars = classes(cls.src, cls.lang)

    def role(self, token: str, nth: int = 0) -> str:
        """Class of the nth occurrence of token; every char must agree."""
        pos = -1
        for _ in range(nth + 1):
            pos = self.src.index(token, pos + 1)
        span = set(self.chars[pos:pos + len(token)])
        self.assertEqual(len(span), 1, f"{token!r} has mixed classes {span}")
        return span.pop()


class Python(Sample):
    lang = "python"
    src = '''@dataclass
class Point:
    x: float

    def scale(self, factor: float = 2.0) -> "Point":
        print(f"scaling {self.x} by {factor}\\n")
        return Point(self.x * factor)  # new point
'''

    def test_definitions(self):
        self.assertEqual(self.role("Point"), "yellow")
        self.assertEqual(self.role("scale"), "blue")
        self.assertEqual(self.role("factor"), "red")  # parameter
        self.assertEqual(self.role("@dataclass"), "cyan")

    def test_fstring_is_parsed(self):
        self.assertEqual(self.role("scaling"), "green")
        self.assertEqual(self.role("{", 0), "red")  # interpolation, not string
        self.assertEqual(self.role("x", 1), "cyan")  # self.x inside the f-string
        self.assertEqual(self.role("\\n"), "red")

    def test_builtins_and_comments(self):
        self.assertEqual(self.role("print"), "cyan")
        self.assertEqual(self.role("self"), "red")
        self.assertEqual(self.role('"Point"'), "green")
        self.assertEqual(self.role("# new point"), "comment")


class Bash(Sample):
    lang = "bash"
    src = '''#!/usr/bin/env bash
greet() {
  echo "hello ${name:-world}"
}
for f in *.txt; do
  greet "$f" | grep -v '^#' > /dev/null
done
'''

    def test_functions(self):
        self.assertEqual(self.role("greet", 0), "blue")  # definition
        self.assertEqual(self.role("greet", 1), "blue")  # call
        self.assertEqual(self.role("echo"), "cyan")  # builtin
        self.assertEqual(self.role("grep"), "blue")  # external command

    def test_strings_and_expansion(self):
        self.assertEqual(self.role("hello"), "green")
        self.assertEqual(self.role("${"), "red")
        self.assertEqual(self.role("'^#'"), "green")  # '#' inside quotes is not a comment
        self.assertEqual(self.role("-v"), "red")

    def test_keywords(self):
        self.assertEqual(self.role("#!/usr/bin/env bash"), "purple")
        self.assertEqual(self.role("for"), "purple")
        self.assertEqual(self.role("done"), "purple")


class Nix(Sample):
    lang = "nix"
    src = '''{ pkgs, lib ? pkgs.lib, ... }:
let
  version = "1.${toString 2}";
in {
  inherit version;
  enable = lib.mkIf true pkgs.hello;
  paths = [ ./src ];
}
'''

    def test_same_name_different_role(self):
        self.assertEqual(self.role("lib", 0), "red")  # formal parameter
        self.assertEqual(self.role("lib", 1), "cyan")  # pkgs.lib attribute

    def test_attrs_and_calls(self):
        self.assertEqual(self.role("pkgs", 0), "red")
        self.assertEqual(self.role("enable"), "cyan")
        self.assertEqual(self.role("mkIf"), "blue")
        self.assertEqual(self.role("toString"), "cyan")

    def test_literals(self):
        self.assertEqual(self.role("${"), "red")  # interpolation inside string
        self.assertEqual(self.role("true"), "orange")
        self.assertEqual(self.role("./src"), "green")
        self.assertEqual(self.role("inherit"), "purple")


class Rust(Sample):
    lang = "rust"
    src = '''/// A 2D point
#[derive(Debug)]
struct Point<'a> { x: f64, name: &'a str }

impl<'a> Point<'a> {
    fn norm(&self, scale: f64) -> f64 {
        let r = (self.x * scale).abs();
        println!("{} -> {r}", self.name);
        r
    }
}
'''

    def test_items(self):
        self.assertEqual(self.role("/// A 2D point"), "comment")
        self.assertEqual(self.role("derive"), "cyan")
        self.assertEqual(self.role("Point"), "yellow")
        self.assertEqual(self.role("x"), "cyan")  # field
        self.assertEqual(self.role("f64"), "orange")

    def test_fn(self):
        self.assertEqual(self.role("norm"), "blue")
        self.assertEqual(self.role("scale"), "red")  # parameter
        self.assertEqual(self.role("self"), "red")
        self.assertEqual(self.role("abs"), "blue")  # method call
        self.assertEqual(self.role("println!"), "cyan")

    def test_arrow_in_string_vs_code(self):
        self.assertEqual(self.role("->", 0), "lgrey")  # return type arrow
        self.assertEqual(self.role("->", 1), "green")  # inside the format string


class Diff(Sample):
    lang = "diff"
    src = '''diff --git a/foo.py b/foo.py
index 83db48f..bf269f4 100644
--- a/foo.py
+++ b/foo.py
@@ -1,3 +1,3 @@
 import os
-print("old")
+print("new")
'''

    def test_header(self):
        self.assertEqual(self.role("--git"), "red")
        self.assertEqual(self.role("83db48f"), "orange")
        self.assertEqual(self.role("index"), "purple")
        self.assertEqual(self.role("@@ -1,3 +1,3 @@"), "cyan")

    def test_changes(self):
        self.assertEqual(self.role('-print("old")'), "red")
        self.assertEqual(self.role('+print("new")'), "green")
        self.assertEqual(self.role(" import os"), "fg")  # context line


class Make(Sample):
    lang = "make"
    src = '''CC ?= gcc
SRC = $(wildcard src/*.c)
# build
all: app

app: $(SRC)
\t$(CC) -o $@ $^

ifeq ($(DEBUG),1)
endif
'''

    def test_same_name_different_role(self):
        self.assertEqual(self.role("CC", 0), "cyan")  # assignment
        self.assertEqual(self.role("CC", 1), "green")  # $(CC) reference

    def test_rules(self):
        self.assertEqual(self.role("all"), "blue")  # target
        self.assertEqual(self.role("wildcard"), "cyan")  # builtin function
        self.assertEqual(self.role("@", 0), "red")  # automatic variable $@
        self.assertEqual(self.role("ifeq"), "purple")
        self.assertEqual(self.role("# build"), "comment")


class ProcessHtml(unittest.TestCase):
    def test_replaces_chroma_markup(self):
        page = ('<pre class=chroma><code class=language-rs data-lang=rs>'
                '<span class=line><span class=cl><span class=k>fn</span> f() -&gt; i32 {}</span></span>'
                '</code></pre>')
        out, n = highlight.process_html(page)
        self.assertEqual(n, 1)
        self.assertIn('<span class="ts-purple">fn</span>', out)
        self.assertIn("-&gt;", out)
        self.assertNotIn("class=cl", out)

    def test_unknown_language_untouched(self):
        page = '<code class="language-notalang" data-lang="notalang"><span class="cl">x</span></code>'
        self.assertEqual(highlight.process_html(page), (page, 0))


if __name__ == "__main__":
    unittest.main()
