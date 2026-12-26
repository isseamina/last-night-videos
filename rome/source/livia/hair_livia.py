import bpy,numpy as np,os,sys
sys.path.insert(0,'.');import hair
from who import W as WHO
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2.blend'));man=bpy.data.objects['Cassius'];arm=bpy.data.objects['Rig'];mw=np.array(man.matrix_world);V=np.array([v.co for v in man.data.vertices])@mw[:3,:3].T+mw[:3,3];b=V[(V[:,2]>1.62)&(V[:,2]<1.68)];yb=b[:,1].max();BC=np.array([0,yb+.012,1.655]);print('## back of head',yb)
def comb(x,c):
    d=BC-x;d/=np.linalg.norm(d,axis=1,keepdims=True);return d+np.stack([0*x[:,0],0*x[:,0],.25*np.clip((-x[:,1])/.08,0,1)],1)
keep=lambda P:~((P[:,1]<-.02)&(P[:,2]<1.640)&(np.abs(P[:,0])<.056))&~((np.abs(P[:,0])>.066)&(P[:,2]<1.578)&(P[:,1]<.062))
import shutil
if not os.path.exists('tx/head_painted.jpg'):shutil.copy('tx/head.jpg','tx/head_painted.jpg')
dm=hair.scalp('rbx/f002_head_color.tga','tx/head_painted.jpg','tx/head.jpg',thr=.33,ramp=95,bare=75,deep=.8,baby=.12,reach=(-85,-45))
hair.grow(man,arm,WHO['hairbase'],n=26000,length=lambda p,c:.052,comb=comb,width=.0006,seg=3,wild=.07,lift=.05,dark=(.27,.50),root=.8,rough=.12,keep=keep,zmin=1.54,dmap=dm)
hair.bun(arm,BC,(.043,.034))
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('s2.blend'))
