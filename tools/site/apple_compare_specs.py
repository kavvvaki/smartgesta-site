"""Характеристики всех iPhone с официальной страницы сравнения Apple (apple.com/iphone/compare/), перевод на русский.
  python tools/site/apple_compare_specs.py [--patch-site SITE_DIR]
Выход: data/seed/apple_compare_specs_<дата>.json (формат manual_seed, источник — страница Apple) и, с --patch-site,
дописывает значения в данные сайта (SITE/data/d/phones.txt, определения характеристик в SITE/data/meta.txt).
Значения Apple не меняем по смыслу: только перевод формулировок и единицы в метрические."""
import base64, datetime, gzip, json, os, re, sys, urllib.request
from bs4 import BeautifulSoup
URL = "https://www.apple.com/iphone/compare/"
IDS = {"iPhone Duo": 18235, "iPhone 18 Pro Max": 18233, "iPhone 18 Pro": 18234, "iPhone 17 Pro": 18228, "iPhone 17 Pro Max": 18229, "iPhone Air": 18231,
       "iPhone 17": 18230, "iPhone 17e": 18232, "iPhone 16 Pro": 18205, "iPhone 16 Pro Max": 18204, "iPhone 16": 18206, "iPhone 16 Plus": 18197,
       "iPhone 16e": 18227, "iPhone 15 Pro": 18188, "iPhone 15 Pro Max": 18187, "iPhone 15": 18190, "iPhone 15 Plus": 18189, "iPhone 14 Pro": 18166,
       "iPhone 14 Pro Max": 18165, "iPhone 14": 18167, "iPhone 14 Plus": 18156, "iPhone 13 Pro": 18146, "iPhone 13 Pro Max": 18145, "iPhone 13 mini": 18136,
       "iPhone 13": 18147, "iPhone SE (3rd generation)": 18170, "iPhone 12 Pro": 18120, "iPhone 12 Pro Max": 18119, "iPhone 12 mini": 18112,
       "iPhone 12": 18121, "iPhone SE (2nd generation)": 18127}
YEAR = {18235: 2026, 18233: 2026, 18234: 2026, 18232: 2026, 18228: 2025, 18229: 2025, 18231: 2025, 18230: 2025, 18227: 2025, 18205: 2024, 18204: 2024,
        18206: 2024, 18197: 2024, 18188: 2023, 18187: 2023, 18190: 2023, 18189: 2023, 18166: 2022, 18165: 2022, 18167: 2022, 18156: 2022, 18170: 2022,
        18146: 2021, 18145: 2021, 18147: 2021, 18136: 2021, 18120: 2020, 18119: 2020, 18112: 2020, 18121: 2020, 18127: 2020}
# ключ: (строки Apple, тип, единица, группа, en, ru)
DEFS = {
 "display_main": (["Display: Retina"], "text", None, "display", "Display", "Экран"),
 "display_outer": (["Display: Retina Outer"], "text", None, "display", "Outer display", "Внешний экран"),
 "refresh_promotion": (["Display: ProMotion"], "text", None, "display", "ProMotion", "ProMotion (до 120 Гц)"),
 "always_on": (["Display: Always-On"], "text", None, "display", "Always-On", "Всегда включённый экран"),
 "dynamic_island": (["Display: Dynamic Island"], "text", None, "display", "Dynamic Island", "Dynamic Island"),
 "frame_material": (["Design: Material"], "text", None, "body", "Material", "Материал корпуса"),
 "side_buttons": (["Design: Buttons"], "text", None, "body", "Buttons", "Кнопки"),
 "camera_control": (["Design: Camera Control"], "text", None, "camera", "Camera Control", "Кнопка «Управление камерой»"),
 "glass": (["Durability: Ceramic Shield", "Durability: Design"], "text", None, "body", "Glass", "Стекло"),
 "water_resistance": (["Durability: Water Resistant"], "text", None, "body", "Water resistance", "Водозащита"),
 "soc": (["Processor: Chip"], "text", None, "performance", "Chipset", "Чипсет"),
 "cpu": (["Processor: CPU"], "text", None, "performance", "CPU", "Процессор"),
 "gpu": (["Processor: GPU"], "text", None, "performance", "GPU", "Графика"),
 "npu": (["Processor: Engine"], "text", None, "performance", "Neural Engine", "Нейропроцессор"),
 "ray_tracing": (["Processor: Ray tracing"], "text", None, "performance", "Ray tracing", "Трассировка лучей"),
 "front_camera": (["Front Camera: Camera Type", "Under Display Camera"], "text", None, "camera", "Front camera", "Фронтальная камера"),
 "front_camera_features": (["Front Camera: Tap", "Front Camera: Center\xa0Stage Photos", "Front Camera: Stabilized Video", "Front Camera: Dual Capture",
                            "Front Camera: Center\xa0Stage Video Calls", "Front Camera: Edge Light"], "list", None, "camera", "Front camera features", "Возможности фронтальной камеры"),
 "rear_cameras": (["Rear Cameras: System"], "text", None, "camera", "Rear cameras", "Основные камеры"),
 "camera_features": (["Rear Cameras: Pro Controls", "Rear Cameras: Super High Resolution", "Rear Cameras: Smart Take", "Rear Cameras: Duo",
                      "Rear Cameras: Photographic Styles", "Rear Cameras: Dolby Vision", "Rear Cameras: Cinematic mode", "Rear Cameras: Low light",
                      "Rear Cameras: Apple Reference Image", "Rear Cameras: Portraits", "Rear Cameras: Macro"], "list", None, "camera", "Camera features", "Возможности камеры"),
 "optical_zoom": (["Optical zoom"], "text", None, "camera", "Optical zoom", "Оптический зум"),
 "variable_aperture": (["Variable Aperture"], "text", None, "camera", "Variable aperture", "Переменная диафрагма"),
 "ai": (["Apple\xa0Intelligence", "Siri AI"], "list", None, "software", "AI", "Искусственный интеллект"),
 "safety": (["Peace of mind: Emergency SOS", "Peace of mind: Emergency SOS Satellite", "Peace of mind: Crash Detection",
             "Peace of mind: Roadside Assistance", "Peace of mind: Messages via satellite"], "list", None, "software", "Safety", "Безопасность"),
 "port": (["Connectivity"], "text", None, "battery", "Port", "Разъём"),
 "wireless_charging": (["MagSafe: Wireless Charging", "MagSafe"], "list", None, "battery", "Wireless charging", "Беспроводная зарядка"),
 "stylus": (["Apple Pencil"], "text", None, "general", "Stylus", "Стилус"),
 "video_streamed_text": (["Video playback (streamed)"], "text", None, "battery", "Streamed video playback", "Видео онлайн без подзарядки"),
 "fast_charge": (["Fast-charge capable"], "text", None, "battery", "Fast charging", "Быстрая зарядка"),
}
NUM = {"height_mm": "Height", "width_mm": "Width", "depth_mm": "Depth", "weight_g": "Weight", "display_size_in": "Display: Screen Size"}
NUMDEF = {"depth_mm": ("number", "mm", "body", "Thickness", "Толщина")}
T = [  # перевод формулировок Apple (точные значения и числа сохраняются)
 (r"^(\d+(?:\.\d+)?)-inch Super Retina XDR folding display with nano-texture$", r"Складной \1″ Super Retina XDR с нанотекстурой"),
 (r"^(\d+(?:\.\d+)?)-inch Super Retina XDR outer display$", r"Внешний \1″ Super Retina XDR"),
 (r"^Super Retina XDR display$", "Super Retina XDR"), (r"^Retina HD display$", "Retina HD"),
 (r"^ProMotion technology$", "Есть"), (r"^Always-On display$", "Есть"), (r"^Dynamic Island$", "Есть"),
 (r"^Titanium frame and hinge cover$", "Титановая рамка и крышка шарнира"), (r"^Aluminum unibody$", "Цельный алюминиевый корпус"),
 (r"^Titanium frame$", "Титановая рамка"), (r"^Aluminum frame$", "Алюминиевая рамка"), (r"^Stainless steel frame$", "Рамка из нержавеющей стали"),
 (r"^Action button$", "Кнопка действия"), (r"^Ring/Silent switch$", "Переключатель «Звонок/Бесшумно»"),
 (r"^Camera Control.*$", "Есть — быстрый доступ к фото и видео"),
 (r"^Ceramic Shield 2 front, \| 3x better scratch resistance$", "Ceramic Shield 2 спереди, в 3 раза устойчивее к царапинам"),
 (r"^Ceramic Shield front$", "Ceramic Shield спереди"), (r"^Ceramic Shield back$", "Ceramic Shield сзади"), (r"^Glass front and back$", "Стекло спереди и сзади"),
 (r"^Water resistant to a depth of \| (\d+) meters? for up to 30 minutes$", r"До \1 м на глубине до 30 минут"),
 (r"^A(\d+) Pro chip$", r"Apple A\1 Pro"), (r"^A(\d+) Bionic chip$", r"Apple A\1 Bionic"), (r"^A(\d+) chip$", r"Apple A\1"),
 (r"^(\d+)-core CPU$", r"\1-ядерный"),
 (r"^(\d+)-core GPU with \| Neural Accelerators$", r"\1-ядерная с нейроускорителями"), (r"^(\d+)-core GPU$", r"\1-ядерная"),
 (r"^Dual (\d+)-core Neural Engine$", r"Два \1-ядерных Neural Engine"), (r"^(\d+)-core Neural Engine$", r"\1-ядерный Neural Engine"),
 (r"^Hardware-accelerated ray tracing$", "Аппаратная"),
 (r"^(\d+)MP Center Stage front camera$", r"\1 Мп, Center Stage"), (r"^12MP TrueDepth camera$", "12 Мп TrueDepth"), (r"^7MP FaceTime HD camera$", "7 Мп FaceTime HD"),
 (r"^Under-display FaceTime camera$", "Камера FaceTime под экраном"),
 (r"^Tap to zoom and rotate$", "Увеличение и поворот касанием"), (r"^Tap to zoom$", "Увеличение касанием"), (r"^Center Stage for photos$", "Center Stage для фото"),
 (r"^Ultra-stabilized video$", "Сверхстабилизированное видео"), (r"^Dual Capture$", "Съёмка двумя камерами сразу"),
 (r"^Center Stage for video calls$", "Center Stage в видеозвонках"), (r"^Edge Light for video calls$", "Подсветка Edge Light в видеозвонках"),
 (r"^Pro controls$", "Профессиональные настройки"), (r"^Super-high-resolution photos \((\d+)MP and (\d+)MP\)$", r"Фото сверхвысокого разрешения (\1 и \2 Мп)"), (r"^Super-high-resolution photos \((\d+)MP\)$", r"Фото сверхвысокого разрешения (\1 Мп)"),
 (r"^Smart Take$", "Smart Take"), (r"^Duo Preview$", "Duo Preview"),
 (r"^Photographic Styles (\d)$", r"Фотографические стили \1"), (r"^Photographic Styles$", "Фотографические стили"),
 (r"^Dolby Vision up to 4K at (\d+) fps$", r"Dolby Vision до 4K, \1 кадров/с"),
 (r"^Cinematic mode effects from video \(Fusion Main\)$", "Эффекты киноэффекта из видео (основная камера)"),
 (r"^Improved low-light video$", "Улучшенное видео при слабом свете"),
 (r"^Apple Reference Image \(Fusion Main\)$", "Apple Reference Image — подтверждение подлинности фото (основная камера)"),
 (r"^Next-generation portraits with \| Focus and Depth Control$", "Портреты нового поколения с управлением фокусом и глубиной"),
 (r"^Portrait mode with Focus and Depth Control$", "Портретный режим с управлением фокусом и глубиной"),
 (r"^Portrait mode with Depth Control$", "Портретный режим с управлением глубиной"), (r"^Macro photography$", "Макросъёмка"),
 (r"^Optical zoom options$", "Есть"),
 (r"^(ƒ/.+) variable aperture options \(Fusion Main\)$", r"\1 (основная камера)"),
 (r"^Apple Intelligence$", "Apple Intelligence"), (r"^Siri AI$", "Siri AI"),
 (r"^Emergency SOS$", "Экстренный вызов SOS"), (r"^Emergency SOS via satellite$", "SOS через спутник"), (r"^Crash Detection$", "Распознавание аварии"),
 (r"^Roadside Assistance via satellite$", "Помощь на дороге через спутник"), (r"^Messages via satellite$", "Сообщения через спутник"),
 (r"^USB-C \| Supports USB 3 for up to \| 20x faster transfers$", "USB-C, USB 3 (передача до 20 раз быстрее)"),
 (r"^USB-C \| Supports USB 2$", "USB-C, USB 2"), (r"^Lightning \| Supports USB 2$", "Lightning, USB 2"),
 (r"^MagSafe wireless charging up to \| (\d+)W with (\d+)W adapter or higher<?$", r"MagSafe до \1 Вт (с адаптером от \2 Вт)"),
 (r"^Qi wireless charging up to ([\d.]+)W$", r"Qi до \1 Вт"),
 (r"^Compatible with MagSafe cases.*$", "Совместим с аксессуарами MagSafe"),
 (r"^Supports Apple Pencil \(USB-C\)$", "Apple Pencil (USB-C)"),
 (r"^Up to (\d+) hours video playback when using the inner display$", r"До \1 ч (внутренний экран)"),
 (r"^Up to (\d+) hours video playback when using the outer display$", r"До \1 ч (внешний экран)"),
 (r"^Up to (\d+) hours video playback$", r"До \1 ч"),
 (r"^Up to (\d+) hours when using the inner display \| Up to (\d+) hours when using the outer display$", r"До \1 ч (внутренний экран), до \2 ч (внешний)"),
 (r"^Up to (\d+) hours \| Video playback(?: \(streamed\))? \| with iPhone Air MagSafe Battery \| Up to (\d+) hours$", r"До \1 ч (с аккумулятором MagSafe — до \2 ч)"),
 (r"^Up to (\d+) hours$", r"До \1 ч"),
 (r"^(?:Fast-charge capable \| )?Up to 50% charge in (?:around )?(\d+) minutes \| (?:with|when using) \|? ?(\d+)W(?:-capable)? adapter(?: \|)? or higher.*$", r"До 50% за \1 мин (адаптер от \2 Вт)"),
 (r"^(?:Fast-charge capable \| )?Up to 50% charge in (?:around )?(\d+) minutes \| with (\d+)W.*$", r"До 50% за \1 мин (адаптер от \2 Вт)"),
]
CAM = [(r"(\d+)MP \| Ultra Wide", r"\1MP Ultra Wide"), (r"(\d+)MP", r"\1 Мп"), (r"Dual Fusion camera system", "двойная система Fusion"), (r"Pro Fusion camera system", "система Pro Fusion"),
       (r"Fusion camera system", "система Fusion"), (r"Advanced dual-camera system", "улучшенная двойная система"), (r"2-in-1 camera system", "система «2 в 1»"),
       (r"Pro camera system", "система Pro"), (r"Dual-camera system", "двойная система"), (r"Single-camera system", "одна камера"), (r"Triple cameras", "три камеры"), (r"Single camera", "одна камера"),
       (r"Fusion Main with variable aperture", "Fusion основная с переменной диафрагмой"), (r"Fusion Main", "Fusion основная"), (r"Fusion Telephoto", "Fusion телефото"),
       (r"\bMain\b", "основная"), (r"Ultra Wide", "сверхширокоугольная"), (r"Telephoto", "телефото"), (r" \| ", ", ")]

def tr(v):
    v = re.sub(r"\s+", " ", v.replace("\xa0", " ").replace("‑", "-")).strip()
    for a, b in T:
        if re.match(a, v): return re.sub(a, b, v)
    if re.search(r"camera system|Triple cameras|Single camera", v):
        for a, b in CAM: v = re.sub(a, b, v)
        return v[0].upper() + v[1:]
    return None

def mm(v):
    m = re.findall(r"\(([\d.]+) mm\)", v); return float(m[0]) if m else None

def grams(v):
    m = re.search(r"\(([\d.]+) grams\)", v); return float(m.group(1)) if m else None

def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    s = BeautifulSoup(urllib.request.urlopen(req, timeout=60).read(), "lxml")
    rows = s.select(".backport-row")
    hdr = [c.get_text(" ", strip=True) for c in rows[0].find_all(recursive=False)][2:]
    tab = {}
    for r in rows[1:]:
        cells = r.find_all(recursive=False)
        name = cells[1].get_text(" ", strip=True).replace("\xa0", "\xa0")
        vals = []
        for c in cells[2:]:
            for sup in c.select("sup"): sup.decompose()
            vals.append(c.get_text(" | ", strip=True))
        tab.setdefault(name, vals) if name not in tab else [tab[name].__setitem__(i, tab[name][i] or vals[i]) for i in range(len(vals))]
    out, miss = {}, set()
    for i, model in enumerate(hdr):
        mid = IDS.get(model)
        if not mid: continue
        sp = {}
        for key, (rowsn, typ, unit, grp, en, ru) in DEFS.items():
            got = []
            for rn in rowsn:
                v = (tab.get(rn) or [""] * len(hdr))[i]
                if not v: continue
                t = tr(v)
                if t is None: miss.add(v); continue
                got.append(t)
            if not got: continue
            sp[key] = got if typ == "list" else "; ".join(got)
        h = (tab.get("Height") or [""] * len(hdr))[i]
        if "closed" in h:
            sp["height_mm"] = mm(h)
        elif mm(h): sp["height_mm"] = mm(h)
        for k, rn in (("width_mm", "Width"), ("depth_mm", "Depth")):
            v = (tab.get(rn) or [""] * len(hdr))[i]
            if mm(v): sp[k] = mm(v)
        w = grams((tab.get("Weight") or [""] * len(hdr))[i])
        if w: sp["weight_g"] = w
        vp = re.search(r"Up to (\d+) hours", (tab.get("Video playback") or [""] * len(hdr))[i])
        if vp: sp["video_playback_h"] = int(vp.group(1))
        ds = re.search(r"([\d.]+)″", (tab.get("Display: Screen Size") or [""] * len(hdr))[i])
        if ds: sp["display_size_in"] = float(ds.group(1))
        out[mid] = {"name": model, "specs": sp}
    print("models:", len(out), "untranslated:", len(miss))
    for m in sorted(miss): print("  ?", m)
    today = datetime.date.today().isoformat()
    seed = {"note": "Характеристики со страницы сравнения Apple (apple.com/iphone/compare), перевод формулировок на русский.",
            "categories": [], "specs": {"phones": [[k, d[1], d[2], d[4], d[5], d[3]] for k, d in DEFS.items()] + [["depth_mm", "number", "mm", "Thickness", "Толщина", "body"]]},
            "models": [{"cat": "phones", "brand": "Apple", "name": v["name"], "year": YEAR[k], "url": URL, "specs": v["specs"]} for k, v in out.items()]}
    os.makedirs("data/seed", exist_ok=True)
    json.dump(seed, open(f"data/seed/apple_compare_specs_{today}.json", "w"), ensure_ascii=False, indent=1)
    if "--patch-site" in sys.argv:
        site = sys.argv[sys.argv.index("--patch-site") + 1]
        L = lambda f: json.loads(gzip.decompress(base64.b64decode(open(f).read().strip())))
        S = lambda f, o: open(f, "w").write(base64.b64encode(gzip.compress(json.dumps(o, separators=(",", ":"), ensure_ascii=False).encode(), 9)).decode())
        meta = L(f"{site}/data/meta.txt"); defs = meta["specs"]["phones"]; have = {d["key"] for d in defs}
        for k, d in DEFS.items():
            if k not in have: defs.append({"key": k, "unit": d[2], "grp": d[3], "key_": False, "type": d[1], "en": d[4], "ru": d[5]})
        if "depth_mm" not in have: defs.append({"key": "depth_mm", "unit": "mm", "grp": "body", "key_": False, "type": "number", "en": "Thickness", "ru": "Толщина"})
        S(f"{site}/data/meta.txt", meta)
        dd = L(f"{site}/data/d/phones.txt")
        for mid, v in out.items():
            e = dd.setdefault(str(mid), {"s": {}, "src": [], "lic": [], "tr": "A", "v": [], "nv": 0, "life": None})
            for k, val in v["specs"].items():
                e["s"][k] = [val, 1, 1]            # официальный источник имеет приоритет над сводными базами
            if "apple" not in e["src"]: e["src"].insert(0, "apple")
            if "FACTS" not in e["lic"]: e["lic"].insert(0, "FACTS")
            e["tr"] = "A"; e["u"] = URL
        # таблицы технических характеристик Apple (support.apple.com), собранные ранее: память, разрешение, плотность, камера
        for sf in sorted(__import__("glob").glob("data/seed/apple_support_specs_*.json")):
            for m in json.load(open(sf))["models"]:
                mid = IDS.get(m["name"])
                if not mid: continue
                e = dd.setdefault(str(mid), {"s": {}, "src": [], "lic": [], "tr": "A", "v": [], "nv": 0, "life": None})
                for k, val in m["specs"].items():
                    if k in ("os",): continue
                    e["s"][k] = [val, 1, 1]
        S(f"{site}/data/d/phones.txt", dd)
        print("site patched")

if __name__ == "__main__":
    main()
