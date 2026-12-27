# Soft hair for a man from settings in person.json ("hair"). Used for the prefect, Rufus and the trainer.
import bpy,numpy as np,os,shutil,sys,json
sys.path.insert(0,'.');import smooth;from smooth import *
W=json.load(open('person.json'));H=W['hair'];hc=W['headcode']
def beard(col,top=640,bot=1300,k=1.0):
    """tint his painted beard, moustache and eyebrows"""
    a=rd('tx/head.jpg');l=a@[.3,.6,.1];sk=np.median(l[700:760,700:800]);al=np.clip((sk*.80-l)/(sk*.45),0,1);y,x=np.mgrid[0:2048,0:2048];lips=np.exp(-((x-1024)/95.)**2-((y-822)/24.)**2);eye=np.exp(-((np.abs(x-1024)-148)/75.)**4-((y-562)/36.)**4);nost=np.exp(-((x-1024)/60.)**4-((y-725)/28.)**4)
    m=al*st(470,500,y)*(1-st(bot-90,bot,y))*(1-lips)*(1-eye)*(1-nost)*(1-st(330,420,np.abs(x-1024.)))*k;m=G(m,1.2)[...,None];g=np.exp(.75*np.clip(np.log(l+.03)-G(np.log(l+.03),25),-.8,.8))[...,None];a=a*(1-m)+np.array(col)*g*m;Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save('tx/head.jpg',quality=94)
def stubble(col,k,base=.30):
    a=rd('tx/head.jpg');y,x=np.mgrid[0:2048,0:2048];m=st(700,790,y+.35*np.abs(x-1024)*.6)*(1-st(1010,1130,y))*(1-st(400,560,np.abs(x-1024.)))*(1-np.exp(-((x-1024)/105.)**2-((y-822)/26.)**2))*(1-np.exp(-((x-1024)/75.)**4-((y-715)/40.)**4));r=np.random.default_rng(7);n=G(r.normal(size=(2048,2048)),(1.5,.65) if base>.3 else (2.2,.9));n/=n.std();m=(m*np.clip(base+(.55*np.clip(n,-.3,2) if base<=.3 else .22*n),0,1)*k)[...,None];a=a*(1-m)+np.array(col)*m;Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save('tx/head.jpg',quality=94)
def scars(L):
    """healed scars: a pale raised line, pinker at the edges"""
    a=rd('tx/head.jpg');n=rd('tx/head_n.jpg');y,x=np.mgrid[0:2048,0:2048].astype(float);r=np.random.default_rng(2)
    for pts,w in L:
        p=np.array(pts,float);s=np.linspace(0,len(p)-1,240);px=np.interp(s,range(len(p)),p[:,0])+G(r.normal(size=240),14)*5;py=np.interp(s,range(len(p)),p[:,1])+G(r.normal(size=240),14)*4;x0,x1,y0,y1=int(px.min()-50),int(px.max()+50),int(py.min()-50),int(py.max()+50);X,Y=x[y0:y1,x0:x1],y[y0:y1,x0:x1]
        from scipy.spatial import cKDTree as K;D,I=K(np.stack([px,py],1)).query(np.stack([X.ravel(),Y.ravel()],1));D=D.reshape(X.shape);t=(I/239.).reshape(X.shape);ww=w*(.35+.65*np.sin(np.pi*np.clip(t,.03,.97)))
        c=np.exp(-(D/ww)**2)[...,None];e=np.exp(-((D-1.5*ww)/(.8*ww))**2)[...,None];q=a[y0:y1,x0:x1];lum=q.mean(-1,keepdims=True);q=q*(1-e*np.array([.05,.16,.18]));q=q*(1-.62*c)+np.clip(np.median(q.reshape(-1,3),0)*np.array([1.16,1.16,1.18]),0,1)*.62*c;a[y0:y1,x0:x1]=q
        h=-np.exp(-(D/(ww*1.1))**2)+.5*np.exp(-((D-1.9*ww)/ww)**2);nn=n[y0:y1,x0:x1];nn[...,0]=np.clip(nn[...,0]-np.gradient(h,axis=1)*.7,0,1);nn[...,1]=np.clip(nn[...,1]+np.gradient(h,axis=0)*.7,0,1)
    for z,f in((a,'tx/head.jpg'),(n,'tx/head_n.jpg')):Image.fromarray((np.clip(z,0,1)*255).astype('uint8')).save(f,quality=94)
bald()
if not os.path.exists('tx/head_painted.jpg'):shutil.copy('tx/head.jpg','tx/head_painted.jpg')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2_nohair.blend'));man=bpy.data.objects['Cassius'];arm=bpy.data.objects['Rig']
from hair import drop
for k_ in('opacity','stetoskop'):
    if any(k_ in m.name for m in man.data.materials):drop(man,k_) # loose hair cards and modern things
if 'crop' in H:crop(man,paint(f"rbx/{H['photo']}_head_color.tga",'tx/head_painted.jpg',f'rbx/{hc}_head_normal.tga','tx/head.jpg','tx/head_n.jpg',lambda x,y:np.ones(x.shape+(3,))*.1,thr=H.get('thr',.33),ymax=H.get('ymax',660),side=H.get('sidepx',420)))
PM=posmap(man,'m009_head',1.50) ;x_,y_,z_=PM[...,0],PM[...,1],PM[...,2];bk=G(st(.045,.075,y_)*st(1.564,1.600,z_),6);q=st(.004,.058,y_);e0,e1=H.get('fade',[1.640,1.715]);f=G(st(e0-.072*q,e1-.111*q,z_),8);nape=G(1-st(0,.02,y_)*(1-st(1.556,1.580,z_)),5)
fr=1.
if 'hairline' in H: # an even front hairline at this height
    fr=G(1-(1-st(.040,.062,np.abs(x_)))*(1-st(-.085,-.060,y_))*(1-st(H['hairline']-.003,H['hairline']+.005,z_)),5)
top,side=np.array(H['top']),np.array(H['side'])
def color(x,y):
    s=st(300,620,np.abs(x-1024.))*st(120,620,y);return top*(1-s[...,None])+side*s[...,None]
d=paint(f"rbx/{H['photo']}_head_color.tga",'tx/head_painted.jpg',f'rbx/{hc}_head_normal.tga','tx/head.jpg','tx/head_n.jpg',color,thr=H.get('thr',.33),ymax=H.get('ymax',660),side=H.get('sidepx',420),detail=H.get('detail',.85),bump=H.get('bump',.4),gain=H.get('gain',.45),soft=H.get('soft',11),fade=(H.get('floor',.3)+(1-H.get('floor',.3))*f)*nape*fr*H.get('amount',1),back=bk*H.get('amount',1),plain='amount' in H)
if 'coils' in H: # very short, tight curls: a fine even grain in the color and the light
    a=rd('tx/head.jpg');n=rd('tx/head_n.jpg')*2-1;r=np.random.default_rng(5);q_=r.normal(size=(2048,2048));c_=G(q_,2.3);c_/=c_.std();c_=np.abs(c_)*1.3-1+.35*(lambda v:v/v.std())(G(q_,6));w=(st(0,45,d)*np.clip((.3+.7*f)*nape*fr,0,1));a=a*np.exp(-H['coils']*c_*w)[...,None]
    n[...,0]+=np.gradient(c_,axis=1)*w*.9;n[...,1]-=np.gradient(c_,axis=0)*w*.9;n/=np.linalg.norm(n,axis=-1,keepdims=True)
    for z,o_ in((a,'tx/head.jpg'),(n/2+.5,'tx/head_n.jpg')):Image.fromarray((np.clip(z,0,1)*255).astype('uint8')).save(o_,quality=94)
if 'beard' in H:beard(H['beard'])
if 'stubble' in H:stubble(H['stubble'],H.get('stubblek',.6),H.get('stubblebase',.3))
if 'scars' in H:scars(H['scars'])
if H.get('slim'):slim(man,H['slim'])
skull(man)
if H.get('dome'):dome(man)
tk=H['thick'];up=lambda P:st(1.69,1.765,P[:,2])
shell(man,arm,d,lambda P:.0008+tk*up(P)*(1-.7*st(.040,.075,np.abs(P[:,0])))+min(tk,.0065)*st(.03,.07,P[:,1])*st(1.585,1.66,P[:,2])*(1-up(P)),1.58,ramp=H.get('ramp',130),relax=8)
if os.environ.get('BARE'):bpy.data.objects.remove(bpy.data.objects['Hair'],do_unlink=True)
softneck();bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('s2.blend'))
