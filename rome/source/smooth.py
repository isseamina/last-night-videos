# Soft, smooth hair, made the same way as the beard: hair painted on a smooth full shape that melts into the skin. No loose strands.
import bpy,bmesh,numpy as np,os,shutil
from PIL import Image
from scipy.ndimage import gaussian_filter as G,distance_transform_edt as DT,label
st=lambda a,b,t:(lambda q:q*q*(3-2*q))(np.clip((t-a)/(b-a),0,1))
rd=lambda f:np.asarray(Image.open(f).convert('RGB').resize((2048,2048))).astype(float)/255
def paint(orig,src,nrm,out,outn,color,thr=.30,ymax=1010,side=0,detail=.6,bump=.5,gain=.62,comb=None,soft=0,fade=None,back=None,plain=False):
    """color(x,y)->rgb. Every dark hair in the photo becomes a hair of the new color over clean skin, so the edge stays as soft as in the photo."""
    o=rd(orig);a=rd(src);h=w=2048;y,x=np.mgrid[0:h,0:w];lo=o@[.3,.6,.1];l=G(lo,5);m=(l<thr)&((y<ymax)|(((x<side)|(x>w-side))&(y<ymax*1.28)));lb,_=label(m);big=np.unique(lb[:40]);m=np.isin(lb,big[big>0]);m=G(m.astype(float),10)>.5;d=G(DT(m)-DT(~m),6)
    near=st(-150,-70,d);sk=(~G((d>-20).astype(float),8).astype(bool))&(lo>.33)&(d>-300);f=0;t=1e-9
    for q,k in((25,1.),(80,.02),(200,.0004)):f=f+k*np.stack([G(a[...,c]*sk,q) for c in range(3)],-1);t=t+k*G(sk.astype(float),q)
    skin=f/t[...,None];ref=np.median(a[int(h*.17):int(h*.21),int(w*.44):int(w*.56)].reshape(-1,3),0);skin=.6*skin+.4*ref;sl=skin@[.3,.6,.1]
    if plain: # shaved head: even skin under the shadow of hair
        skin=.1*skin+.9*ref;sl=skin@[.3,.6,.1];pw=st(-70,0,d)[...,None];a=a*(1-pw)+skin*pw
    al=a@[.3,.6,.1]
    alpha=np.clip((sl-al)/(sl*gain),0,1)**1.15*near;alpha=np.maximum(alpha*st(-120,-10,d),st(5,70,d));ld=np.log(lo+.03);dt=np.clip(ld-G(ld,45),-.9,.9);dt=G(dt,1.0);
    if comb is not None: # brushed-back hair on top: long soft streaks, and a hairline made of soft little tufts
        t_,s_=comb;dt=dt*(1-t_)+t_*s_*.42;af=st(-22,78,d+26*np.clip(s_,-1.6,1.6));alpha=alpha*(1-t_)+t_*af;bgm=t_*st(-140,-60,d);a=a*(1-bgm[...,None])+skin*bgm[...,None];al=a@[.3,.6,.1];ld=ld*(1-t_)+t_*s_*.30
    c=color(x,y)*np.exp(detail*dt)[...,None]
    if soft:alpha=.35*alpha+.65*G(alpha,soft)
    if back is not None:alpha=np.maximum(alpha,.94*back) # no bare line where the picture is joined behind the head
    if fade is not None:alpha=alpha*fade # shorter hair lets more skin through
    bg=a*(1-near[...,None])+near[...,None]*np.where((al<sl*.93)[...,None],skin,a);new=bg*(1-alpha[...,None])+np.clip(c,0,1)*alpha[...,None];Image.fromarray((np.clip(new,0,1)*255).astype('uint8')).save(out,quality=93)
    n=rd(nrm)*2-1;g=G(ld,1.6);hw=st(0,60,d);n[...,0]=n[...,0]*(1-hw)-hw*np.gradient(g,axis=1)*bump*3;n[...,1]=n[...,1]*(1-hw)+hw*np.gradient(g,axis=0)*bump*3;n[...,2]=np.sqrt(np.clip(1-(n[...,:2]**2).sum(-1),.1,1));Image.fromarray(((n/2+.5)*255).astype('uint8')).save(outn,quality=93);R=(.6+.38*st(-20,50,d))*255;Image.fromarray(np.dstack([R*0,R,R*0]).astype('uint8')).resize((1024,1024)).save('tx/head_r.png');return d
def posmap(man,mat,zmin,N=1024):
    from scipy.interpolate import LinearNDInterpolator,NearestNDInterpolator
    me=man.data;ul=me.uv_layers.active.data;mw=np.array(man.matrix_world);P=[];U=[]
    for p in me.polygons:
        if me.materials[p.material_index].name.startswith(mat):
            for q in p.loop_indices:
                c=mw@np.r_[np.array(me.vertices[me.loops[q].vertex_index].co),1];u=ul[q].uv
                if c[2]>zmin and 1-u.y<.5:P.append(c[:3]);U.append((u.x*N,(1-u.y)*N))
    U,i=np.unique(np.round(np.array(U),2),axis=0,return_index=True);P=np.array(P)[i];y,x=np.mgrid[0:N,0:N];m=LinearNDInterpolator(U,P)(x,y);bad=np.isnan(m[...,0]);m[bad]=NearestNDInterpolator(U,P)(x[bad],y[bad]);return np.stack([np.asarray(Image.fromarray(m[...,k].astype('float32')).resize((2048,2048),1)) for k in range(3)],-1)
def brushed(P,seed=3):
    """soft streaks that run from the forehead to the back of the head"""
    from scipy.ndimage import map_coordinates as mc
    r=np.random.default_rng(seed);f=0;ang=P[...,0]*(1+.9*np.clip(P[...,1]+.09,0,.2)/.2)
    for w,ly,am in((.0075,.09,.75),(.0028,.06,.55),(.0011,.04,.5)):
        n=G(r.normal(size=(400,400)),1.0,mode='wrap');n/=n.std();f=f+am*mc(n,[(ang/w*1.6)%400,(P[...,1]/ly*4+ang*30)%400],order=1,mode='wrap')
    return f/1.05
def shell(man,arm,d,thick,zmin,name='Hair',mat='m009_head',ramp=85,relax=6,wave=None):
    o=man.copy();o.data=man.data.copy();o.name=name;
    bpy.context.scene.collection.objects.link(o)
    if o.data.shape_keys:o.shape_key_clear()
    mw=np.array(man.matrix_world);b=bmesh.new();b.from_mesh(o.data);ul=b.loops.layers.uv.active
    samp=lambda u,v:d[int(np.clip((1-v)*2048,0,2047)),int(np.clip(u*2048,0,2047))]
    def keep(f):
        if not o.data.materials[f.material_index].name.startswith(mat):return False
        c=man.matrix_world@f.calc_center_median();vv=1-sum(l[ul].uv.y for l in f.loops)/len(f.loops);return c.z>zmin and vv<.62 and max(samp(*l[ul].uv) for l in f.loops)>-60
    bmesh.ops.delete(b,geom=[f for f in b.faces if not keep(f)],context='FACES');bmesh.ops.remove_doubles(b,verts=b.verts,dist=.0004*1/abs(mw[0,0]) if abs(mw[0,0])>1e-6 else .0004);b.to_mesh(o.data);b.free()
    o.modifiers.clear();s=o.modifiers.new('s','SUBSURF');s.levels=2;s.boundary_smooth='PRESERVE_CORNERS';dg=bpy.context.evaluated_depsgraph_get();m=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);o.modifiers.clear();o.data=m
    V=np.array([v.co for v in m.vertices])@mw[:3,:3].T+mw[:3,3];n=len(V);uv=m.uv_layers.active.data;dv=np.full(n,0.);cn=np.zeros(n)
    for l in m.loops:dv[l.vertex_index]+=samp(*uv[l.index].uv);cn[l.vertex_index]+=1
    dv/=np.maximum(cn,1);E=np.array([e.vertices[:] for e in m.edges]);dg_=np.bincount(E.ravel(),minlength=n)[:,None]
    def lap(a,k):
        for _ in range(k):
            q=np.zeros_like(a);np.add.at(q,E[:,0],a[E[:,1]]);np.add.at(q,E[:,1],a[E[:,0]]);a=.4*a+.6*q/np.maximum(dg_,1)
        return a
    N=np.array([v.normal for v in m.vertices])@np.linalg.inv(mw[:3,:3]);N/=np.linalg.norm(N,axis=1,keepdims=True);N=lap(N,8);N/=np.linalg.norm(N,axis=1,keepdims=True)
    T=np.where(dv<0,np.clip(dv/60,-1,0)*.0022,st(0,ramp,dv)*thick(V)+.0022*st(-5,40,dv))-.0004;T=lap(T[:,None],10)[:,0];T=T+(wave(V)*st(30,120,dv) if wave else 0);X=V+N*T[:,None];w=st(25,90,dv)[:,None];X=X*(1-w)+lap(X,relax)*w
    iv=np.linalg.inv(mw);m.vertices.foreach_set('co',(X@iv[:3,:3].T+iv[:3,3]).ravel());m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    if hasattr(m,'normals_split_custom_set') and m.has_custom_normals:
        bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.mesh.customdata_custom_splitnormals_clear()
    o.parent=arm;o.matrix_world=man.matrix_world;o.modifiers.new('arm','ARMATURE').object=arm;print('## smooth hair faces',len(m.polygons));return o
def streaks(out,col,seed=2,con=.16):
    r=np.random.default_rng(seed);a=G(r.normal(size=(512,1024)),(1.3,60),mode='wrap');b=G(r.normal(size=(512,1024)),(5,120),mode='wrap');a=a/a.std()*.6+b/b.std()*.6;Image.fromarray((np.clip(np.exp(con*a)[...,None]*np.array(col),0,1)*255).astype('uint8')).save(out,quality=92)
def bun(arm,c,R,name='Bun',mat='hairs',nu=128,nv=72,ax=(0,.86,.51),groove=.075):
    ax=np.array(ax);e1=np.array([1.,0,0]);e2=np.cross(ax,e1);X=[];U=[]
    for i in range(nu+1):
        for j in range(nv+1):
            t=2*np.pi*i/nu;ph=np.pi*j/nv;sp=1-groove*np.exp(-((np.sin((ph*2.2-t*.5)))/.30)**2)*np.sin(ph)**.7;X.append(c+((np.cos(t)*e1+np.sin(t)*e2)*np.sin(ph)*R[0]-ax*np.cos(ph)*R[1])*sp);U.append((i/nu*1.0+j/nv*.35,j/nv*1.0))
    I=np.arange(len(X)).reshape(nu+1,nv+1);F=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4);iv=np.linalg.inv(np.array(arm.matrix_world));X=np.array(X);m=bpy.data.meshes.new(name);m.from_pydata((X@iv[:3,:3].T+iv[:3,3]).tolist(),[],F.tolist());ul=m.uv_layers.new(name='UVMap')
    for l in m.loops:ul.data[l.index].uv=U[l.vertex_index]
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(m);bm.free();m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);o.parent=arm;o.modifiers.new('arm','ARMATURE').object=arm;o.vertex_groups.new(name='Bip01 Head').add(list(range(len(m.vertices))),1,'REPLACE');m.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat));c_=m.color_attributes.new('AO','FLOAT_COLOR','POINT');c_.data.foreach_set('color',[1.]*4*len(m.vertices));return o
def softneck():
    """the strip of the picture that the grown neck uses: plain soft skin, blended in, so nothing stretches into streaks"""
    if not os.path.exists('ring.npy') or not os.path.exists('tx/head_n.jpg'):return
    u=np.load('ring.npy');u=u[np.argsort(u[:,0])];q=np.interp(np.linspace(0,1,400),np.linspace(0,1,len(u)),u[:,0]);v=np.interp(q,u[:,0],u[:,1]);px,py=q*2048,(1-v)*2048
    a=rd('tx/head.jpg');n=rd('tx/head_n.jpg');bl=np.stack([G(a[...,k],14) for k in range(3)],-1);ix=lambda t:np.clip(t.astype(int),0,2047);c=bl[ix(py-58),ix(np.clip(px,60,1988))];c=np.stack([G(c[:,k],26,mode='nearest') for k in range(3)],1)
    y0=int(max(0,py.min()-140));y1=int(min(2048,py.max()+90));Y,X=np.mgrid[y0:y1,0:2048];from scipy.spatial import cKDTree as K;D,I=K(np.stack([px,py],1)).query(np.stack([X.ravel(),Y.ravel()],1),k=12);wt=1/(D+6.)**2;wt/=wt.sum(1,keepdims=True);col=(c[I]*wt[...,None]).sum(1).reshape(*X.shape,3);w=(1-st(22,95,D[:,0].reshape(X.shape)))[...,None];pore=(a-bl)[y0-0:y1]*.0
    a[y0:y1]=a[y0:y1]*(1-w)+(col+pore)*w;n[y0:y1]=n[y0:y1]*(1-w)+np.array([.5,.5,1.])*w
    for z,f in((a,'tx/head.jpg'),(n,'tx/head_n.jpg')):Image.fromarray((np.clip(z,0,1)*255).astype('uint8')).save(f,quality=94)
def slim(man,amt=.05,z0=1.655,z1=1.73):
    """narrow the head a little above the ears; every face shape gets the same change"""
    mw=np.array(man.matrix_world);iv=np.linalg.inv(mw);me=man.data;n=len(me.vertices);a=np.zeros(n*3);me.vertices.foreach_get('co',a);P=a.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]
    D=np.zeros_like(P);D[:,0]=-P[:,0]*amt*st(z0,z1,P[:,2]);D=(D@iv[:3,:3].T).ravel()
    for blk in ([k.data for k in me.shape_keys.key_blocks] if me.shape_keys else [])+[me.vertices]:
        c=np.zeros(n*3);blk.foreach_get('co',c);blk.foreach_set('co',c+D)
    me.update()
def skull(man,top=None,shape=None):
    """round the back of the head: full curve behind, smooth taper into the neck. Ears and face stay put."""
    zs=[1.555,1.58,1.60,1.62,1.64,1.66,1.68,1.70];yb=[.063,.066,.072,.081,.090,.097,.101,.102];hw=[.063,.062,.066,.070,.074,.078,.081,.083]
    if shape:yb,hw=shape
    mw=np.array(man.matrix_world);iv=np.linalg.inv(mw);me=man.data;n=len(me.vertices);a=np.zeros(n*3);me.vertices.foreach_get('co',a);P=a.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]
    x,y,z=P.T;hd=np.zeros(n,bool)
    for p in me.polygons:
        if me.materials[p.material_index].name.startswith('m009_head'):hd[list(p.vertices)]=True
    top=top or P[hd,2].max();c=np.array([0,0,1.70]);ax=np.array([hw[-1],yb[-1],top-1.70]);q=P-c;e=2.25
    kd=(np.abs(q/ax)**e).sum(1)**(1/e);up=c+q/np.maximum(kd,.2)[:,None]
    h=np.interp(z,zs,hw);b=np.interp(z,zs,yb);k=np.sqrt((x/h)**2+(y/b)**2);dn=np.stack([x/np.maximum(k,.2),y/np.maximum(k,.2),z],1)
    T=np.where((z>1.70)[:,None],up,dn);w=st(.012,.055,y)*st(1.555,1.60,z)*hd;D=(T-P)*w[:,None];print('## back of head moved up to',np.abs(D).max().round(4));D=(D@iv[:3,:3].T).ravel()
    for blk in ([k_.data for k_ in me.shape_keys.key_blocks] if me.shape_keys else [])+[me.vertices]:
        v=np.zeros(n*3);blk.foreach_get('co',v);blk.foreach_set('co',v+D)
    me.update()
def crop(man,d):
    """a head that comes with a big hairdo modeled in gets a real skull instead (skull.npy, from another finished man; all heads share one picture layout, so every point has a match), fitted to his own face"""
    from scipy.interpolate import LinearNDInterpolator as LI,NearestNDInterpolator as NI
    K=np.load('skull.npy').astype(float);me=man.data;mw=np.array(man.matrix_world);iv=np.linalg.inv(mw);n=len(me.vertices);a=np.zeros(n*3);me.vertices.foreach_get('co',a);P=a.reshape(-1,3)@mw[:3,:3].T+mw[:3,3];ul=me.uv_layers.active.data;I=[];U=[]
    for p in me.polygons:
        if me.materials[p.material_index].name.startswith('m009_head'):
            for l in p.loop_indices:
                u=ul[l].uv
                if 1-u.y<.5:I.append(me.loops[l].vertex_index);U.append((u.x,1-u.y))
    I=np.array(I);U=np.array(U);T=LI(K[:,:2],K[:,2:])(U);b=np.isnan(T[:,0]);T[b]=NI(K[:,:2],K[:,2:])(U[b]);dv=d[np.clip(U[:,1]*2048,0,2047).astype(int),np.clip(U[:,0]*2048,0,2047).astype(int)]
    f=(np.abs(U[:,0]-.5)<.13)&(U[:,1]>.17)&(U[:,1]<.24) # line the two foreheads up
    T+=np.median(P[I][f]-T[f],0)*[0,1,1]
    # keep his own face; scalp, temples and ears change together, so nothing tears. The change fades out across the cheeks and the neck.
    side=st(.125,.205,np.abs(U[:,0]-.5));top=1-st(.145,.195,U[:,1]);w=np.maximum(np.maximum(side,top),st(.075,.120,np.abs(U[:,0]-.5))*(1-st(.170,.205,U[:,1])))*(1-st(.395,.47,U[:,1]))
    D=np.zeros((n,3));c=np.zeros(n);np.add.at(D,I,(T-P[I])*w[:,None]);np.add.at(c,I,1);D/=np.maximum(c,1)[:,None];Q=P+D;hd=np.unique(I);print('## new skull: top',P[hd,2].max().round(3),'->',Q[hd,2].max().round(3),'half width',np.abs(P[hd,0]).max().round(3),'->',np.abs(Q[hd,0]).max().round(3));D=(D@iv[:3,:3].T).ravel()
    for blk in ([k_.data for k_ in me.shape_keys.key_blocks] if me.shape_keys else [])+[me.vertices]:
        v=np.zeros(n*3);blk.foreach_get('co',v);blk.foreach_set('co',v+D)
    me.update()
def dome(man,z0=1.700,z1=1.742,deg=2,nape=0):
    """one smooth curve from the hairline over the top to the back: no flat spots, corners or dents"""
    mw=np.array(man.matrix_world);iv=np.linalg.inv(mw);me=man.data;n=len(me.vertices);a=np.zeros(n*3);me.vertices.foreach_get('co',a);P=a.reshape(-1,3)@mw[:3,:3].T+mw[:3,3];hd=np.zeros(n,bool)
    for p in me.polygons:
        if me.materials[p.material_index].name.startswith('m009_head'):hd[list(p.vertices)]=True
    c=np.array([0,-.004,1.690]);q=P-c;r=np.linalg.norm(q,axis=1);u=q/np.maximum(r,1e-6)[:,None];s=hd&(P[:,2]>1.690)&(r>.06)
    B=lambda u:np.stack([np.abs(u[:,0])**i*u[:,1]**j*u[:,2]**k for i in(0,2,4) for j in range(deg+1) for k in range(deg+1) if i+j+k<=deg],1)
    A=B(u[s]);W=np.where(P[s,2]>1.745,.6,1.)[:,None]
    co=np.linalg.solve((A*W).T@A+1e-3*np.eye(A.shape[1]),(A*W).T@r[s]);rn=B(u)@co;w=hd*st(z0,z1,P[:,2]);w=w*np.maximum(st(-.112,-.098,P[:,1]),st(1.748,1.760,P[:,2]));D=u*((rn-r)*w)[:,None]
    if nape: # the back of the head curves in and flows into the neck, no lump over the collar
        rd_=np.stack([P[:,0],P[:,1]+.01],1);rd_/=np.maximum(np.linalg.norm(rd_,axis=1),1e-6)[:,None];am=nape*np.where(P[:,2]>1.598,np.exp(-((P[:,2]-1.598)/.042)**2),np.exp(-((P[:,2]-1.598)/.026)**2))*st(.012,.050,P[:,1])*hd;D[:,:2]-=rd_*am[:,None]
    Q=P+D;_,wl=np.unique(P.round(5),axis=0,return_inverse=True);wl=wl.ravel();m=wl.max()+1;G_=np.zeros((m,3));G_[wl]=Q;Ed=wl[np.array([e.vertices[:] for e in me.edges])];Ed=Ed[Ed[:,0]!=Ed[:,1]];dg=np.maximum(np.bincount(Ed.ravel(),minlength=m),1)[:,None];wn=np.zeros(m);wn[wl]=hd*st(.0,.025,P[:,1])*st(1.525,1.55,P[:,2])*(1-st(1.63,1.66,P[:,2]))
    for _ in range(14): # and a soft line from the back of the head into the neck
        k=np.zeros_like(G_);np.add.at(k,Ed[:,0],G_[Ed[:,1]]);np.add.at(k,Ed[:,1],G_[Ed[:,0]]);G_+=(k/dg-G_)*(.5*wn)[:,None]
    D=G_[wl]-P;print('## smooth dome: moved up to',np.linalg.norm(D,axis=1).max().round(4),'top',P[hd,2].max().round(3),'->',(P+D)[hd,2].max().round(3));D=(D@iv[:3,:3].T).ravel()
    for blk in ([k_.data for k_ in me.shape_keys.key_blocks] if me.shape_keys else [])+[me.vertices]:
        v=np.zeros(n*3);blk.foreach_get('co',v);blk.foreach_set('co',v+D)
    me.update()
def bald():
    """keep a copy of the person before hair, so the hair can be redone any time"""
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2.blend'))
    if 'Hair' not in bpy.data.objects:shutil.copy('s2.blend','s2_nohair.blend')
if __name__=='__main__': # Cassius
    import mats;mats.prep();bald()
    if not os.path.exists('tx/head_painted.jpg'):shutil.copy('tx/head.jpg','tx/head_painted.jpg')
    from hair import drop
    def color(x,y):
        s=st(300,620,np.abs(x-1024.))*st(120,620,y);return np.array([.325,.278,.235])*(1-s[...,None])+np.array([.44,.405,.365])*s[...,None]
    a=rd('rbx/m009_head_color.tga');b=rd('rbx/f002_head_color.tga');y,x=np.mgrid[0:2048,0:2048];w=((1-st(400,560,y+.0*x))*st(130,430,np.minimum(x,2048-x)))[...,None] # combed-back top from a photo, his own sideburns below
    Image.fromarray((np.clip(b*w+np.clip(a*1.28,0,1)*(1-w),0,1)*255).astype('uint8')).save('tx/hair_photo.png')
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2_nohair.blend'));man=bpy.data.objects['Cassius'];arm=bpy.data.objects['Rig'];drop(man,'opacity')
    # barber's fade: almost skin at the ears and neck, full hair from the temples up
    PM=posmap(man,'m009_head',1.50);ok=PM[...,2]>0;ear,full=1.648,1.728;q=st(.004,.058,PM[...,1]);f=np.where(ok,st(ear-.080*q,full-.124*q,PM[...,2]),1);nape=np.where(ok,1-st(0,.02,PM[...,1])*(1-st(1.560,1.582,PM[...,2])),1);edge=np.minimum(np.arange(2048),2047-np.arange(2048))[None]*np.ones((2048,1));bk=G(np.where(ok,st(.045,.075,PM[...,1])*st(1.568,1.604,PM[...,2]),1.*(edge<300)),6);f=G(f,8);print('## head',[(round(float(PM[...,k][ok].min()),3),round(float(PM[...,k][ok].max()),3)) for k in range(3)])
    d=paint('tx/hair_photo.png','tx/head_painted.jpg','rbx/m009_head_normal.tga','tx/head.jpg','tx/head_n.jpg',color,thr=.35,ymax=660,side=420,detail=.95,bump=.4,gain=.45,soft=11,fade=(.30+.70*f)*G(nape,5),back=bk)
    slim(man);skull(man)
    shell(man,arm,d,lambda P:.0006+.0080*st(1.700,1.765,P[:,2])*(1-.75*st(.040,.075,np.abs(P[:,0])))+.0065*st(.03,.07,P[:,1])*st(1.59,1.66,P[:,2])*(1-st(1.70,1.765,P[:,2])),1.60,ramp=130,relax=8)
    Image.new('RGBA',(8,8)).save('tx/hair.png');softneck();bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('s2.blend'))
