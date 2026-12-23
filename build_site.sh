#!/usr/bin/env bash
# Puts the Oh!Key Tools web site together in _site/ (Cloudflare Pages runs this on every push to main).
# site/    pages as they are served (home, about, privacy, assets)
# tools/   one HTML file per tool, served at /<tool>/ (Oh!Key also bundles this folder: macropad page)
set -e
rm -rf _site
mkdir -p _site/macropad _site/qr _site/volume
cp -r site/. _site/
cp tools/macropad-config.html _site/macropad/index.html
cp tools/qr.html _site/qr/index.html
cp tools/volume.html _site/volume/index.html
