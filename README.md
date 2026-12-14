# blog

Hugo site with custom layouts, hosted on Cloudflare Pages.

| Command | What |
|---|---|
| `nix develop -c hugo server -D` | live preview on :1313 |
| `docker compose up dev` | same, in a container |
| `docker compose up --build prod` | full build behind nginx on :8080 |
| `nix develop -c ./build.sh` | full build into `public/` |
| `hugo new posts/my-post.md` | new draft |

Config: `baseURL` and `[params]` in `hugo.toml`.

Cloudflare Pages: preset Hugo, build `./build.sh`, output `public`, env `HUGO_VERSION=0.170.1`.

