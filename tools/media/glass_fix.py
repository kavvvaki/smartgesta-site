import numpy as np, cv2
def interior(a):
    al=a[...,3]; m=(al>40).astype(np.uint8)
    h,w=m.shape; ff=np.pad(m,1).copy(); mask=np.zeros((h+4,w+4),np.uint8)
    cv2.floodFill(ff,mask,(0,0),2)
    inside=(ff[1:-1,1:-1]!=2).astype(np.uint8)
    return cv2.erode(inside,np.ones((7,7),np.uint8))
def glass_frac(a):
    ins=interior(a); n=ins.sum()
    return 0 if not n else float(((a[...,3]<235)&(ins>0)).sum())/n
def fix_glass(a):
    """Полупрозрачное матовое стекло внутри силуэта → непрозрачное (цвет самого стекла; почти пустые точки — по соседям). Контур не меняется."""
    ins=interior(a)>0; al=a[...,3]
    out=a.copy(); rgb=np.ascontiguousarray(out[...,:3])
    hole=((al<25)&ins).astype(np.uint8)
    if hole.any(): rgb=cv2.inpaint(rgb,hole,5,cv2.INPAINT_TELEA)
    out[...,:3]=rgb; out[...,3]=np.where(ins,255,al); return out
