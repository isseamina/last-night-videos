import bpy,numpy as np,os,sys
sys.path.insert(0,'.');import smooth,age
if not os.path.exists('tx/head_dark.jpg'):
    os.makedirs('tmp_',exist_ok=True);age.run(out='tmp_/',grayhair=False);os.replace('tmp_/head.jpg','tx/head_dark.jpg');os.replace('tmp_/head_n.jpg','tx/head_dark_n.jpg')
d=smooth.paint('rbx/f002_head_color.tga','tx/head_dark.jpg','tx/head_dark_n.jpg','tx/head.jpg','tx/head_n.jpg',lambda x,y:np.ones(x.shape+(3,))*np.array([.50,.485,.465]),thr=.36,detail=.85,bump=.4,gain=.36)
smooth.streaks('tx/hairs.png',(.50,.485,.465),con=.09)
smooth.bald();bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2_nohair.blend'));man=bpy.data.objects['Cassius'];arm=bpy.data.objects['Rig'];mw=np.array(man.matrix_world);V=np.array([v.co for v in man.data.vertices])@mw[:3,:3].T+mw[:3,3];b=V[(V[:,2]>1.62)&(V[:,2]<1.68)];yb=b[:,1].max();st=smooth.st
smooth.shell(man,arm,d,lambda P:.0035+.0075*st(1.60,1.72,P[:,2]),1.50,ramp=120)
smooth.bun(arm,np.array([0,yb+.008,1.637]),(.046,.031),ax=(0,.95,.31),groove=.12)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('s2.blend'))
