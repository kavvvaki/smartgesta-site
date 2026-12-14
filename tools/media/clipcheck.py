"""Проверка кадра нейросетью CLIP (open_clip, локально): на снимке именно устройство нужной категории, а не чехол, карточка, текст, интерфейс.
  from clipcheck import is_device; ok, score, label = is_device(pil_rgba, "phones")"""
import os
import numpy as np
from PIL import Image
_M = None
POS = {
 "phones": ["a product photo of a smartphone", "a product photo of a foldable smartphone", "the back of a smartphone with cameras",
            "the thin side edge of a smartphone", "two smartphones front and back", "several smartphones in different colors"],
 "tablets": ["a product photo of a tablet computer", "the back of a tablet"],
 "smartwatches": ["a product photo of a smartwatch"],
 "cars": ["a product photo of a car", "a car side view", "the rear of a car"],
 "laptops": ["a product photo of a laptop"],
}
NEG = ["a phone case", "a leather wallet", "a speech bubble with text", "a screenshot of an app interface", "a credit card", "a wireless charger",
       "a lanyard or strap", "a close-up of a camera lens", "a word written in text", "a red circle icon", "a photo of a person", "an empty rounded rectangle",
       "a calendar", "a landscape photo", "a keyboard", "a game screenshot", "a cable",
       "a smartphone attached to a round magsafe charger with a cable", "four smartphones standing in a row"]

def _load():
    global _M
    if _M is None:
        import open_clip, torch
        m, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
        tok = open_clip.get_tokenizer("ViT-B-32"); m.eval()
        _M = (m, pre, tok, torch, {})
    return _M

def is_device(img, cat="phones", thr=0.55):
    m, pre, tok, torch, cache = _load()
    if cat not in cache:
        labels = POS.get(cat, POS["phones"]) + NEG
        with torch.no_grad():
            t = m.encode_text(tok(labels)); t /= t.norm(dim=-1, keepdim=True)
        cache[cat] = (labels, t)
    labels, t = cache[cat]
    im = img.convert("RGBA"); bg = Image.new("RGBA", im.size, (235, 235, 238, 255)); bg.alpha_composite(im)
    with torch.no_grad():
        v = m.encode_image(pre(bg.convert("RGB")).unsqueeze(0)); v /= v.norm(dim=-1, keepdim=True)
        p = (100 * v @ t.T).softmax(dim=-1)[0].numpy()
    npos = len(POS.get(cat, POS["phones"]))
    score = float(p[:npos].sum()); best = labels[int(p.argmax())]
    return score >= thr, score, best

VIEWS = ["the front of a smartphone showing its screen", "a smartphone at an angle", "the thin side edge of a smartphone",
         "the back of a smartphone with cameras"]
def view_rank(img):
    """Порядок для «Поворота»: экран → под углом → торец → спинка. Возвращает 0..3."""
    m, pre, tok, torch, cache = _load()
    if "_views" not in cache:
        with torch.no_grad():
            t = m.encode_text(tok(VIEWS)); t /= t.norm(dim=-1, keepdim=True)
        cache["_views"] = t
    im = img.convert("RGBA")
    a = np.array(im)[..., 3]; ys, xs = np.where(a > 128)
    if len(ys) and (xs.max() - xs.min() + 1) / (ys.max() - ys.min() + 1) < 0.3: return 2
    bg = Image.new("RGBA", im.size, (235, 235, 238, 255)); bg.alpha_composite(im)
    with torch.no_grad():
        v = m.encode_image(pre(bg.convert("RGB")).unsqueeze(0)); v /= v.norm(dim=-1, keepdim=True)
        p = (100 * v @ cache["_views"].T).softmax(dim=-1)[0].numpy()
    return int(p.argmax())

COUNT = ["one smartphone", "two smartphones, front and back", "three or more smartphones in a row in different colors"]
def many(img):
    """True, если на кадре ряд из 3+ аппаратов (линейка цветов) — такой кадр не относится к одному цвету."""
    m, pre, tok, torch, cache = _load()
    if "_cnt" not in cache:
        with torch.no_grad():
            t = m.encode_text(tok(COUNT)); t /= t.norm(dim=-1, keepdim=True)
        cache["_cnt"] = t
    im = img.convert("RGBA"); bg = Image.new("RGBA", im.size, (235, 235, 238, 255)); bg.alpha_composite(im)
    with torch.no_grad():
        v = m.encode_image(pre(bg.convert("RGB")).unsqueeze(0)); v /= v.norm(dim=-1, keepdim=True)
        p = (100 * v @ cache["_cnt"].T).softmax(dim=-1)[0].numpy()
    return int(p.argmax()) == 2
