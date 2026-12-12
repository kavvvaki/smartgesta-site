import math, glyphs
def plane(cx,cy,ang,s,fill):
    # силуэт самолёта, нос вправо
    pts=[(16,0),(13,-1.6),(3,-1.8),(-5,-12),(-9,-12),(-4,-1.8),(-11,-1.6),(-14,-6),(-16.5,-6),(-14.5,0)]
    full=pts+[(x,-y) for x,y in reversed(pts[1:-1])]
    a=math.radians(ang); c,sn=math.cos(a),math.sin(a)
    d="M"+" L".join(f"{cx+(x*c-y*sn)*s:.2f},{cy+(x*sn+y*c)*s:.2f}" for x,y in full)+"Z"
    return f'<path d="{d}" fill="{fill}"/>'
PAL=dict(
 classic=dict(bg1="#0B0F3A",bg2="#24124F",c1="#FF7A3D",c2="#FF3D6E",p1="#2EE6FF",p2="#3B6BFF",knob="#FFFFFF",ink="#FFFFFF",acc="#2EE6FF"),
 aurora=dict(bg1="#06122B",bg2="#0E2A4F",c1="#FFB13D",c2="#FF5A3D",p1="#5CF2D6",p2="#2F80FF",knob="#FFFFFF",ink="#FFFFFF",acc="#5CF2D6"),
 violet=dict(bg1="#130B33",bg2="#2A0F4D",c1="#FF8A5B",c2="#FF2D87",p1="#8CF0FF",p2="#7B5CFF",knob="#FFFFFF",ink="#FFFFFF",acc="#8CF0FF"),
 light=dict(bg1="#FFFFFF",bg2="#F2F4FF",c1="#FF6A2E",c2="#F2335E",p1="#00B8E6",p2="#2F5BFF",knob="#FFFFFF",ink="#0B0F3A",acc="#1E7BFF"),
)
N=[0]
def defs(P):
    N[0]+=1;k=N[0]
    return k,f'''<defs><linearGradient id="r{k}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{P["c1"]}"/><stop offset="1" stop-color="{P["c2"]}"/></linearGradient>
<linearGradient id="p{k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{P["p1"]}"/><stop offset="1" stop-color="{P["p2"]}"/></linearGradient>
<linearGradient id="o{k}" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="{P["p2"]}"/><stop offset="1" stop-color="{P["p1"]}"/></linearGradient></defs>'''
def mark(P,variant="full"):
    """Знак в поле 200x200: смартфон, кружок с переключателем «умный режим», орбита с самолётом."""
    k,d=defs(P); s=d
    if variant!="minimal_noplane" :
        pass
    # телефон
    s+=f'<rect x="88" y="34" width="66" height="128" rx="16" fill="none" stroke="url(#p{k})" stroke-width="9"/>'
    s+=f'<path d="M110 47h22" stroke="url(#p{k})" stroke-width="6" stroke-linecap="round"/>'
    # орбита (задняя часть за кругом — рисуем до круга)
    orbit="M46 120 C 70 150, 140 140, 176 92"
    if variant=="full":
        s+=f'<path d="{orbit}" fill="none" stroke="url(#o{k})" stroke-width="7" stroke-linecap="round"/>'
    # круг-переключатель
    s+=f'<circle cx="78" cy="98" r="40" fill="{P["bg1"] if P is not PAL["light"] else "#FFFFFF"}"/>'
    s+=f'<circle cx="78" cy="98" r="36" fill="none" stroke="url(#r{k})" stroke-width="9"/>'
    s+=f'<rect x="52" y="85" width="52" height="26" rx="13" fill="url(#r{k})"/><circle cx="91" cy="98" r="9.5" fill="{P["knob"]}"/>'
    if variant=="full":
        s+=f'<path d="M46 120 C 52 128, 60 134, 70 138" fill="none" stroke="url(#o{k})" stroke-width="7" stroke-linecap="round"/>'
        s+=plane(182,84,-38,1.05,P["p1"])
    elif variant=="minimal":
        s+=f'<path d="M40 128 C 80 160, 150 140, 184 86" fill="none" stroke="url(#o{k})" stroke-width="7" stroke-linecap="round"/>'
        s+=f'<circle cx="184" cy="86" r="8" fill="{P["p1"]}"/>'
    return s
def word(P,x,base,size,font="sora",w=600):
    a=glyphs.Word("Smart",font,w,size,0,0); b=glyphs.Word("gesta",font,w,size,0,0)
    return (f'<g transform="translate({x} {base})">{a.path(P["ink"])}</g><g transform="translate({x+a.width+size*0.02:.1f} {base})">{b.path(P["acc"])}</g>', a.width+b.width+size*0.02)
