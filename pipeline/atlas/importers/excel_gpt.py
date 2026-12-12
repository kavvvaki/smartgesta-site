"""Excel от GPT (GLOBAL_TECH_DATABASE_FILLED_MODELS_V2.xlsx, лист ModelCatalog).

Это подсказки, а не данные: у строк нет годов и доказательств, 43 общие ссылки на весь лист.
Правила:
- строка со склеенными марками ('Cisco / IBM / Supermicro') -> unresolved_row('mixed_brands');
- модель, которая уже есть в базе из открытого источника, только получает ссылку (model_source);
- новая модель создаётся как candidate с источником excel-gpt (доверие E, права UNVERIFIED);
- характеристик из Excel не берём.
"""
import re

import openpyxl

from ..loader import Batch
from ..normalize import key, slugify, strip_brand

# подкатегория Excel -> категория каталога (по ключевым словам, первое совпадение)
RULES = [
    (r"двигател", "aircraft-engines"), (r"вертол", "helicopters"), (r"самол", "aircraft"),
    (r"дрон|бпла", "drones"), (r"наушник", "headphones"), (r"пылесос|холодил|стирк|кофе", "home-appliances"),
    (r"электровелосипед", "e-bikes"), (r"яхт|катер|парус", "boats-yachts"), (r"телевиз", "tvs"),
    (r"поезд|локомотив|метро|трамва|электровоз", "rail"), (r"автобус", "buses"), (r"грузовик", "trucks"),
    (r"видеокарт|gpu", "gpus"), (r"процессоры cpu", "cpus"), (r"soc", "mobile-chips"),
    (r"материнск|ssd|hdd|ram|накопител|памят", "pc-components"), (r"настольн|моноблок", "desktops"),
    (r"ноутбук", "laptops"), (r"сервер", "servers"), (r"планшет", "tablets"), (r"мопед|скутер", "mopeds-scooters"),
    (r"мотоцикл", "motorcycles"), (r"умные часы", "smartwatches"), (r"фитнес", "fitness-trackers"),
    (r"3d-принтер", "3d-printers"), (r"робот", "robots"), (r"комбайн", "combines"), (r"трактор", "tractors"),
    (r"маршрутизатор|коммутатор|точки доступа|firewall", "networking"),
    (r"карьерн", "mining-trucks"), (r"компактн", "compact-equipment"), (r"подъёмн|кран", "cranes"),
    (r"экскаватор", "excavators"), (r"бульдозер|погрузчик|грейдер", "loaders"),
    (r"легков|спорткар", "cars"), (r"экшн|360", "action-cameras"), (r"фотокамер", "cameras"),
    (r"инструмент", "power-tools"), (r"e-reader", "e-readers"),
]


def category_for(sub: str) -> str | None:
    s = (sub or "").lower()
    for pat, cat in RULES:
        if re.search(pat, s):
            return cat
    return None


def build(xlsx_path: str, known: dict[tuple, tuple]) -> Batch:
    """known: (cat, key(brand), key(model)) -> (cat, brand_slug, model_slug) уже существующих моделей."""
    b = Batch(source="excel-gpt")
    wb = openpyxl.load_workbook(xlsx_path, read_only=True)
    rows = wb["ModelCatalog"].iter_rows(values_only=True)
    next(rows)
    for i, r in enumerate(rows, start=2):
        if not any(r):
            continue
        main, sub, brand, model, _, _, src, url = (list(r) + [None] * 8)[:8]
        payload = {"row": i, "main": main, "sub": sub, "brand": brand, "model": model, "src": src, "url": url}
        if not brand or not model:
            b.unresolved.append(("empty", payload))
            continue
        brand, model = str(brand).strip(), str(model).strip()
        if " / " in brand:
            b.unresolved.append(("mixed_brands", payload))
            continue
        cat = category_for(sub)
        if not cat:
            b.unresolved.append(("unknown_category", payload))
            continue
        bname = re.sub(r"\s+(SSD|RAM|HDD)$", "", brand)
        mname = strip_brand(model, bname)
        hit = known.get((cat, key(bname), key(mname)))
        k = hit or (cat, slugify(bname), slugify(mname))
        b.brand(k[1], bname)
        b.model(k, mname)   # для уже известной модели upsert ничего не меняет, но нужен loader'у для связи
        b.refs.append((*k, None, f"row:{i}", url, False))
    return b
