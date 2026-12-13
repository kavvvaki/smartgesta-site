"""Фирменные фоны миров: своя графика (без чужих фото), 1200x750, webp."""
import numpy as np, cv2, math, random
W,H=1200,750
OUT='/home/claude/smartgesta/web/prototype/v5/assets/bg/'
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def rad(cx,cy,r,col,a=1.0):
    d=np.sqrt(((xx-cx)/r[0])**2+((yy-cy)/r[1])**2); m=np.clip(1-d,0,1)**2*a
    return m[...,None]*np.array(col,np.float32)[None,None,:]
def base(top,bot):
    t=(yy/H)[...,None]; return np.array(top,np.float32)*(1-t)+np.array(bot,np.float32)*t
def blur(img,k): s=cv2.resize(img,(W//4,H//4)); s=cv2.GaussianBlur(s,(0,0),k); return cv2.resize(s,(W,H))
def floor(img,col,y0=0.68,n=14):
    L=np.zeros_like(img)
    for i in range(-n,n+1):
        x0=W/2+i*90; cv2.line(L,(int(W/2+i*8),int(H*y0)),(int(x0*1.0+i*260),H),col,1,cv2.LINE_AA)
    for j in range(8):
        y=int(H*y0+(H*(1-y0))*((j/8)**1.8)); cv2.line(L,(0,y),(W,y),col,1,cv2.LINE_AA)
    m=np.clip((yy/H-y0)/(1-y0),0,1)[...,None]; return img+L*m*0.55
def save(name,img): cv2.imwrite(OUT+name+'.webp',np.clip(img,0,255).astype(np.uint8)[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,82])
random.seed(7)
# мобильные: студия, неоновое кольцо-подиум
img=base((8,6,22),(3,3,8))+rad(W*.7,H*.35,(520,420),(70,40,170),1)+rad(W*.85,H*.15,(300,260),(20,160,220),.8)
img=blur(img,6); cv2.ellipse(img,(int(W*.68),int(H*.82)),(300,52),0,0,360,(46,230,255),3,cv2.LINE_AA)
g=np.zeros_like(img); cv2.ellipse(g,(int(W*.68),int(H*.82)),(300,52),0,0,360,(46,180,255),14); img+=blur(g,4)*.9
save('mobile',img)
# компьютеры: тёмно-синяя плата, дорожки
img=base((4,8,24),(2,3,10))+rad(W*.72,H*.4,(560,420),(40,60,200),1)
L=np.zeros_like(img)
for k in range(70):
    x=random.randrange(W);y=random.randrange(H);pts=[(x,y)]
    for s in range(4):
        x+=random.choice([-1,1])*random.randrange(40,160)*(s%2==0);y+=random.choice([-1,1])*random.randrange(30,120)*(s%2==1);pts.append((x,y))
    cv2.polylines(L,[np.array(pts,np.int32)],False,(70,120,255),1,cv2.LINE_AA);cv2.circle(L,pts[-1],3,(140,190,255),-1,cv2.LINE_AA)
img+=L*0.35+blur(L,3)*1.2; img=floor(img,(80,110,255)); save('computers',img)
# транспорт: ночная дорога, световые следы
img=base((10,6,18),(4,3,6))+rad(W*.6,H*.55,(700,300),(160,60,20),.7)
L=np.zeros_like(img)
for k in range(40):
    y=int(H*(0.55+random.random()*0.35)); c=(255,120,40) if k%2 else (255,40,80)
    cv2.line(L,(random.randrange(-200,W//2),y),(W+200,y-random.randrange(20,140)),c,random.choice([1,2]),cv2.LINE_AA)
img+=L*0.6+blur(L,4)*2; save('transport',img)
# авиация: закатное небо
img=base((10,20,52),(220,120,90))*np.clip(yy/H*1.2,0,1)[...,None]+base((6,10,30),(30,40,90))*(1-np.clip(yy/H*1.2,0,1))[...,None]
img+=rad(W*.75,H*.78,(700,200),(255,160,80),.9)
for k in range(9): img+=rad(random.random()*W,H*(.2+random.random()*.4),(random.randrange(150,380),random.randrange(20,50)),(60,60,90),.25)
img=blur(img,3); save('aviation',img)
# вода: глубокая бирюза, линии волн
img=base((3,22,40),(1,8,16))+rad(W*.7,H*.3,(600,300),(20,140,170),.8)
L=np.zeros_like(img)
for j in range(26):
    y0=H*.55+j*14+j*j*.6; pts=[(x,int(y0+math.sin(x/90+j)*6*(1+j/10))) for x in range(0,W+20,20)]
    cv2.polylines(L,[np.array(pts,np.int32)],False,(46,200,230),1,cv2.LINE_AA)
img+=L*0.35+blur(L,3); save('water',img)
# электроника: розово-фиолетовая студия
img=base((18,5,20),(4,2,6))+rad(W*.7,H*.38,(520,420),(200,30,130),.9)+rad(W*.9,H*.1,(300,260),(120,60,255),.7)
img=floor(blur(img,6),(255,80,170)); save('electronics',img)
# промышленность: янтарная дымка, бетонная плоскость
img=base((20,12,6),(8,5,3))+rad(W*.7,H*.45,(700,380),(200,110,20),.9)+rad(W*.2,H*.2,(400,300),(90,50,10),.5)
img=floor(blur(img,5),(255,170,60)); save('industry',img)
print('ok')
