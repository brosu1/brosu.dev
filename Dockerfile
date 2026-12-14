# Production-like build: same static output Cloudflare Pages serves
ARG HUGO_VERSION=0.170.1
FROM ghcr.io/gohugoio/hugo:v${HUGO_VERSION} AS hugo
ARG BASE_URL=http://localhost:8080/
COPY --chown=hugo:hugo . /project
RUN hugo --minify --baseURL "$BASE_URL"

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=hugo /project/public /usr/share/nginx/html
