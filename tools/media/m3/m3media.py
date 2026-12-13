import json,os
st=json.load(open('/home/claude/m3/state.json'))
rej=set(json.load(open('/home/claude/tools_m3/reject.json'))) if os.path.exists('/home/claude/tools_m3/reject.json') else set()
out={}
for k,m in st['media'].items():
  if k in rej: continue
  m['images'][0]['studio']=False; out[k]=m
json.dump(out,open('/home/claude/m3/media.json','w'),ensure_ascii=False)
print(len(out))
from PIL import Image, ImageOps
for k in out:
    p=f'/home/claude/m3/card/{k}.webp'; f=f'/home/claude/m3/full/{k}_0.webp'
    if Image.open(p).size==(640,640) or not os.path.exists(f): continue
    ImageOps.fit(Image.open(f).convert('RGB'),(640,640),Image.LANCZOS,centering=(0.5,0.55)).save(p,quality=86)
