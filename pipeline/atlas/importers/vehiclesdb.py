"""VehiclesDB (CC BY 4.0): марки и модели дорожного транспорта, подтверждённые официальными регистрами.

Вход: dist/vehicles.csv из https://github.com/vehiclesdb/vehiclesdb
Годов выпуска в наборе почти нет (их даст Wikidata/EPA на этапе 2), зато есть типы кузова и страны с официальными данными.
"""
import csv

from ..loader import Batch

KIND = {"car": "cars", "motorcycle": "motorcycles", "moped": "mopeds-scooters",
        "truck": "trucks", "van": "vans", "bus": "buses"}
LIFECYCLE = {"in_production": "on_sale", "ended": "discontinued", "ending": "on_sale", "announced": "announced"}
URL = "https://github.com/vehiclesdb/vehiclesdb"


def build(csv_path: str) -> Batch:
    b = Batch(source="vehiclesdb")
    with open(csv_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            cat = KIND.get(r["kind"])
            if not cat:
                b.unresolved.append(("unknown_kind", r))
                continue
            brand = r["make_slug"]
            b.brand(brand, r["make_name"])
            ys = int(r["year_start"][:4]) if r["year_start"][:4].isdigit() else None
            ye = int(r["year_end"][:4]) if r["year_end"][:4].isdigit() else None
            k = (cat, brand, r["model_slug"])
            b.model(k, r["model_name"], ys, ye, LIFECYCLE.get(r["lifecycle_status"]))
            b.refs.append((*k, None, f"{r['kind']}/{r['make_slug']}/{r['model_slug']}", URL, True))
            if r["body_types"]:
                b.claims.append((*k, None, "body_types", r["body_types"].split("|"), r["body_types"], URL, "ok", None))
            if r["countries"]:
                b.claims.append((*k, None, "markets", r["countries"].split("|"), r["countries"], URL, "ok", None))
    return b
