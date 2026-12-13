#!/bin/sh
# Полнота 2020+: скачать открытые каталоги и импортировать. Нужны домены: www.fueleconomy.gov, vpic.nhtsa.dot.gov, query.wikidata.org, www.wikidata.org
set -e
mkdir -p .cache out
curl -fsSL -A "SmartgestaCatalog/0.1" -o .cache/vehicles.csv.zip https://www.fueleconomy.gov/feg/epadata/vehicles.csv.zip
(cd pipeline && python3 -m atlas.importers.epa ../.cache/vehicles.csv.zip)
python3 tools/catalog/vpic.py out/vpic.json
(cd pipeline && python3 -m atlas.importers.vpic ../out/vpic.json)
python3 tools/catalog/wd_catalog.py out/wd_catalog.json
(cd pipeline && python3 -m atlas.importers.wd_catalog ../out/wd_catalog.json)
(cd web/prototype && python3 tools/export2.py v2/data)
