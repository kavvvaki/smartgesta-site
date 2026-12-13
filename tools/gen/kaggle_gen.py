"""Kaggle (бесплатный GPU, 2×T4): перерисовка фото по промпту владельца открытой моделью Qwen-Image-Edit-2509 (Apache-2.0).
Image 1 = фон раздела (media/studio/bg), Image 2 = фото модели с Commons. Промпт — дословно из media/studio/PROMPTS.md (промпт 2).
Задания берёт из публичного репозитория, результат кладёт в /kaggle/working/out (<id>_<n>.webp + meta.json).
Переменные: REPO (owner/name), START, COUNT, MAX_MIN (минут на сессию)."""
import os, sys, io, json, time, re, subprocess, urllib.request
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
T0 = time.time()
REPO = os.environ.get("REPO", "kavvvaki/smartgesta-site"); START = int(os.environ.get("START", "0")); COUNT = int(os.environ.get("COUNT", "200"))
MAX_MIN = float(os.environ.get("MAX_MIN", "690"))
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "git+https://github.com/huggingface/diffusers", "transformers>=4.51", "accelerate", "bitsandbytes", "peft"], check=False)
import torch
from PIL import Image
from diffusers import QwenImageEditPlusPipeline
from diffusers.quantizers import PipelineQuantizationConfig

def get(url, tries=4):
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SmartgestaBot/0.1 (https://smartgesta.com)"})
            return urllib.request.urlopen(req, timeout=60).read()
        except Exception as e:
            err = e; time.sleep(3 + 5 * i)
    raise err

prompts = get(RAW + "media/studio/PROMPTS.md").decode()
PROMPT = re.findall(r"```\n(.*?)\n```", prompts, re.S)[1]          # промпт 2 (постановка на фон)
POS, NEG = PROMPT.split("\nNegative:")[0].strip(), PROMPT.split("Negative:")[1].strip()
jobs = json.loads(get(RAW + "media/gen/jobs.json"))[START:START + COUNT]
print("gpus:", torch.cuda.device_count(), [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())], flush=True)

M = "Qwen/Qwen-Image-Edit-2509"
dt = torch.bfloat16
pq = PipelineQuantizationConfig(quant_backend="bitsandbytes_4bit",
        quant_kwargs={"load_in_4bit": True, "bnb_4bit_quant_type": "nf4", "bnb_4bit_compute_dtype": dt},
        components_to_quantize=["transformer", "text_encoder"])
pipe = QwenImageEditPlusPipeline.from_pretrained(M, torch_dtype=dt, quantization_config=pq, device_map="balanced")
print("devices:", getattr(pipe, "hf_device_map", None), flush=True)
steps, cfg = 40, 4.0
try:  # ускоритель Lightning (8 шагов), если доступен
    pipe.load_lora_weights("lightx2v/Qwen-Image-Lightning", weight_name="Qwen-Image-Edit-2509/Qwen-Image-Edit-2509-Lightning-8steps-V1.0-bf16.safetensors")
    steps, cfg = 8, 1.0; print("lightning on", flush=True)
except Exception as e:
    print("lightning off:", e, flush=True)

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
            print("fail", j["id"], n, repr(e)[:300], flush=True)
    if out: meta[j["id"]] = {"cat": j["cat"], "title": j["title"], "ai": True, "model": M, "prompt": "media/studio/PROMPTS.md#2", "images": out}
    json.dump(meta, open("/kaggle/working/out/meta.json", "w"), ensure_ascii=False)
print("done", len(meta))
