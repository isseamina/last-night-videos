# Ages a face: takes real wrinkles from an older person's skin and fits them onto another face, then softens and drops the features.
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G,map_coordinates,zoom
from scipy.interpolate import RBFInterpolator
C=lambda p:np.array(p,float)*[1050/800,950/720]+[500,350]
DST=C([(245,175),(330,180),(468,180),(552,175),(290,110),(505,110),(340,122),(440,122),(372,288),(425,288),(340,280),(455,280),(398,300),(330,363),(398,365),(466,363),(398,385),(398,470),(398,10),(100,470),(700,470),(170,30),(630,30),(150,300),(650,300)])
SRC=C([(250,175),(345,178),(465,178),(552,175),(280,120),(530,118),(375,125),(440,125),(382,282),(430,282),(345,283),(465,283),(405,295),(310,365),(405,367),(500,365),(405,378),(405,470),(405,10),(105,470),(705,470),(180,30),(630,30),(150,300),(655,300)])
def load(f):return np.asarray(Image.open(f).convert('RGB')).astype(float)/255
def soft(pts,r,shape=(2048,2048)):
    y,x=np.mgrid[0:shape[0],0:shape[1]];m=np.zeros(shape)
    for px,py in pts:
        rx,ry=r if isinstance(r,tuple) else (r,r);m=np.maximum(m,np.exp(-(((x-px)/rx)**2+((y-py)/ry)**2)**1.5))
    return m
def run(strength=1.0,seed=3,out='tx/',grayhair=True):
    a=load('rbx/f002_head_color.tga');b=load('rbx/m018_head_color.tga');na=load('rbx/f002_head_normal.tga');nb=load('rbx/m018_head_normal.tga')
    corners=np.array([(0,0),(2047,0),(0,2047),(2047,2047),(1024,0),(0,1024),(2047,1024),(1024,2047)],float);w=RBFInterpolator(np.r_[DST,corners],np.r_[SRC,corners],kernel='thin_plate_spline',smoothing=5)
    g=np.stack(np.meshgrid(np.arange(0,2048,32),np.arange(0,2048,32)),-1).reshape(-1,2).astype(float);q=w(g).reshape(64,64,2);y,x=np.mgrid[0:2048,0:2048]/32.;mx,my=[map_coordinates(q[...,k],[y,x],order=1,mode='nearest') for k in(0,1)]
    W=lambda im:np.stack([map_coordinates(im[...,k],[my,mx],order=1,mode='nearest') for k in range(3)],-1);b=W(b);nb=W(nb)
    face=soft([C((398,200))],(520,520));face=np.clip(face*1.5,0,1)
    eyes=soft([C((287,178)),C((510,178))],(70,34));brows=soft([C((300,118)),C((492,118))],(105,24));lips=soft([C((398,366))],(110,36));nost=soft([C((398,285))],(70,26));stub=np.clip(soft([C((398,330))],(170,40))+soft([C((398,470))],(560,150)),0,1)
    lum=b@[.3,.6,.1];lb=np.log(lum+.02);fine=lb-G(lb,16);band=G(lb,3.2)-G(lb,20);d=fine*(1-stub)+band*stub;hard=np.clip(1-eyes*1.4,0,1)*np.clip(1-brows*1.6,0,1)*np.clip(1-lips*1.5,0,1)*np.clip(1-nost*1.5,0,1)*face
    la=a@[.3,.6,.1];hair=np.clip((.30-G(la,5))/.12,0,1)*np.clip(1-soft([C((398,250))],(330,330))*2.2,0,1);hair[1010:]=0;hard*=1-hair
    mean=a.copy() # paint out the necklace that came with the texture
    Y_=np.arange(2048)[:,None];ne=((G(la,9)-la)>.018)&(Y_>1080)&(Y_<1500);ne=G(ne.astype(float),3)>.12;ne=G(ne.astype(float),3)[...,None].clip(0,1);w_=1-ne;fl=np.stack([G(a[...,k]*w_[...,0],22) for k in range(3)],-1)/(G(w_[...,0],22)[...,None]+1e-4);a=a*(1-ne)+fl*ne
    # calmer color: less makeup, paler lips
    lp=lips[...,None]*.6;grey=(a@[.3,.6,.1])[...,None];a=a*(1-lp)+lp*(grey*np.array([1.22,.92,.80]))
    lid=np.clip(eyes*1.1,0,1)*(la<.42);skin=np.array([.70,.50,.38]);a=a*(1-.38*lid[...,None])+.38*lid[...,None]*skin*np.clip(la[...,None]*1.7,.3,1)
    a=a*np.exp(np.clip(d*hard*1.35*strength,-.9,.5))[...,None]**np.array([.85,1.05,1.15])
    rng=np.random.default_rng(seed);sp=np.zeros((2048,2048)) # age spots
    for _ in range(46):
        px,py=C((rng.uniform(60,740),rng.uniform(20,470)));r=rng.uniform(4,13);yy,xx=np.ogrid[-40:40,-40:40];e=np.exp(-((xx/r)**2+(yy/(r*rng.uniform(.7,1.3)))**2)**1.6)*rng.uniform(.25,.8);X,Y=int(px),int(py);sp[Y-40:Y+40,X-40:X+40]=np.maximum(sp[Y-40:Y+40,X-40:X+40],e)
    sp*=(1-hair)*np.clip(1-lips*2,0,1)*np.clip(1-eyes*2,0,1);a*=1-sp[...,None]*np.array([.16,.27,.34])
    mott=G(rng.normal(size=(2048,2048)),22);mott/=mott.std();a*=1+mott[...,None]*np.array([.010,.022,.026])*(1-hair)[...,None]
    h=hair[...,None]*grayhair;l=(a@[.3,.6,.1])[...,None];a=a*(1-h)+h*np.clip((.30+2.1*l),0,.78)*np.array([1.0,.975,.93]);bh=(brows*(la<.42))[...,None]*.6;a=a*(1-bh)+bh*(l*1.25+.10)*np.array([1.02,.96,.9])
    n=na*2-1;m=nb*2-1;dn=np.stack([m[...,k]-G(m[...,k],26) for k in(0,1)],-1);dl=np.stack([m[...,k]-G(m[...,k],26) for k in(0,1)],-1);dn=np.stack([dn[...,k]*(1-stub)+(G(m[...,k],2.5)-G(m[...,k],26))*stub for k in(0,1)],-1)
    gx=G(band*hard,1.5,order=(0,1));gy=G(band*hard,1.5,order=(1,0));n[...,:2]+=dn*hard[...,None]*1.5*strength+np.stack([-gx,gy],-1)*2.2*strength;n[...,2]=np.sqrt(np.clip(1-(n[...,:2]**2).sum(-1),.12,1));n/=np.linalg.norm(n,axis=-1,keepdims=True)
    tan=np.array([1.0,.95,.92]);S=lambda z,f,s:Image.fromarray((np.clip(z,0,1)*255).astype('uint8')).resize((s,s),3).save(f,quality=92)
    S(a*tan,out+'head.jpg',2048);S(n/2+.5,out+'head_n.jpg',2048);return a
if __name__=='__main__':run()
