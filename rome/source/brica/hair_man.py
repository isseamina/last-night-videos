# Brica: red hair drawn back into two plaits, freckles
import bpy,numpy as np,os,shutil,sys
sys.path.insert(0,'.');import smooth;from smooth import *
if not os.path.exists('tx/head_painted.jpg'):
    a=rd('tx/head.jpg');y,x=np.mgrid[0:2048,0:2048].astype(float);r=np.random.default_rng(8);m=np.zeros((2048,2048))
    for _ in range(520): # freckles over the nose and cheeks
        fx,fy=1024+r.normal()*190,690+r.normal()*62;s=r.uniform(1.6,3.6);i,j=int(fy),int(fx);w=12
        if not(560<fy<840 and 700<fx<1350):continue
        m[i-w:i+w,j-w:j+w]=np.maximum(m[i-w:i+w,j-w:j+w],r.uniform(.2,.55)*np.exp(-((x[i-w:i+w,j-w:j+w]-fx)**2+(y[i-w:i+w,j-w:j+w]-fy)**2)/s**2))
    a=a*(1-m[...,None]*np.array([.25,.42,.5]));Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save('tx/head_painted.jpg',quality=95)
RED=np.array([.40,.145,.05])
for f in('color','normal'): # the photo has a modern hair clip; cover it with the hair from the other side
    a=rd(f'rbx/f009_head_{f}.tga');b=a[:,::-1].copy();y,x=np.mgrid[0:2048,0:2048]
    if f=='normal':b[...,0]=1-b[...,0]
    w=(st(1160,1290,x)*(1-st(1560,1700,x))*(1-st(300,400,y)))[...,None];Image.fromarray(((a*(1-w)+b*w)*255).astype('uint8')).save(f'tx/hair_{f}.png')
streaks('tx/hairs.png',RED*.95,con=.13)
bald();d=paint('tx/hair_color.png','tx/head_painted.jpg','tx/hair_normal.png','tx/head.jpg','tx/head_n.jpg',lambda x,y:np.ones(x.shape+(3,))*RED,thr=.33,detail=.9,bump=.4,gain=.42,soft=8)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2_nohair.blend'));man=bpy.data.objects['Cassius'];arm=bpy.data.objects['Rig'];mw=np.array(man.matrix_world);V=np.array([v.co for v in man.data.vertices])@mw[:3,:3].T+mw[:3,3];b=V[(V[:,2]>1.545)&(V[:,2]<1.60)];yb=b[:,1].max();print('## back of head',yb)
shell(man,arm,d,lambda P:.0035+.0085*st(1.60,1.72,P[:,2]),1.50,ramp=120)
bun(arm,np.array([0,yb+.004,1.570]),(.043,.029),ax=(0,.995,-.10),groove=.13)
softneck();bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('s2.blend'))
