#!/bin/sh
# hugo build + tree-sitter highlighting pass; extra args go to hugo
set -e
hugo --minify --cleanDestinationDir "$@"
python3 tools/highlight.py public
