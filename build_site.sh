#!/usr/bin/env bash
# Puts the Oh!Key Tools web site together in _site/ (used by Cloudflare Pages and by .github/workflows/pages.yml).
set -e
rm -rf _site
mkdir -p _site/macropad _site/qr
cp -r web/. _site/
cp tools/macropad-config.html _site/macropad/index.html
cp tools/qr.html _site/qr/index.html
