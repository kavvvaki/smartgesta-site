import sys
def S(top="#2A3140",bot="url(#gb)",pw="#FFC83D",traces=True,stroke="#0000"):
    d='''<defs><linearGradient id="gb" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#18C8F0"/><stop offset="1" stop-color="#3B7BFF"/></linearGradient>
<linearGradient id="gt" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3A4256"/><stop offset="1" stop-color="#1E2430"/></linearGradient></defs>'''
    # верхняя и нижняя «плата» — ломаные с толстой обводкой, повёрнутые на 180°
    t='M162 30 L66 84 L100 106'
    b='M38 170 L134 116 L100 94'
    s=d+f'<path d="{t}" fill="none" stroke="{top}" stroke-width="34" stroke-linejoin="round" stroke-linecap="butt"/><circle cx="100" cy="106" r="17" fill="{top}"/>'
    s+=f'<path d="{b}" fill="none" stroke="BGC" stroke-width="44" stroke-linejoin="round" stroke-linecap="butt"/><circle cx="100" cy="94" r="22" fill="BGC"/>'
    s+=f'<path d="{b}" fill="none" stroke="{bot}" stroke-width="34" stroke-linejoin="round" stroke-linecap="butt"/><circle cx="100" cy="94" r="17" fill="{bot}"/>'
    if traces:
        s+='<g fill="none" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">'
        s+='<path d="M148 34 L114 53 M152 44 L126 59 L112 59" stroke="#8FE9FF" opacity=".75"/><circle cx="150" cy="33" r="2.6" fill="#8FE9FF" stroke="none"/><circle cx="154" cy="43" r="2.6" fill="#8FE9FF" stroke="none"/>'
        s+='<rect x="70" y="78" width="12" height="12" rx="2" stroke="#8FE9FF" opacity=".8"/>'
        s+='<path d="M52 166 L86 147 M48 156 L74 141 L88 141" stroke="#0B2A4A" opacity=".55"/><circle cx="50" cy="167" r="2.6" fill="#0B2A4A" opacity=".55" stroke="none"/>'
        s+='<rect x="118" y="110" width="12" height="12" rx="2" stroke="#0B2A4A" opacity=".6"/>'
        s+='</g>'
    # кнопка питания на стыке
    s+=f'<circle cx="100" cy="100" r="12.5" fill="#0B0E15" stroke="BGC" stroke-width="3"/><path d="M94.5 95.5 A8 8 0 1 0 105.5 95.5" fill="none" stroke="{pw}" stroke-width="3.4" stroke-linecap="round"/><path d="M100 91v9" stroke="{pw}" stroke-width="3.4" stroke-linecap="round"/>'
    return s
if __name__=="__main__":
    for name,tr in (("full",True),("icon",False)):
        for bg,fn in (("#0B0E15","dark"),("#FFFFFF","light")):
            top="url(#gt)" if fn=="dark" else "#262C3A"
            open(f"S_{name}_{fn}.svg","w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><rect width="200" height="200" rx="{44 if name=="icon" else 0}" fill="{bg}"/>{S(top=top,traces=tr).replace("BGC",bg)}</svg>')
