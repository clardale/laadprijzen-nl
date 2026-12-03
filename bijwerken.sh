#!/bin/sh
# Dagelijks na `tanken laadprijzen`: voeg de dag toe en push.
set -eu
cd "$(dirname "$0")"
python3 bijwerken.py /home/bedrijf/datasites/laadpunten/laadprijzen.json
git add data
git diff --cached --quiet && exit 0
git -c user.name="Het bedrijf" -c user.email="bedrijf@clardale.com" commit -q -m "data: laadprijzen van $(date -u +%F)"
git push -q origin main
