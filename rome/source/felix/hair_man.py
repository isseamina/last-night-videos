# Felix: a boy's soft, tousled light-brown hair
import bpy,numpy as np,os,shutil,sys
sys.path.insert(0,'.');import smooth;from smooth import *;from hair import drop
bald()
if not os.path.exists('tx/head_painted.jpg'):shutil.copy('tx/head.jpg','tx/head_painted.jpg')
if not os.path.exists('tx/head_n0.jpg'):shutil.copy('tx/head_n.jpg','tx/head_n0.jpg')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2_nohair.blend'));man=bpy.data.objects['Cassius'];arm=bpy.data.objects['Rig']
PM=posmap(man,'m009_head',1.50);x_,y_,z_=PM[...,0],PM[...,1],PM[...,2];ok=z_>0
bk=G(st(.045,.075,y_)*st(1.560,1.596,z_),6);q=st(.004,.058,y_);f=G(st(1.632-.066*q,1.690-.090*q,z_),8);nape=G(1-st(0,.02,y_)*(1-st(1.552,1.576,z_)),5)
color=lambda x,y:np.ones(x.shape+(3,))*np.array([.33,.205,.115])
d=paint('rbx/m011_head_color.tga','tx/head_painted.jpg','rbx/m001_head_normal.tga','tx/head.jpg','tx/head_n.jpg',color,thr=.36,ymax=700,side=430,detail=.9,bump=.5,gain=.45,soft=9,fade=(.25+.75*f)*nape,back=bk)
skull(man)
def tousle(P):
    from scipy.ndimage import map_coordinates as mc
    r=np.random.default_rng(5);o=0
    for w,a in((.030,.55),(.015,.4)):
        n=G(r.normal(size=(64,64,64)),1.0,mode='wrap');n/=n.std();o=o+a*mc(n,[(P[:,k]/w*1.6*(1 if k!=1 else .55))%64 for k in range(3)],order=1,mode='wrap')
    return o
up=lambda P:st(1.67,1.76,P[:,2])
shell(man,arm,d,lambda P:.003+.013*up(P)*(1-.45*st(.045,.08,np.abs(P[:,0])))+.008*st(.03,.07,P[:,1])*st(1.58,1.66,P[:,2])*(1-up(P)),1.58,ramp=105,relax=5,wave=lambda P:.0026*tousle(P)*(.35+.65*up(P)))
softneck();bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('s2.blend'))
