"""TechAPI (CC BY-SA 4.0, «Data from TechAPI»): телефоны, планшеты, часы, КПК, ноутбуки, мониторы, CPU, GPU, SoC.

Вход: папка data/ из https://github.com/GetTechAPI/TechAPI
Каждая JSON-запись = модификация (регион, память, сеть). Модель = base_model_slug внутри марки.
Флаг verified источника сохраняем, но не считаем доказательством: значения проходят валидаторы.
"""
import glob
import json
import os

from ..loader import Batch
from ..normalize import clean_variant_suffix, family as family_of, slugify, strip_brand, to_number, year_of
from ..validate import check_era, check_pair

CATS = {"smartphone": "phones", "tablet": "tablets", "watch": "smartwatches", "pda": "pdas",
        "laptop": "laptops", "monitor": "monitors", "cpu": "cpus", "gpu": "gpus", "soc": "mobile-chips"}

# ключ в JSON -> ключ характеристики (простые поля)
SIMPLE = {
    "mobile": {"ram_gb": "ram_gb", "battery_mah": "battery_mah", "weight_g": "weight_g", "os": "os",
               "storage_options_gb": "storage_options_gb", "charging_wired_w": "charging_wired_w", "ip_rating": "ip_rating"},
    "laptops": {"ram_gb": "ram_gb", "storage_gb": "storage_gb", "cpu_name": "cpu_name", "gpu_name": "gpu_name",
                "weight_g": "weight_g", "os": "os"},
    "monitors": {"size_inch": "display_size_in", "resolution": "display_resolution", "panel_type": "panel_type",
                 "refresh_hz": "refresh_hz", "aspect_ratio": "aspect_ratio"},
    "cpus": {k: k for k in ("segment", "architecture", "socket", "process_node", "cores", "threads", "base_clock_ghz",
                            "boost_clock_ghz", "l3_cache_mb", "tdp_w", "memory_support")},
    "gpus": {k: k for k in ("architecture", "memory_gb", "memory_type", "memory_bus_bit", "base_clock_mhz",
                            "boost_clock_mhz", "fp32_tflops", "tdp_w", "pcie_version")},
    "mobile-chips": {k: k for k in ("process_nm", "cpu_config", "gpu_name", "npu_tops", "transistors_billion")},
}
NUMERIC = {"ram_gb", "battery_mah", "weight_g", "charging_wired_w", "storage_gb", "display_size_in", "refresh_hz",
           "cores", "threads", "base_clock_ghz", "boost_clock_ghz", "l3_cache_mb", "tdp_w", "memory_gb",
           "memory_bus_bit", "base_clock_mhz", "boost_clock_mhz", "fp32_tflops", "process_nm", "npu_tops",
           "transistors_billion", "display_ppi"}
MOBILE = {"phones", "tablets", "smartwatches", "pdas"}


def _records(path):
    d = json.load(open(path, encoding="utf-8"))
    return d if isinstance(d, list) else [d]


def build(data_dir: str) -> Batch:
    b = Batch(source="techapi")
    brands, socs = {}, {}
    for f in glob.glob(os.path.join(data_dir, "brand", "**", "*.json"), recursive=True):
        for r in _records(f):
            if r.get("slug"):
                brands[r["slug"]] = r
    for f in glob.glob(os.path.join(data_dir, "soc", "**", "*.json"), recursive=True):
        for r in _records(f):
            if r.get("slug"):
                socs[r["slug"]] = r.get("name")

    for tdir, cat in CATS.items():
        for f in sorted(glob.glob(os.path.join(data_dir, tdir, "**", "*.json"), recursive=True)):
            for r in _records(f):
                _one(b, cat, r, brands, socs)
    return b


def _one(b, cat, r, brands, socs):
    bslug = r.get("brand") or r.get("manufacturer")
    name = (r.get("name") or "").strip()
    if not bslug or not name:
        b.unresolved.append(("no_brand_or_name", r))
        return
    br = brands.get(bslug, {})
    bname = br.get("name") or bslug.replace("-", " ").title()
    b.brand(bslug, bname, country=br.get("country"), founded_year=br.get("founded_year"))

    short = strip_brand(name, bname)
    if cat in MOBILE:
        family = family_of(short)          # память/сеть/регион -> модификация, не отдельная модель
        mslug = slugify(family)
    else:
        family = clean_variant_suffix(short)
        mslug = r.get("base_model_slug") or slugify(family)
    vslug = r.get("slug") or slugify(name)
    rd = r.get("release_date")
    year = year_of(rd)
    urls = r.get("source_urls") or []
    url = urls[0] if urls else "https://github.com/GetTechAPI/TechAPI"
    k = (cat, bslug, mslug)
    b.model(k, family, year, None, None)
    var = r.get("variant") or {}
    b.variants[(*k, vslug)] = {"name": strip_brand(name, bname), "market": var.get("region"),
                               "codes": r.get("model_numbers") or None,
                               "release_date": rd if rd and len(str(rd)) == 10 else None}
    b.refs.append((*k, vslug, vslug, url, bool(r.get("verified"))))

    specs = {}
    mapping = SIMPLE["mobile"] if cat in MOBILE else SIMPLE.get(cat, {})
    for src_key, spec in mapping.items():
        v = r.get(src_key)
        if v in (None, "", []):
            continue
        specs[spec] = to_number(v) if spec in NUMERIC else v
    disp = r.get("display") or {}
    if isinstance(disp, dict) and cat in MOBILE | {"laptops"}:
        if disp.get("size_inch"):
            specs["display_size_in"] = to_number(disp["size_inch"])
        if disp.get("resolution"):
            specs["display_resolution"] = disp["resolution"]
        if cat in MOBILE and disp.get("type"):
            specs["display_type"] = disp["type"]
        if cat in MOBILE and disp.get("ppi"):
            specs["display_ppi"] = to_number(disp["ppi"])
    if cat in MOBILE and r.get("soc"):
        specs["soc"] = socs.get(r["soc"], r["soc"])
    if rd:
        specs["release_date"] = str(rd)[:10]

    pair = check_pair(cat, specs)
    for spec, v in specs.items():
        if v is None:
            continue
        st, note = check_era(cat, spec, v, year)
        if spec in pair:
            st, note = "suspect", pair[spec]
        b.claims.append((*k, vslug, spec, v, str(r.get(spec, v))[:200], url, st, note))
