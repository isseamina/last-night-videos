# Varro: bald on top, short graying hair around the sides and back, in his natural pattern
import bpy,numpy as np,os,shutil,sys
sys.path.insert(0,'.');import smooth;from smooth import *
bald()
if not os.path.exists('tx/head_painted.jpg'):shutil.copy('tx/head.jpg','tx/head_painted.jpg')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2_nohair.blend'));man=bpy.data.objects['Cassius'];arm=bpy.data.objects['Rig']
PM=posmap(man,'m009_head',1.50);x_,y_,z_=PM[...,0],PM[...,1],PM[...,2]
bk=G(st(.045,.075,y_)*st(1.560,1.596,z_)*(1-st(1.69,1.73,z_)),7);nape=G(1-st(0,.02,y_)*(1-st(1.552,1.576,z_)),5)
def color(x,y):
    s=st(300,620,np.abs(x-1024.))*st(150,560,y);return np.array([.235,.185,.15])*(1-s[...,None])+np.array([.36,.325,.295])*s[...,None]
d=paint('rbx/m010_head_color.tga','tx/head_painted.jpg','rbx/m010_head_normal.tga','tx/head.jpg','tx/head_n.jpg',color,thr=.30,ymax=700,side=430,detail=.8,bump=.4,gain=.5,soft=19,fade=nape,back=bk)
skull(man)
shell(man,arm,d,lambda P:.0008+.0045*st(1.60,1.66,P[:,2]),1.58,ramp=110,relax=6)
softneck();bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('s2.blend'))
