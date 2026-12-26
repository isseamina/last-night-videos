# Colors for a man: skin toned to match his face, dyed cloth. Colors come from "colors" in person.json.
import json,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G
W=json.load(open('person.json'));C=W['colors'];hc,bc=W['headcode'],W.get('bodycode','m021');tan=np.array(C['tan'])
rd=lambda f:np.asarray(Image.open(f).convert('RGB')).astype(float)/255
S=lambda a,n,s:Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).resize((s,s),3).save(n,quality=91)
h,b,b2=rd(f'rbx/{hc}_head_color.tga'),rd(f'rbx/{bc}_body_color.tga'),rd(f'rbx/{bc}_head_color.tga')
q_=C.get('tonepatch',[.332,.371,.3125,.371] if hc[0]=='f' else [.4,.6,.4,.6]);H=np.median(h[int(h.shape[0]*q_[0]):int(h.shape[0]*q_[1]),int(h.shape[1]*q_[2]):int(h.shape[1]*q_[3])].reshape(-1,3),0);sk=b[(b[...,0]>.45)&(b[...,0]>b[...,2]*1.15)];B=np.median(sk,0);g=(H/B)**.85;print('tones',H,B)
S(h*tan,'tx/head.jpg',2048);S(b*g*tan,'tx/body.jpg',2048);S(b2*g*tan,'tx/neck.jpg',1024)
for n,o,s in((hc+'_head','head_n',2048),(bc+'_body','body_n',1024),(bc+'_head','neck_n',1024)):Image.open(f'rbx/{n}_normal.tga').convert('RGB').resize((s,s),3).save(f'tx/{o}.jpg',quality=90)
def tint(src,out,col,con=1.1,dust=0):
    a=np.asarray(Image.open(src).convert('L').resize((1024,1024))).astype(float)/255;a=(1+(a/a.mean()-1)*con)[...,None]*np.array(col);r=np.random.default_rng(3);nz=lambda q:(lambda v:v/v.std())(G(r.normal(size=(1024,1024)),q,mode='wrap'));a=a*(1+.045*nz(60)+.03*nz(18))[...,None] # sun-worn, a little uneven
    m=np.clip(.35+.22*nz(90)+.10*nz(9),0,1)[...,None]
    S(a*(1-m*dust)+np.array([.86,.83,.77])*m*dust,out,1024)
L='tx/rough_linen_diff.jpg'
for k in('linen','clavi','scarf','border'):tint(L,f'tx/c_{k}.jpg',C.get(k,[.5,.4,.3]),dust=C.get('dust',0) if k in('scarf','linen') else 0)
tint('tx/poly_wool_herringbone_diff.jpg','tx/c_wool.jpg',C.get('wool',[.3,.2,.1]),.9);tint('tx/brown_leather_albedo.jpg','tx/c_leather.jpg',C.get('leather',[.30,.18,.10]),1)
for n in('rough_linen','poly_wool_herringbone','brown_leather'):Image.open(f'tx/{n}_nor_gl.jpg').resize((1024,1024)).save(f'tx/n_{n}.jpg',quality=85)
if 'armour' in C:tint('tx/brown_leather_albedo.jpg','tx/c_armour.jpg',C['armour'],.8)
if 'plaid' in C: # woven checks, British style
    base=np.asarray(Image.open('tx/c_linen.jpg')).astype(float)/255;v=np.arange(1024)/1024;wv=lambda t,cs:sum(np.clip(1.5-np.abs(((t-c+.5)%1)-.5)/w*1.5,0,1)*a for c,w,a in cs);A,B_=np.array(C['plaid'][0]),np.array(C['plaid'][1]);tw=(.5+.5*np.sign(np.sin((np.arange(1024)[:,None]+np.arange(1024)[None])*2*np.pi/8)))
    wide=[(.0,.11,1),(.5,.11,1)];thin=[(.25,.016,1),(.75,.016,1),(.21,.007,.8),(.29,.007,.8),(.71,.007,.8),(.79,.007,.8)];g=base.mean(-1,keepdims=True)/base.mean()
    for ax in(0,1):
        t=v[:,None]*np.ones((1,1024)) if ax==0 else v[None]*np.ones((1024,1));th=(tw if ax==0 else 1-tw)
        for cs,co in((wide,A),(thin,B_)):
            k=(np.clip(wv(t,cs),0,1)*(.30+.55*th))[...,None];base=base*(1-k)+co*g*k
    S(base,'tx/c_linen.jpg',1024)
Image.new('RGBA',(8,8)).save('tx/hair.png')
