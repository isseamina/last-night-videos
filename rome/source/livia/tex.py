# Livia's colors: aged skin on arms and feet to match her face, dyed cloth, woven border
import numpy as np
from PIL import Image
import age,hair
from scipy.ndimage import gaussian_filter as G
age.run()
h=np.asarray(Image.open('tx/head.jpg')).astype(float)/255;b=np.asarray(Image.open('rbx/f021_body_color.tga').convert('RGB')).astype(float)/255;H=np.median(h[680:760,640:760].reshape(-1,3),0);sk=b[(b[...,0]>.45)&(b[...,0]>b[...,2]*1.15)&(b[...,1]>b[...,2])];B=np.median(sk,0);print('tones',H,B)
rng=np.random.default_rng(1);m=G(rng.normal(size=b.shape[:2]),12);m/=m.std();sp=np.clip(G(rng.normal(size=b.shape[:2]),7)/.040-2.3,0,1)[...,None];b=b*(H/B)*(1+m[...,None]*np.array([.015,.03,.035]))*(1-sp*np.array([.10,.18,.22]))
S=lambda z,f,s=1024:Image.fromarray((np.clip(z,0,1)*255).astype('uint8')).resize((s,s),3).save(f,quality=90)
S(b,'tx/body.jpg',2048);S(b,'tx/neck.jpg')
for n,o in(('f021_body','body_n'),('f021_head','neck_n')):Image.open(f'rbx/{n}_normal.tga').convert('RGB').resize((1024,1024),3).save(f'tx/{o}.jpg',quality=90)
def tint(src,out,col,con=1.1):
    a=np.asarray(Image.open(src).convert('L').resize((1024,1024))).astype(float)/255;a=1+(a/a.mean()-1)*con;S(a[...,None]*np.array(col),out)
L='tx/rough_linen_diff.jpg';tint(L,'tx/c_linen.jpg',(.50,.36,.255));tint(L,'tx/c_clavi.jpg',(.62,.45,.17));tint(L,'tx/c_scarf.jpg',(.5,.42,.29));tint(L,'tx/c_border.jpg',(.66,.47,.17));tint('tx/poly_wool_herringbone_diff.jpg','tx/c_wool.jpg',(.075,.13,.23),.9);tint('tx/brown_leather_albedo.jpg','tx/c_leather.jpg',(.30,.17,.095),1)
for n in('rough_linen','poly_wool_herringbone','brown_leather'):Image.open(f'tx/{n}_nor_gl.jpg').resize((1024,1024)).save(f'tx/n_{n}.jpg',quality=85)
hair.palette('tx/hairs.png',[((.74,.72,.68),6),((.60,.58,.55),3),((.48,.46,.44),1)]);Image.new('RGBA',(8,8)).save('tx/hair.png')
