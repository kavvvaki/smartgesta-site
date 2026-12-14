"""Парсер страниц apple.com/<model>/specs/ → seed для manual_seed (только числа и факты, без текстов).
python apple_specs.py <html> <url> <year> [<имя модели>...] > seed.json"""
import re, sys, html, json
def text(p):
    s = open(p, errors="replace").read(); s = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", s)).replace("‑", "-").replace(" ", " ")
    return [l.strip() for l in t.split("\n") if l.strip()]
def parse(lines, names):
    out = {n: {} for n in names}; one = len(names) == 1
    def sect(title):
        try: i = lines.index(title)
        except ValueError: return []
        j = i + 1
        while j < len(lines) and lines[j] not in ("Capacity", "Size and Weight", "Display", "Chip", "Camera", "Splash, Water, and Dust Resistant", "Power and Battery", "Finish", "Design") or j == i + 1: j += 1
        return lines[i + 1:j]
    # Capacity
    cur = names[0] if one else None
    for l in sect("Capacity"):
        if l in names: cur = l
        m = re.fullmatch(r"(\d+)(GB|TB)", l)
        if m and cur: out[cur].setdefault("storage_options_gb", []).append(int(m.group(1)) * (1024 if m.group(2) == "TB" else 1))
    # Size and Weight: блок размеров идёт до названия модели, вес — после
    sw = sect("Size and Weight"); dims = {}; cur = names[0] if one else None
    for i, l in enumerate(sw):
        mm = re.search(r"\(([\d.]+) mm\)", l); g = re.search(r"\((\d+(?:\.\d+)?) grams\)", l)
        if l in names: cur = l; [out[cur].__setitem__(k, v) for k, v in dims.items()]; dims = {}
        if mm:
            lab = next((sw[k] for k in range(i, max(-1, i - 3), -1) if sw[k].endswith(":")), "")
            if lab.startswith("Width"): dims["width_mm"] = float(mm.group(1))
            elif lab.startswith("Height"): dims["height_mm"] = float(mm.group(1))
        if g and cur: out[cur]["weight_g"] = float(g.group(1))
    if one and dims: out[names[0]].update(dims)
    # Display
    cur = names[0] if one else None
    for l in sect("Display"):
        if l in names: cur = l
        if not cur: continue
        m = re.search(r"([\d.]+)-inch \(diagonal\)", l)
        if m: out[cur]["display_size_in"] = float(m.group(1)); out[cur]["display_type"] = "OLED" if "OLED" in l else l[:40]
        m = re.search(r"(\d+)-by-(\d+)-pixel resolution at (\d+) ppi", l)
        if m: out[cur]["display_resolution"] = f"{m.group(1)}x{m.group(2)}"; out[cur]["display_ppi"] = int(m.group(3))
    chip = next((l for l in sect("Chip") if l.endswith("chip")), None)
    ip = next((re.search(r"IP\d\d", l).group(0) for l in lines if re.search(r"Rated IP\d\d", l)), None)
    cam = sect("Camera") or sect("Camera System")
    mp = next((int(m.group(1)) for l in cam for m in [re.search(r"(\d+)MP (?:Fusion |Fusion Main|Main|Wide)", l)] if m), None)
    vp = next((int(m.group(1)) for i, l in enumerate(lines) if l.startswith("Video playback") for m in [re.search(r"Up to (\d+) hours", " ".join(lines[i:i+3]))] if m), None)
    cw = next((int(m.group(1)) for l in lines for m in [re.search(r"with (?:a )?(\d+)W adapter", l)] if m), None)
    for n in names:
        if mp: out[n]["camera_main_mp"] = mp
        if vp: out[n]["video_playback_h"] = vp
        if cw: out[n]["charging_wired_w"] = cw
        if chip: out[n]["soc"] = "Apple " + chip.replace(" chip", "")
        if ip: out[n]["ip_rating"] = ip
        out[n]["os"] = "iOS"
    return out
if __name__ == "__main__":
    p, url, year, names = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
    r = parse(text(p), names)
    print(json.dumps({"specs": {"phones": [["camera_main_mp", "number", "MP", "Main camera", "Основная камера", "camera"], ["video_playback_h", "number", "h", "Video playback", "Видео без подзарядки", "battery"]]}, "models": [{"cat": "phones", "brand": "Apple", "name": n, "year": year, "url": url, "specs": s} for n, s in r.items()]}, ensure_ascii=False, indent=1))
