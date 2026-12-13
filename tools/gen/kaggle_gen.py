"""Kaggle (бесплатный GPU): перерисовка фото по промпту владельца открытой моделью Qwen-Image-Edit-2509 (Apache-2.0).
Image 1 = фон раздела (media/studio/bg), Image 2 = фото модели с Commons. Промпт — дословно из media/studio/PROMPTS.md.
Задания берёт из публичного репозитория, результат кладёт в /kaggle/working/out (<id>_<n>.webp + meta.json).
Переменные: REPO (owner/name), START, COUNT, MAX_MIN (минут на сессию)."""
import os, sys, io, json, time, re, subprocess, urllib.request
T0 = time.time()
REPO = os.environ.get("REPO", "kavvvaki/smartgesta-site"); START = int(os.environ.get("START", "0")); COUNT = int(os.environ.get("COUNT", "200"))
MAX_MIN = float(os.environ.get("MAX_MIN", "690"))
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "git+https://github.com/huggingface/diffusers", "transformers>=4.51", "accelerate", "bitsandbytes", "peft"], check=False)
import torch
from PIL import Image
from diffusers import QwenImageEditPlusPipeline, QwenImageTransformer2DModel, BitsAndBytesConfig as DB
from transformers import Qwen2_5_VLForConditionalGeneration, BitsAndBytesConfig as TB

def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SmartgestaBot/0.1 (https://smartgesta.com)"})
            return urllib.request.urlopen(req, timeout=60).read()
        except Exception as e:
            time.sleep(3 + 5 * i); err = e
    raise err
prompts = get(RAW + "media/studio/PROMPTS.md").decode()
PROMPT = re.findall(r"```\n(.*?)\n```", prompts, re.S)[1]          # промпт 2 (постановка на фон)
POS, NEG = PROMPT.split("\nNegative:")[0].strip(), PROMPT.split("Negative:")[1].strip()
jobs = json.loads(get(RAW + "media/gen/jobs.json"))[START:START + COUNT]
M = "Qwen/Qwen-Image-Edit-2509"
dt = torch.bfloat16
tr = QwenImageTransformer2DModel.from_pretrained(M, subfolder="transformer", torch_dtype=dt,
        quantization_config=DB(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=dt, llm_int8_skip_modules=["transformer_blocks.0.img_mod"]))
te = Qwen2_5_VLForConditionalGeneration.from_pretrained(M, subfolder="text_encoder", torch_dtype=dt,
        quantization_config=TB(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=dt))
pipe = QwenImageEditPlusPipeline.from_pretrained(M, transformer=tr, text_encoder=te, torch_dtype=dt)
steps, cfg = 40, 4.0
try:  # ускоритель Lightning (8 шагов), если доступен
    pipe.load_lora_weights("lightx2v/Qwen-Image-Lightning", weight_name="Qwen-Image-Edit-2509/Qwen-Image-Edit-2509-Lightning-8steps-V1.0-bf16.safetensors")
    steps, cfg = 8, 1.0; print("lightning on")
except Exception as e:
    print("lightning off:", e)
pipe.enable_model_cpu_offload()
os.makedirs("/kaggle/working/out", exist_ok=True)
meta = {}; bgs = {}
for j in jobs:
    if (time.time() - T0) / 60 > MAX_MIN: break
    if j["bg"] not in bgs: bgs[j["bg"]] = Image.open(io.BytesIO(get(RAW + j["bg"]))).convert("RGB")
    bg = bgs[j["bg"]]; out = []
    for n, s in enumerate(j["src"]):
        try:
            obj = Image.open(io.BytesIO(get(s["url"]))).convert("RGB")
            t = time.time()
            img = pipe(image=[bg, obj], prompt=POS, negative_prompt=NEG, num_inference_steps=steps, true_cfg_scale=cfg,
                       generator=torch.manual_seed(int(j["id"]) * 10 + n)).images[0]
            name = f"{j['id']}_{n}.webp"; img.save("/kaggle/working/out/" + name, "WEBP", quality=90)
            out.append({**s, "gen": name, "sec": round(time.time() - t)}); print(j["id"], n, round(time.time() - t), "s", flush=True)
        except Exception as e:
            print("fail", j["id"], n, e, flush=True)
    if out: meta[j["id"]] = {"cat": j["cat"], "title": j["title"], "ai": True, "model": M, "prompt": "media/studio/PROMPTS.md#2", "images": out}
    json.dump(meta, open("/kaggle/working/out/meta.json", "w"), ensure_ascii=False)
print("done", len(meta))
