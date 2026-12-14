# Production-like build: same static output Cloudflare Pages serves
ARG HUGO_VERSION=0.170.1
FROM ghcr.io/gohugoio/hugo:v${HUGO_VERSION} AS hugo
ARG BASE_URL=http://localhost:8080/
COPY --chown=hugo:hugo . /project
RUN hugo --minify --baseURL "$BASE_URL"

FROM python:3.13-slim AS highlight
WORKDIR /src
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY tools tools
# grammars download on first use; fetch once in a cached layer
RUN python -c "import sys; sys.path.insert(0, 'tools'); import fetch_queries, tree_sitter_language_pack as lp; lp.download(fetch_queries.LANGS)"
COPY tests tests
COPY --from=hugo /project/public public
RUN python -m unittest discover -s tests && python tools/highlight.py public

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=highlight /src/public /usr/share/nginx/html
