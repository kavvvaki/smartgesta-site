"""Технические характеристики iPhone со страниц Apple Support (Tech Specs) → русские значения, только то, что точно извлекается.
  python tools/site/apple_support_specs.py [--patch-site SITE]
Список моделей берётся со страницы support.apple.com/en-us/docs/iphone (ссылка Tech Specs у каждой модели).
Выход: data/seed/apple_techspecs_<дата>.json (manual_seed) и, с --patch-site, значения в SITE/data/d/phones.txt + определения в meta."""
import base64, datetime, gzip, json, re, sys, time, urllib.request
from bs4 import BeautifulSoup
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"}
IDX = "https://support.apple.com/en-us/docs/iphone"
sys.path.insert(0, "tools/site")
from apple_compare_specs import IDS, YEAR
DEFS = {  # ключ: тип, ед., группа, en, ru
 "colors": ("list", None, "general", "Colors", "Цвета"),
 "storage_options_gb": ("list", "GB", "performance", "Storage options", "Варианты памяти"),
 "display_resolution": ("text", None, "display", "Display resolution", "Разрешение экрана"),
 "display_ppi": ("integer", "ppi", "display", "Pixel density", "Плотность пикселей"),
 "refresh_hz": ("integer", "Hz", "display", "Max refresh rate", "Частота обновления до"),
 "brightness_nits": ("integer", "нит", "display", "Peak brightness", "Пиковая яркость"),
 "display_features": ("list", None, "display", "Display features", "Возможности экрана"),
 "cpu_cores": ("text", None, "performance", "CPU cores", "Ядра процессора"),
 "camera_main_mp": ("number", "MP", "camera", "Main camera", "Основная камера"),
 "camera_lenses": ("list", None, "camera", "Lenses", "Объективы"),
 "optical_zoom_x": ("number", "x", "camera", "Optical zoom", "Оптический зум, до"),
 "video_max": ("text", None, "camera", "Max video", "Видео, максимум"),
 "front_camera_mp": ("number", "MP", "camera", "Front camera", "Фронтальная камера"),
 "front_aperture": ("text", None, "camera", "Front camera aperture", "Диафрагма фронтальной камеры"),
 "network_5g": ("text", None, "general", "5G", "5G"),
 "wifi": ("text", None, "general", "Wi-Fi", "Wi-Fi"),
 "bluetooth": ("text", None, "general", "Bluetooth", "Bluetooth"),
 "uwb": ("text", None, "general", "Ultra Wideband", "Сверхширокополосный чип (UWB)"),
 "nfc": ("text", None, "general", "NFC", "NFC"),
 "sim": ("text", None, "general", "SIM", "SIM-карта"),
 "gnss": ("text", None, "general", "Navigation", "Навигация"),
 "usb_speed": ("text", None, "battery", "USB speed", "Скорость USB"),
 "audio_playback_h": ("integer", "h", "battery", "Audio playback", "Музыка без подзарядки"),
 "wireless_qi2_w": ("number", "W", "battery", "Qi2 wireless", "Беспроводная Qi2, до"),
 "sensors": ("list", None, "general", "Sensors", "Датчики"),
 "biometrics": ("text", None, "general", "Biometrics", "Разблокировка"),
 "ip_rating": ("text", None, "body", "Ingress protection", "Защита от воды и пыли"),
 "in_box": ("list", None, "general", "In the box", "В комплекте"),
}
SENS = {"Face ID": "Face ID", "Touch ID": "Touch ID", "LiDAR Scanner": "Сканер LiDAR", "Barometer": "Барометр",
        "High dynamic range gyro": "Гироскоп с широким диапазоном", "Three‑axis gyro": "Трёхосевой гироскоп", "Three-axis gyro": "Трёхосевой гироскоп",
        "High-g accelerometer": "Акселерометр для больших перегрузок", "High‑g accelerometer": "Акселерометр для больших перегрузок",
        "Accelerometer": "Акселерометр", "Proximity sensor": "Датчик приближения", "Dual ambient light sensors": "Два датчика освещённости",
        "Ambient light sensor": "Датчик освещённости"}
FEAT = {"Dynamic Island": "Dynamic Island", "Always-On display": "Всегда включённый экран", "HDR display": "HDR", "True Tone": "True Tone",
        "Wide color (P3)": "Широкий цветовой охват (P3)", "Haptic Touch": "Haptic Touch", "Fingerprint-resistant oleophobic coating": "Олеофобное покрытие"}
BOX = [(r"USB.C Charge Cable \((\d) m\)", r"Кабель USB-C (\1 м)"), (r"USB-C to Lightning Cable", "Кабель USB-C — Lightning"),
       (r"Lightning to USB Cable", "Кабель Lightning — USB"), (r"^Documentation$", "Документация"), (r"^EarPods.*", "Наушники EarPods"),
       (r"USB Power Adapter", "Сетевой адаптер")]

def get(u):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "replace")
        except Exception:
            if i == 2: raise
            time.sleep(3)

def sections(h):
    s = BeautifulSoup(h, "lxml"); out = {}
    for hd in s.find_all(["h2", "h3"]):
        k = re.sub(r"\d+$", "", hd.get_text(" ", strip=True)).strip()
        items = []
        for sib in hd.find_next_siblings():
            if sib.name in ("h2", "h3"): break
            for sup in sib.select("sup"): sup.decompose()
            t = sib.get_text("\n", strip=True)
            items += [re.sub(r"[‑‐–]", "-", x.replace("\xa0", " ")).strip() for x in t.split("\n") if x.strip()]
        out.setdefault(k, items)
    return out

def parse(sec):
    sp = {}; J = lambda k: " | ".join(sec.get(k, [])).replace("‑", "-")
    fin = sec.get("Finish", [])
    fj = ", ".join(c for c in fin if not re.search(r"design|glass|front|back|Ceramic|aluminum|titanium design", c, re.I)).replace("(PRODUCT), RED", "(PRODUCT)RED").replace("(PRODUCT),RED", "(PRODUCT)RED")
    cols = [c.strip() for c in re.split(r",\s*", fj) if c.strip() and len(c.strip()) < 30]
    cols = ["(PRODUCT)RED" if c == "(PRODUCT)" else c for c in cols if c != "RED"]
    if cols: sp["colors"] = cols
    cap = re.findall(r"(\d+)\s*(GB|TB)", J("Capacity"))
    if cap: sp["storage_options_gb"] = [int(n) * (1024 if u == "TB" else 1) for n, u in cap]
    d = J("Display")
    m = re.search(r"(\d{3,4})-by-(\d{3,4})-pixel resolution at (\d{3}) ppi", d)
    if m: sp["display_resolution"] = f"{m.group(1)}×{m.group(2)}"; sp["display_ppi"] = int(m.group(3))
    m = re.search(r"up to (\d+)\s?Hz", d)
    if m: sp["refresh_hz"] = int(m.group(1))
    b = [int(x.replace(",", "")) for x in re.findall(r"([\d,]{3,5}) nits", d)]
    if b: sp["brightness_nits"] = max(b)
    f = [FEAT[x] for x in FEAT if x in d]
    if f: sp["display_features"] = f
    c = J("Chip")
    m = re.search(r"(\d+)-core CPU with (\d+) performance and (\d+) efficiency cores", c)
    if m: sp["cpu_cores"] = f"{m.group(1)}: {m.group(2)} производительных + {m.group(3)} энергоэффективных"
    cam = " | ".join(sec.get("Camera", []) + sec.get("Cameras", []))
    cam = " | ".join(x for x in cam.split(" | ") if not x.startswith("Also enables"))
    lenses = re.findall(r"(\d+)MP ([\w ]*?):\s*(\d+)\s*mm,\s*ƒ/([\d.]+)", cam)
    if lenses:
        nm = {"Fusion": "Fusion", "Main": "основная", "Ultra Wide": "сверхширокоугольная", "Telephoto": "телефото", "Fusion Ultra Wide": "Fusion сверхширокоугольная",
              "Fusion Telephoto": "Fusion телефото", "Wide": "широкоугольная", "Fusion Main": "Fusion основная"}
        nm.update({f"{k}x Telephoto": f"телефото {k}x" for k in ("2", "3", "4", "5", "8")})
        sp["camera_lenses"] = [f"{mp} Мп {nm.get(n.strip(), n.strip())}: {mmf} мм, ƒ/{ap}" for mp, n, mmf, ap in lenses]
        sp["camera_main_mp"] = int(lenses[0][0])
    z = re.findall(r"(\d+(?:\.\d+)?)x optical zoom in", cam)
    if z: sp["optical_zoom_x"] = max(float(x) for x in z)
    v = J("Video Recording")
    m = re.search(r"4K Dolby Vision video recording at ([^|]+)", v)
    if m: m = re.search(r"(.+)", m.group(1))
    if m:
        fps = [int(x) for x in re.findall(r"(\d+) fps", m.group(1))]
        if fps: sp["video_max"] = f"4K Dolby Vision, до {max(fps)} кадров/с"
    elif "4K video recording" in v:
        fps = [int(x) for x in re.findall(r"(\d+) fps", v.split("|")[0])]
        if fps: sp["video_max"] = f"4K, до {max(fps)} кадров/с"
    t = J("TrueDepth Camera") or J("Front Camera") or J("FaceTime HD Camera")
    m = re.search(r"(\d+)MP", t)
    if m: sp["front_camera_mp"] = int(m.group(1))
    m = re.search(r"ƒ/([\d.]+) aperture", t)
    if m: sp["front_aperture"] = "ƒ/" + m.group(1)
    w = J("Cellular and Wireless")
    if "5G" in w: sp["network_5g"] = "Есть"
    m = re.search(r"Wi-Fi (\d+[A-Z]?) \((802\.11[a-z]+)\)", w) or re.search(r"(802\.11[a-z/]+) Wi-Fi", w)
    if m: sp["wifi"] = (f"Wi-Fi {m.group(1)} ({m.group(2)})" if m.lastindex == 2 else m.group(1))
    m = re.search(r"Bluetooth ([\d.]+)", w)
    if m: sp["bluetooth"] = m.group(1)
    m = re.search(r"(Second|Third)-generation Ultra Wideband chip", w) or re.search(r"Ultra Wideband chip(?: \((\w+) generation\))?", w)
    if m:
        gen = (m.group(1) or "").lower()
        sp["uwb"] = "Есть" + ({"second": " (2-го поколения)", "third": " (3-го поколения)"}.get(gen, ""))
    if "NFC" in w: sp["nfc"] = "Есть" + (" (с режимом чтения)" if "reader mode" in w else "")
    sim = J("SIM Card")
    if sim:
        if "Not compatible with physical SIM" in sim or ("eSIM" in sim and "nano-SIM" not in sim): sp["sim"] = "Только eSIM (две активные)"
        elif "Dual SIM" in sim or ("nano-SIM" in sim and "eSIM" in sim): sp["sim"] = "nano-SIM + eSIM"
    loc = J("Location")
    g = [x for x in ("GPS", "GLONASS", "Galileo", "QZSS", "BeiDou", "NavIC") if x in loc]
    if g: sp["gnss"] = ("Двухчастотный GPS: " if "dual-frequency" in loc.lower() else "") + ", ".join(g)
    ch = J("Charging and Expansion")
    m = re.search(r"USB 3 \(up to (\d+)Gb/s\)", ch)
    if m: sp["usb_speed"] = f"USB 3, до {m.group(1)} Гбит/с"
    elif "USB 2" in ch: sp["usb_speed"] = "USB 2"
    p = J("Power and Battery")
    m = re.search(r"Audio playback: \| Up to (\d+) hours", p)
    if m: sp["audio_playback_h"] = int(m.group(1))
    m = re.search(r"Qi2(?:\.\d)? wireless charging up to (\d+)W", p)
    if m: sp["wireless_qi2_w"] = int(m.group(1))
    se = [SENS.get(x.strip()) for x in sec.get("Sensors", []) if SENS.get(x.strip())]
    if se: sp["sensors"] = se
    if "Face ID" in sec: sp["biometrics"] = "Face ID"
    elif any("Touch ID" in k for k in sec): sp["biometrics"] = "Touch ID"
    ip = J("Splash, Water, and Dust Resistant")
    m = re.search(r"IP(\d\d) \(maximum depth of (\d+) meters? up to (\d+) minutes\)", ip)
    if m: sp["ip_rating"] = f"IP{m.group(1)} (до {m.group(2)} м, до {m.group(3)} мин)"
    box = []
    for it in sec.get("In the Box", []):
        if it.startswith("iPhone") and len(it) < 30: box.append(it); continue
        for a, bb in BOX:
            if re.search(a, it): box.append(re.sub(a, bb, it) if "\\" in bb else bb); break
    if box: sp["in_box"] = box
    return sp

def main():
    h = get(IDX)
    L = re.findall(r'data-ss-analytics-link-url="(https://support\.apple\.com/en-us/docs/iphone/\d+)"\s+data-ss-analytics-link-text="([^"]+)"', h)
    res = {}
    for doc, name in L:
        mid = IDS.get(name)
        if not mid or mid in res: continue
        try:
            d = get(doc); m = re.search(r'href="(https://support\.apple\.com/en-us/\d+)"[^>]*data-ss-analytics-link-text="tech specs"', d) or \
                re.search(r'href="(https://support\.apple\.com/en-us/\d+)"[^>]*>\s*Tech Specs', d)
            if not m: print("no tech specs link", name); continue
            url = m.group(1); sp = parse(sections(get(url)))
            res[mid] = {"name": name, "url": url, "specs": sp}; print(name, len(sp), flush=True)
        except Exception as e:
            print("fail", name, e)
        time.sleep(.5)
    today = datetime.date.today().isoformat()
    seed = {"note": "Технические характеристики iPhone со страниц Apple Support (Tech Specs), значения переведены на русский.", "categories": [],
            "specs": {"phones": [[k, d[0], d[1], d[3], d[4], d[2]] for k, d in DEFS.items()]},
            "models": [{"cat": "phones", "brand": "Apple", "name": v["name"], "year": YEAR[k], "url": v["url"], "specs": v["specs"]} for k, v in res.items()]}
    json.dump(seed, open(f"data/seed/apple_techspecs_{today}.json", "w"), ensure_ascii=False, indent=1)
    if "--patch-site" in sys.argv:
        site = sys.argv[sys.argv.index("--patch-site") + 1]
        Lf = lambda f: json.loads(gzip.decompress(base64.b64decode(open(f).read().strip())))
        S = lambda f, o: open(f, "w").write(base64.b64encode(gzip.compress(json.dumps(o, separators=(",", ":"), ensure_ascii=False).encode(), 9)).decode())
        meta = Lf(f"{site}/data/meta.txt"); defs = meta["specs"]["phones"]; have = {d["key"]: d for d in defs}
        for k, d in DEFS.items():
            if k not in have: defs.append({"key": k, "unit": d[1], "grp": d[2], "key_": False, "type": d[0], "en": d[3], "ru": d[4]})
        S(f"{site}/data/meta.txt", meta)
        dd = Lf(f"{site}/data/d/phones.txt")
        for mid, v in res.items():
            e = dd.setdefault(str(mid), {"s": {}, "src": [], "lic": [], "tr": "A", "v": [], "nv": 0, "life": None})
            for k, val in v["specs"].items(): e["s"][k] = [val, 1, 1]
            e["tr"] = "A"
            if "apple" not in e["src"]: e["src"].insert(0, "apple")
        S(f"{site}/data/d/phones.txt", dd); print("site patched", len(res))

if __name__ == "__main__":
    main()
