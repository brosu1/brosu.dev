#!/bin/sh
# extra args go to hugo
set -e
hugo --minify --cleanDestinationDir "$@"
