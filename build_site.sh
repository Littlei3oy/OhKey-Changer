#!/usr/bin/env bash
# Puts the Oh!Key Tools web site together in _site/ (Cloudflare Pages runs this on every push to main).
# site/          pages as they are served (home, about, privacy, assets)
# site/_tools/   one HTML file per tool, served at /<tool>/
set -e
rm -rf _site
mkdir -p _site
cp -r site/. _site/
rm -rf _site/_tools
mkdir -p _site/macropad _site/qr
cp site/_tools/macropad-config.html _site/macropad/index.html
cp site/_tools/qr.html _site/qr/index.html
