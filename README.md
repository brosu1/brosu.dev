# blog

Hugo site with custom layouts, hosted on Cloudflare Pages.

| Command | What |
|---|---|
| `nix develop -c hugo server -D` | live preview on :1313 (Chroma colors) |
| `docker compose up dev` | same, in a container |
| `docker compose up --build prod` | full build behind nginx on :8080 |
| `nix develop -c ./build.sh` | full build into `public/` |
| `nix develop -c python3 -m unittest discover -s tests` | highlighter tests |
| `hugo new posts/my-post.md` | new draft |

Config: `baseURL` and `[params]` in `hugo.toml`.

Cloudflare Pages: preset Hugo, build `./build.sh`, output `public`, env `HUGO_VERSION=0.170.1`.

## Highlighting

```
build.sh
  hugo --minify               Chroma classes (fallback)
  tools/highlight.py public   tree-sitter + tools/queries (nvim-treesitter)
```

- Languages and query version: `tools/fetch_queries.py`
- Capture colors: `STYLE` in `tools/highlight.py`
