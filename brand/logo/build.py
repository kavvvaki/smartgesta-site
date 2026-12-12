from mark import *
def bg(P,W,H,rings=True,rx=0):
    s=f'<defs><radialGradient id="bgg{W}{H}{P["bg1"][1:]}" cx="50%" cy="40%" r="75%"><stop offset="0" stop-color="{P["bg2"]}"/><stop offset="1" stop-color="{P["bg1"]}"/></radialGradient></defs><rect width="{W}" height="{H}" rx="{rx}" fill="url(#bgg{W}{H}{P["bg1"][1:]})"/>'
    if rings and P is not PAL["light"]:
        for r in range(60,int(max(W,H)*0.75),34): s+=f'<circle cx="{W/2}" cy="{H*0.42}" r="{r}" fill="none" stroke="#ffffff" stroke-opacity="0.05"/>'
    return s
def svg(W,H,inner): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{inner}</svg>'
out={}
for name,P in PAL.items():
    for v in ("full","minimal"):
        # квадратный знак с надписью (как оригинал)
        w,wd=word(P,0,0,92)
        s=bg(P,1024,1024)+f'<g transform="translate(170 130) scale(3)">{mark(P,v)}</g>'+f'<g transform="translate({(1024-wd)/2:.1f} 860)">{w}</g>'
        out[f"square_{name}_{v}"]=svg(1024,1024,s)
        # горизонтальный
        w,wd=word(P,0,0,96)
        s=bg(P,1400,400,False)+f'<g transform="translate(70 40) scale(1.6)">{mark(P,v)}</g><g transform="translate(420 245)">{w}</g>'
        out[f"horiz_{name}_{v}"]=svg(1400,400,s)
        # иконка / аватар
        s=bg(P,512,512,True,0 if name!="light" else 0)+f'<g transform="translate(-6 30) scale(2.3)">{mark(P,v)}</g>'
        out[f"icon_{name}_{v}"]=svg(512,512,s)
# аватар-усиленный: только «умный переключатель» крупно + орбита
for name in ("classic","aurora","violet"):
    P=PAL[name]; k,d=defs(P)
    s=bg(P,512,512)+d+f'''<circle cx="256" cy="256" r="150" fill="none" stroke="url(#r{k})" stroke-width="30"/>
<rect x="168" y="214" width="176" height="84" rx="42" fill="url(#r{k})"/><circle cx="302" cy="256" r="31" fill="#fff"/>
<path d="M70 330 C 140 430, 360 420, 450 210" fill="none" stroke="url(#o{k})" stroke-width="20" stroke-linecap="round"/>'''+plane(452,196,-62,3.0,P["p1"])
    out[f"avatar_{name}"]=svg(512,512,s)
import os,subprocess
os.makedirs("out",exist_ok=True)
for n,s in out.items(): open(f"out/{n}.svg","w").write(s)
print(len(out))
