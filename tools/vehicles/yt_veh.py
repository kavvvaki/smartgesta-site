"""Официальные ролики YouTube для транспорта (копия логики tools/media/yt_channels.py, свои каналы).
Вход: сиды data/seed/vehicles/*.json; prev-папка (ветка videos-vehicles). Выход: out/videos.json, out/channels.json.
Ключ модели = "<cat>|<brand>|<name>" (как в manifest ветки presskit-vehicles). Только официальные каналы брендов;
ролик привязывается, если в заголовке есть название модели целиком (для коротких названий — ещё и марка)."""
import glob, json, urllib.error, os, re, sys, time, urllib.parse, urllib.request, datetime
KEY = os.environ["YOUTUBE_API_KEY"]; API = "https://www.googleapis.com/youtube/v3/"
# марка → кандидаты-хэндлы официальных каналов (если хэндл не найден — поиск канала по названию марки, берём самый крупный)
H = {
 "toyota": ["@Toyota", "@ToyotaUSA", "@ToyotaEurope", "@ToyotaGlobal"], "lexus": ["@Lexus", "@LexusUSA"], "honda": ["@Honda", "@HondaGlobal"],
 "nissan": ["@NissanUSA", "@NissanEurope", "@NISSANofficial"], "mazda": ["@MazdaUSA", "@MazdaEurope"], "subaru": ["@subaruofamerica"],
 "mitsubishi": ["@MitsubishiMotors"], "suzuki": ["@SuzukiGlobal", "@MarutiSuzukiOfficial"], "hyundai": ["@Hyundai", "@HyundaiWorldwide", "@HyundaiUSA"],
 "kia": ["@Kia", "@KiaWorldwide", "@KiaAmerica"], "genesis": ["@GenesisMotor", "@GenesisWorldwide"], "kgm": ["@KGMobility"],
 "bmw": ["@BMW"], "mini": ["@MINI"], "mercedes benz": ["@MercedesBenz", "@MercedesBenzUSA"], "mercedes amg": ["@MercedesAMG"],
 "audi": ["@Audi", "@AudiUSA"], "volkswagen": ["@Volkswagen", "@VW"], "skoda": ["@SkodaStoryboard", "@SkodaAuto"], "cupra": ["@CUPRAofficial"],
 "porsche": ["@Porsche"], "bentley": ["@BentleyMotors"], "lamborghini": ["@Lamborghini"], "bugatti": ["@Bugatti"], "rolls royce": ["@RollsRoyceMotorCars"],
 "ferrari": ["@Ferrari"], "maserati": ["@Maserati"], "alfa romeo": ["@AlfaRomeo"], "fiat": ["@Fiat"], "abarth": ["@Abarth"], "lancia": ["@Lancia"],
 "jeep": ["@Jeep"], "dodge": ["@Dodge"], "ram": ["@RamTrucks"], "chrysler": ["@Chrysler"], "peugeot": ["@Peugeot"], "citroen": ["@Citroen"],
 "ds": ["@DSAutomobiles"], "opel": ["@Opel"], "renault": ["@Renault", "@RenaultGroup"], "dacia": ["@Dacia"], "alpine": ["@AlpineCars"],
 "volvo": ["@VolvoCars"], "polestar": ["@Polestar"], "ford": ["@Ford", "@FordEurope"], "lincoln": ["@LincolnMotorCo"],
 "chevrolet": ["@chevrolet"], "gmc": ["@GMC"], "cadillac": ["@Cadillac"], "buick": ["@Buick"], "tesla": ["@Tesla"], "rivian": ["@Rivian"],
 "lucid": ["@LucidMotors"], "scout": ["@ScoutMotors"], "jaguar": ["@Jaguar"], "land rover": ["@LandRover", "@RangeRover"], "aston martin": ["@AstonMartin"],
 "mclaren": ["@McLaren"], "lotus": ["@LotusCars"], "morgan": ["@MorganMotorCompany"], "mahindra": ["@MahindraAuto", "@MahindraRise"],
 "tata": ["@TataMotorsCars", "@TataMotors"], "byd": ["@BYD", "@BYDAutoGlobal"], "denza": ["@DENZAGlobal"], "yangwang": ["@YANGWANG"],
 "geely": ["@GeelyAuto", "@GeelyGlobal"], "zeekr": ["@ZEEKRGlobal"], "lynk co": ["@LynkCo"], "chery": ["@CheryInternational"], "omoda": ["@OMODAGlobal"],
 "jaecoo": ["@JAECOOGlobal"], "exeed": ["@EXEEDGlobal"], "haval": ["@HAVALGlobal"], "great wall": ["@GWMGlobal"], "tank": ["@TANKGlobal"],
 "ora": ["@ORAGlobal"], "changan": ["@ChanganAutoGlobal"], "deepal": ["@DeepalGlobal"], "avatr": ["@AVATRGlobal"], "xpeng": ["@XPENGMotors"],
 "nio": ["@NIOGlobal"], "li auto": ["@LiAuto"], "leapmotor": ["@LeapmotorGlobal"], "xiaomi": ["@Xiaomi"], "hongqi": ["@HongqiGlobal"],
 "mg": ["@MGMotorUK", "@MGMotorIndia"], "vinfast": ["@VinFastAuto"], "aito": ["@AITOAuto"], "voyah": ["@VOYAHGlobal"], "jetour": ["@JETOURGlobal"],
 "proton": ["@ProtonCars"], "perodua": ["@PeroduaOfficial"], "togg": ["@togg"], "ineos": ["@INEOSGrenadier"], "koenigsegg": ["@koenigsegg"],
 "pagani": ["@PaganiAutomobili"], "rimac": ["@RimacAutomobili"], "lada": ["@LADA_official", "@ladaru"], "moskvich": ["@moskvich_auto"],
 "aurus": ["@AurusMotors"], "evolute": ["@evolute_auto"], "tenet": ["@tenet_auto"], "solaris": ["@solaris_auto"], "volga": ["@volga_auto"],
 "xcite": ["@xcite_auto"], "sollers": ["@SollersAuto"], "gaz": ["@GAZ_official", "@gazgroup"], 
}
ALIAS = {"lada": ["лада"], "moskvich": ["москвич"], "gaz": ["газ"], "volga": ["волга"]}
VAR = {"pro", "max", "plus", "ultra", "mini", "lite", "l", "s", "x", "xl", "sport", "e", "ev", "dm", "gt", "rs", "cross", "coupe", "touring", "long", "phev"}
norm = lambda s: re.sub(r"[^a-z0-9а-яё+]+", " ", (s or "").lower().replace("+", " plus ").replace("š", "s").replace("ë", "e").replace("é", "e")).split()

def get(ep, **p):
    p["key"] = KEY
    for i in range(5):
        try:
            with urllib.request.urlopen(API + ep + "?" + urllib.parse.urlencode(p), timeout=30) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < 4: time.sleep(20 * (i + 1)); continue
            if e.code == 404: return {"items": []}
            raise

def match(mt, tt):
    n = len(mt)
    for i in range(len(tt) - n + 1):
        if tt[i:i + n] == mt and (i + n == len(tt) or tt[i + n] not in VAR or tt[i + n] in mt): return True
    return False

def main():
    prev = sys.argv[1] if len(sys.argv) > 1 else None
    out = json.load(open(f"{prev}/videos.json")) if prev and os.path.exists(f"{prev}/videos.json") else {}
    BADCH = {"212 Oman Official", "ACE Official", "Adess bringka OFFICIAL", "Capricorn Sims", "พี่อะตอม&น้องออโต้"}
    out = {k: [v for v in vs if v["channel"].strip() not in BADCH] for k, vs in out.items()}
    out = {k: v for k, v in out.items() if v}
    models = []
    for p in sorted(glob.glob("data/seed/vehicles/*.json")):
        models += json.load(open(p)).get("models", [])
    by = {}
    for m in models: by.setdefault(" ".join(norm(m["brand"])), []).append(m)
    used = 0; PAGES = int(os.environ.get("PAGES", "30")); chans = {}
    for b, ms in sorted(by.items()):
        hs = H.get(b)
        vids = []
        for h in (hs or [None]):
            try:
                if h:
                    r = get("channels", part="contentDetails,snippet", forHandle=h); used += 1
                    items = r.get("items", [])
                else:
                    items = []
                if not items:
                    if hs and (h != hs[-1] or chans.get(b + "*")): continue
                    sr = get("search", part="snippet", q=b + " official", type="channel", maxResults=10); used += 100
                    time.sleep(2)
                    ids = [x["snippet"]["channelId"] for x in sr.get("items", []) if norm(x["snippet"]["channelTitle"])[:len(norm(b))] == norm(b)
                           and not re.search(r"sims|fan|club|dealer|motors? ltd|review|tv\b|news", x["snippet"]["channelTitle"], re.I)]
                    if not ids: print("no channel", b, h); continue
                    r = get("channels", part="contentDetails,snippet,statistics", id=",".join(ids[:5])); used += 1
                    items = sorted([it for it in r.get("items", []) if int(it.get("statistics", {}).get("subscriberCount", 0) or 0) >= 50000],
                                   key=lambda it: -int(it.get("statistics", {}).get("subscriberCount", 0) or 0))[:1]
                    if not items: continue
                    print("found by search", b, items[0]["snippet"]["title"])
                it = items[0]; up = it["contentDetails"]["relatedPlaylists"]["uploads"]; chans[h or b] = {"id": it["id"], "title": it["snippet"]["title"]}; chans[b + "*"] = True
                tok = None
                for _ in range(PAGES):
                    q = dict(part="snippet", playlistId=up, maxResults=50)
                    if tok: q["pageToken"] = tok
                    pr = get("playlistItems", **q); used += 1
                    for x in pr.get("items", []):
                        sn = x["snippet"]; vid = sn.get("resourceId", {}).get("videoId")
                        if vid and sn.get("title") not in ("Private video", "Deleted video") and sn.get("publishedAt", "") >= "2019-06":
                            vids.append({"video_id": vid, "title": sn["title"], "channel": it["snippet"]["title"], "channel_id": it["id"],
                                         "published_at": sn.get("publishedAt", "")})
                    tok = pr.get("nextPageToken")
                    if not tok or (pr.get("items") and pr["items"][-1]["snippet"].get("publishedAt", "9") < "2019-06"): break
            except Exception as e:
                print("err", b, h, e)
        print(b, "videos:", len(vids), "quota ~", used, flush=True)
        btoks = [norm(b)] + [[a] for a in ALIAS.get(b, [])]
        for m in ms:
            key = f"{m['cat']}|{m['brand']}|{m['name']}"
            mt = norm(re.sub(r"\s*\([^)]*\)", "", m["name"]))
            if not mt: continue
            short = len(" ".join(mt)) <= 3
            hits = []
            for v in vids:
                tt = norm(v["title"])
                if not match(mt, tt): continue
                if short and not any(match(bt, tt) for bt in btoks): continue
                if v["published_at"][:4] < str(m["year"] - 1): continue
                if re.search(r"first[- ]generation|years of|history|heritage|anniversary|legend|classic|race|racing|rally|motorsport|gaming|game", v["title"], re.I): continue
                hits.append(v)
            if not hits: continue
            hits.sort(key=lambda v: (0 if re.search(r"introduc|official|launch|trailer|film|reveal|world premiere|премьер|представ", v["title"], re.I) else 1, v["published_at"]))
            have = {x["video_id"] for x in out.get(key, [])}
            new = [dict(v, source_type="manufacturer", embed_allowed=True, verified_at=datetime.date.today().isoformat()) for v in hits if v["video_id"] not in have]
            out[key] = (out.get(key, []) + new)[:4]
        if used > 9000: print("quota guard"); break
    os.makedirs("out", exist_ok=True)
    json.dump(out, open("out/videos.json", "w"), ensure_ascii=False, indent=1)
    chans = {k: v for k, v in chans.items() if not k.endswith("*")}
    json.dump(chans, open("out/channels.json", "w"), ensure_ascii=False, indent=1)
    print("models with video:", len(out), "quota used ~", used)

if __name__ == "__main__":
    main()
