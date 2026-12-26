import bpy,bmesh,pickle,numpy as np,math,os,time
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree,ConvexHull
import sys;sys.path.insert(0,'.');from who import W as WHO;BZ=WHO['belt'];T0=time.time();log=lambda *a:print('##',round(time.time()-T0,1),*a,flush=True)
D=os.getcwd()+'/'
bpy.ops.wm.open_mainfile(filepath=D+'s0.blend');sc=bpy.context.scene;man=bpy.data.objects['Cassius'];arm=bpy.data.objects['Rig'];arm.animation_data.action=None
for b in arm.pose.bones:b.matrix_basis=Matrix()
A=pickle.load(open('A.pkl','rb'));tu=pickle.load(open('tunic.pkl','rb'));cl=pickle.load(open('cloak.pkl','rb')) if WHO['cloak'] else None;P=A['fr'][16];gn=A['gn'];wt=A['wt'];tri=A['tri']
bones=[g for g in gn if g in A['pose']];Bm=np.stack([A['pose'][b]@np.linalg.inv(A['rest'][b]) for b in bones]);wt=wt[:,[gn.index(b) for b in bones]];wt/=wt.sum(1,keepdims=True)+1e-9
rng=np.random.default_rng(2);f=rng.integers(0,len(tri),160000);r=rng.random((160000,2));s=np.sqrt(r[:,0]);bc=np.stack([1-s,s*(1-r[:,1]),s*r[:,1]],1);sp=(P[tri[f]]*bc[:,:,None]).sum(1);sw=(wt[tri[f]]*bc[:,:,None]).sum(1)
fnn=np.cross(P[tri[:,1]]-P[tri[:,0]],P[tri[:,2]]-P[tri[:,0]]);_vn=np.zeros_like(P)
for _k in range(3):np.add.at(_vn,tri[:,_k],fnn)
_,_iv=np.unique(np.round(P,4),axis=0,return_inverse=True);_iv=_iv.ravel();_m=np.zeros((_iv.max()+1,3));np.add.at(_m,_iv,_vn);_vn=_m[_iv];_vn/=np.linalg.norm(_vn,axis=1,keepdims=True)+1e-12;sn=(_vn[tri[f]]*bc[:,:,None]).sum(1);sn/=np.linalg.norm(sn,axis=1,keepdims=True)+1e-12
TIDY=bool(WHO['pose']) or WHO['name'] not in('Cassius','Livia')
def outside(x,E,q,n,gap,reach,zone,rounds=12):
    """lift cloth that dips below another surface, spreading each lift softly so no bump shows"""
    t=cKDTree(q);cn=np.bincount(E.ravel(),minlength=len(x))[:,None];x=x.copy()
    for r in range(rounds):
        d,i=t.query(x);h=((x-q[i])*n[i]).sum(1);D=np.where(((h<gap)&(d<reach)&zone)[:,None],(gap-h)[:,None]*n[i],0)
        if r<rounds-3:
            for _ in range(3):
                a=np.zeros_like(D);np.add.at(a,E[:,0],D[E[:,1]]);np.add.at(a,E[:,1],D[E[:,0]]);a/=np.maximum(cn,1);D=np.where(np.linalg.norm(D,axis=1,keepdims=True)>np.linalg.norm(a,axis=1,keepdims=True),D,.8*a)
        x=x+D
    print('## lifted, still under:',int(((((x-q[t.query(x)[1]])*n[t.query(x)[1]]).sum(1)<gap*.3)&zone).sum()));return x
def fam(w,keys):return w[:,[i for i,b in enumerate(bones) if any(k in b for k in keys)]].sum(1)
def grid_edges(F):return np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,3]],F[:,[3,0]]]),1),axis=0)
def weights(x,F,mask,it):
    k=np.where(mask)[0];d,i=cKDTree(sp[k]).query(x,k=6);w=sw[k][i];w=(w/(d[...,None]+.01)).sum(1);w/=w.sum(1,keepdims=True);E=grid_edges(F);n=np.bincount(E.ravel(),minlength=len(x))[:,None]
    for _ in range(it):
        a=np.zeros_like(w);np.add.at(a,E[:,0],w[E[:,1]]);np.add.at(a,E[:,1],w[E[:,0]]);w=.5*w+.5*a/np.maximum(n,1)
    t=np.sort(w,1)[:,-4][:,None];w=np.where(w>=t,w,0);return w/w.sum(1,keepdims=True)
def unpose(x,w):
    M=np.einsum('nb,bij->nij',w,Bm);return np.einsum('nij,nj->ni',np.linalg.inv(M),np.c_[x,np.ones(len(x))])[:,:3]
aw=np.array(arm.matrix_world);awi=np.linalg.inv(aw);OBJ=[];POSED={}
def make(name,x,F,uv,mats,mat=None,w=None,mask=None,it=20,posed=True,loopuv=None):
    x=np.asarray(x,float);F=[list(map(int,q)) for q in F]
    if w is None:w=weights(x,np.array([q if len(q)==4 else q+[q[0]] for q in F]),mask,it)
    xr=unpose(x,w) if posed else x
    m=bpy.data.meshes.new(name);m.from_pydata((xr@awi[:3,:3].T+awi[:3,3]).tolist(),[],F);u=m.uv_layers.new(name='UVMap')
    for l in m.loops:u.data[l.index].uv=uv[l.vertex_index]
    o=bpy.data.objects.new(name,m);sc.collection.objects.link(o);o.parent=arm;o.modifiers.new('arm','ARMATURE').object=arm
    for k in mats:m.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k))
    if mat is not None:m.polygons.foreach_set('material_index',np.asarray(mat).astype(int))
    m.polygons.foreach_set('use_smooth',[True]*len(F))
    for j,bn in enumerate(bones):
        nz=np.where(w[:,j]>.001)[0]
        if len(nz):
            g=o.vertex_groups.new(name=bn)
            for i in nz:g.add([int(i)],float(w[i,j]),'REPLACE')
    POSED[name]=x if posed else np.einsum('nij,nj->ni',np.einsum('nb,bij->nij',w,Bm),np.c_[x,np.ones(len(x))])[:,:3];OBJ.append(o);return o
arms=fam(sw,('Forearm','Hand','Finger','UpperArm'));head=fam(sw,('Head','Eye','Jaw','Lip','Mouth','Cheek','Brow','Nose','Masseter','Caninus','Tongue'))
# ---- tunic
x=tu['x'].copy();F=tu['F'].copy();W=tu['W'];rep=np.arange(len(x));rep[W[:,1]]=W[:,0];Fw=rep[F]
used=np.unique(Fw);ix=-np.ones(len(x),int);ix[used]=np.arange(len(used));x2=x[used];F2=ix[Fw]
side=fam(sw,('UpperArm',));m=(fam(sw,('Forearm','Hand','Finger'))<.3)&(head<.3)&(sp[:,2]>.5)&~((side>.5)&(sp[:,2]<WHO['sidez']))
E_=grid_edges(F2);cn=np.bincount(E_.ravel(),minlength=len(x2))[:,None];sl=np.clip((np.abs(x2[:,0])-.19)/.05,0,1)[:,None]*np.clip((x2[:,2]-1.05)/.08,0,1)[:,None]
for _ in range(8 if TIDY else 22):
    a_=np.zeros_like(x2);np.add.at(a_,E_[:,0],x2[E_[:,1]]);np.add.at(a_,E_[:,1],x2[E_[:,0]]);x2=x2+sl*.5*(a_/cn-x2)
k_=np.where(arms>.5)[0];d_,i_=cKDTree(sp[k_]).query(x2);ax_=sp[k_][i_];o_=x2-ax_;push=(d_<.007)&(sl[:,0]>.2);x2[push]+=o_[push]/(d_[push][:,None]+1e-6)*(.007-d_[push][:,None])
if TIDY:x2=outside(x2,E_,sp,sn,.008,.06,x2[:,2]>.55)
make('Tunic',x2,F2,tu['uv'][used]*3.2,['linen','clavi'],tu['mat'],mask=m,it=40)
if WHO['cloak']:
    # ---- cloak with folds radiating from the shoulder pin
    x=cl['x'].copy();F=cl['F'];uv=cl['uv'];br=cl['brooch'];NAp=len(np.unique(uv[:,0]));n1=len(x)//NAp;g=x.reshape(n1,NAp,3);dv=np.gradient(g,axis=0);du=np.gradient(g,axis=1);nn=np.cross(dv,du);nn/=np.linalg.norm(nn,axis=2,keepdims=True)+1e-9
    if (nn[...,:2]*(g[...,:2])).sum()<0:nn=-nn
    d=np.linalg.norm(x-br,axis=1).reshape(n1,NAp);uu=uv[:,0].reshape(n1,NAp)/2.2;arc=uv[:,1].reshape(n1,NAp);edge=np.clip((arc-arc[0])/.05,0,1)
    for sgn,u0,c0,N,am in(() if WHO['shawl'] else ((1,0,1.5,15,.011),(-1,1,1.7,13,.010))):
        dx=np.abs(uu-u0)*c0;an=np.arctan2(arc-.07,dx+.02);rid=np.abs(np.sin(an*N/2+.6*np.sin(an*3)));rid=1-rid**.7;fall=np.clip((d-.02)/.09,0,1)*np.exp(-(d/.42)**2);g+=nn*(am*(rid-.3)*fall*edge)[...,None]
    x=g.reshape(-1,3)
    if TIDY: # the cloak must lie on top of the tunic everywhere
        tq=POSED['Tunic'][F2];cen=np.concatenate([tq.mean(1),tq.reshape(-1,3),(tq+np.roll(tq,1,1)).reshape(-1,3)/2]);fn_=np.cross(tq[:,2]-tq[:,0],tq[:,3]-tq[:,1]);vn_=np.zeros_like(x2)
        for k_i in range(4):np.add.at(vn_,F2[:,k_i],fn_)
        vn_/=np.linalg.norm(vn_,axis=1,keepdims=True)+1e-12;d_b,i_b=cKDTree(sp).query(x2);vn_*=1 if (vn_*sn[i_b]).sum()>0 else -1;vq=vn_[F2];nn_=np.concatenate([vq.mean(1),vq.reshape(-1,3),(vq+np.roll(vq,1,1)).reshape(-1,3)/2]);nn_/=np.linalg.norm(nn_,axis=1,keepdims=True)+1e-12
        x=outside(x,grid_edges(F),cen,nn_,.010,.07,x[:,2]>1.15)
    m=(arms<.25)&(head<.3)&(sp[:,2]>1.12);cm=None
    if WHO['shawl']:
        cf=F.mean(1).astype(int);rw=F[:,0]//NAp;cc=F[:,0]%NAp;e=np.minimum(cc,NAp-2-cc);r_=n1-2-rw;cm=((r_>=1)&(r_<=3))|((e>=1)&(e<=2)&(r_>=1))
    make('Cloak',x,F,uv*3,['wool','border'],cm,mask=m,it=60)
# ---- scarf (focale)
if WHO['scarf']:exec('''th=np.linspace(0,2*np.pi,97)[:-1];ph=np.linspace(0,2*np.pi,25)[:-1];band=sp[(np.abs(sp[:,2]-1.535)<.02)&(arms<.1)];c=band[:,:2].mean(0);h=ConvexHull(band[:,:2]-c);dr=np.stack([np.cos(th),np.sin(th)],1);den=dr@h.equations[:,:2].T;Rn=np.where(den>1e-6,-h.equations[:,2]/np.maximum(den,1e-6),9).min(1)
Tt,Pp=np.meshgrid(th,ph,indexing='ij');fr=-np.sin(Tt);w_=3*Pp+2*Tt+1.3*np.sin(2*Tt)+.5*np.sin(5*Tt);rid=.012*(np.abs(np.sin(w_*.5+.4))**.8-.55)+.004*np.sin(5*Pp-3*Tt);a=.017+.006*np.clip(fr,0,1)+rid;hh=.030+.008*np.clip(fr,0,1)+rid
Rr=Rn[:,None]+.017+.012*np.clip(fr,0,1)+a*np.cos(Pp);z=1.523-.022*np.clip(fr,-.6,1)+hh*np.sin(Pp);x=np.stack([c[0]+Rr*np.cos(Tt),c[1]+Rr*np.sin(Tt),z],-1).reshape(-1,3);I=np.arange(len(x)).reshape(96,24)
q=lambda I:np.stack([I,np.roll(I,-1,0),np.roll(np.roll(I,-1,0),-1,1),np.roll(I,-1,1)],-1).reshape(-1,4)
make('Scarf',x,q(I),np.stack([Tt.ravel()*.6,Pp.ravel()*.12*3],1),['scarf'],mask=(arms<.1)&(head<.6)&(sp[:,2]>1.42),it=10)''')
# ---- belt, buckle, hanging strap, brooch
q=lambda I:np.stack([I,np.roll(I,-1,0),np.roll(np.roll(I,-1,0),-1,1),np.roll(I,-1,1)],-1).reshape(-1,4)
tx=POSED['Tunic']
if WHO['apron']: # baker's apron: lies over the front of the tunic, bib and skirt in one piece
    nf=len(F2)//2;fu=tu['uv'][F[:nf]].mean(1);T_=WHO['tunic']['top'];w_=np.where(fu[:,1]>BZ+.02,.15,.26);ka=(np.abs(fu[:,0])<w_)&(fu[:,1]<BZ+.31)&(fu[:,1]>BZ-.42);Fa=F2[:nf][ka];ua=np.unique(Fa);im_=-np.ones(len(x2),int);im_[ua]=np.arange(len(ua));qv=tx[Fa];nv=np.zeros_like(tx);fq=np.cross(qv[:,2]-qv[:,0],qv[:,3]-qv[:,1])
    for k_i in range(4):np.add.at(nv,Fa[:,k_i],fq)
    nv=nv[ua];nv/=np.linalg.norm(nv,axis=1,keepdims=True)+1e-12;nv*=np.sign(-nv[:,1].mean());xa=tx[ua];Ea=grid_edges(im_[Fa]);ca=np.bincount(Ea.ravel(),minlength=len(xa))[:,None]
    for _ in range(6): # thicker cloth, softer folds
        a_=np.zeros_like(xa);np.add.at(a_,Ea[:,0],xa[Ea[:,1]]);np.add.at(a_,Ea[:,1],xa[Ea[:,0]]);xa=.5*xa+.5*a_/ca
    xa=outside(xa+nv*.008,Ea,tx[ua],nv,.0075,.08,np.ones(len(xa),bool),8);make('Apron',xa,im_[Fa],tu['uv'][ua]*3.2,['scarf'],mask=m,it=40);tx=np.concatenate([tx,xa])
zc=BZ+.005;K=[];th=np.linspace(0,2*np.pi,129)[:-1];dr=np.stack([np.cos(th),np.sin(th)],1)
p=tx[np.abs(tx[:,2]-zc)<.016][:,:2];p=p[np.linalg.norm(p,axis=1)<.5];h=ConvexHull(p);den=dr@h.equations[:,:2].T;Rb=np.where(den>1e-6,-h.equations[:,2]/np.maximum(den,1e-6),9).min(1)
pr=[(-.024,.0),(-.023,.006),(-.018,.0075),(0,.0085),(.018,.0075),(.023,.006),(.024,.0)];x=np.array([[(Rb[i]+o)*dr[i,0],(Rb[i]+o)*dr[i,1],zc+dz] for i in range(128) for dz,o in pr]);I=np.arange(len(x)).reshape(128,7)
Fb=np.stack([I[:,:-1],np.roll(I,-1,0)[:,:-1],np.roll(I,-1,0)[:,1:],I[:,1:]],-1).reshape(-1,4);cum=np.linspace(0,1.05,128)
torso=(arms<.05)&(sp[:,2]>BZ-.15)&(sp[:,2]<BZ+.15)
make('Belt',x,Fb,np.array([[cum[i]*4,k*.03*4/6*5] for i in range(128) for k in range(7)]),[WHO['beltmat'] or ('leather' if WHO['buckle'] else 'border')],mask=torso,it=30)
if WHO['pouch']: # little purse, tied to the belt
    i_=int(np.argmin(np.abs(th-np.radians(305))));o_=np.array([dr[i_,0],dr[i_,1],0]);s_=np.array([-o_[1],o_[0],0]);pc=o_*(Rb[i_]+.012)+np.array([0,0,zc]);t_=np.linspace(0,2*np.pi,29)[:-1]
    X_=np.array([[pc+np.array([0,0,z])+(s_*np.cos(t)*r*1.12+o_*(np.sin(t)*r*.62+max(0,r-.01)*.55))*(1+k_w*np.cos(9*t)) for t in t_] for z,r,k_w in((.012,.012,.0),(-.010,.0125,.0),(-.020,.017,.10),(-.025,.0095,.05),(-.031,.015,.08),(-.045,.028,.05),(-.062,.0355,.02),(-.080,.036,0),(-.094,.029,0),(-.103,.015,0),(-.105,.001,0))]);I=np.arange(X_.shape[0]*28).reshape(-1,28)
    make('Pouch',X_.reshape(-1,3),np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4),np.stack([np.tile(np.arange(28)/28.,len(X_)),np.repeat(np.arange(len(X_))/11.,28)],1),['leather'],mask=torso,it=2)
def boxgrid(fn,nu,nv):
    x=np.array([fn(i/nu,j/nv) for i in range(nu+1) for j in range(nv+1)]);I=np.arange(len(x)).reshape(nu+1,nv+1);return x,np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4)
yf=-(Rb[96]+.0085)
def torus(c,ax,ay,R1,R2,rr,name,mask,nu=40,nv=10,wob=0):
    c,ax,ay=map(np.array,(c,ax,ay));az=np.cross(ax,ay);x=[]
    for i in range(nu):
        t=2*np.pi*i/nu;ct,st=np.cos(t),np.sin(t);e=lambda v:np.sign(v)*abs(v)**.55 if wob else v
        o=c+ax*R1*e(ct)+ay*R2*e(st);rd=ax*ct+ay*st
        for j in range(nv):p_=2*np.pi*j/nv;x.append(o+rd*rr*np.cos(p_)+az*rr*np.sin(p_))
    I=np.arange(nu*nv).reshape(nu,nv);make(name,np.array(x),q(I),np.zeros((nu*nv,2)),['bronze'],mask=mask,it=30)
if WHO['buckle']:torus((.0,yf-.002,zc),(1,0,0),(0,0,1),.026,.029,.0045,'Buckle',torso,wob=1)
def strap(u,v):
    zz=zc-.02-.20*u;b=tx[(np.abs(tx[:,2]-zz)<.02)&(np.abs(tx[:,0]-.045)<.02)&(tx[:,1]<0)];return(.045+(v-.5)*.030*(1 if u<.93 else 1-.8*(u-.93)/.07),min(b[:,1].min()-.007,yf-.001 if u<.15 else 9),zz)
if WHO['buckle']:exec('''x,Fs=boxgrid(strap,16,3);y=x[:,1].reshape(17,4)[:,0];y=np.convolve(np.pad(y,3,mode='edge'),np.ones(7)/7,'valid');x[:,1]=np.repeat(y,4)-.002
make('Strap',x,Fs,np.stack([x[:,0]*4,x[:,2]*4],1),['leather'],mask=(arms<.05)&(sp[:,2]>.8)&(sp[:,2]<1.1),it=30)''')
if WHO['cloak']:cp=POSED['Cloak'];ti=BVHTree.FromPolygons(cp.tolist(),[list(map(int,q_)) for q_ in cl['F']])
if WHO['pin']:exec('''hit=ti.ray_cast(Vector((-.128,-.075,1.75)),Vector((0,0,-1)));bp0=np.array(hit[0]);nb=np.array(hit[1]);nb=nb*np.sign(nb[2]);nb=nb*.7+np.array([-.2,-.6,.3]);nb/=np.linalg.norm(nb);log('pin',bp0,nb);ax=np.cross(nb,[0,0,1]);ax/=np.linalg.norm(ax);ay=np.cross(nb,ax);shm=(arms<.4)&(sp[:,2]>1.4)&(sp[:,0]<-.08)
bp=bp0+nb*.007
torus(bp,ax,ay,.027,.027,.005,'Brooch',shm)
x=np.array([bp+nb*(.012*np.cos(k/5*np.pi/2))+(ax*np.cos(t)+ay*np.sin(t))*.0225*np.sin(k/5*np.pi/2) for k in range(6) for t in np.linspace(0,2*np.pi,25)[:-1]]);I=np.arange(len(x)).reshape(6,24);make('BroochDome',x,np.stack([I[:-1],I[1:],np.roll(I,-1,1)[1:],np.roll(I,-1,1)[:-1]],-1).reshape(-1,4),np.zeros((len(x),2)),['bronze'],mask=shm,it=30)''')
if WHO['pose']=='lamp': # a small clay oil lamp resting in his palm
    h_,k_,d_,a_,n_=A['hand'];fw=np.array([d_[0],d_[1],0]);fw/=np.linalg.norm(fw);sd=np.cross([0,0,1],fw);up=np.array([0,0,1.]);kc=np.mean(k_,0);c=h_*.18+kc*.82+n_*.036+fw*.022;c=np.array(c);hm=fam(sw,('R Hand',))>.6
    LX=[];LF=[];LM=[];
    def add(x,F,mt):
        n0=sum(len(v) for v in LX);LX.append(np.asarray(x));LF.extend([[i+n0 for i in f] for f in F]);LM.extend([mt]*len(F))
    def grid(X):
        a,b=X.shape[:2];I=np.arange(a*b).reshape(a,b);return X.reshape(-1,3),np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4).tolist()
    pr=[(0,-.0165),(.022,-.0165),(.024,-.013),(.036,-.006),(.0405,.002),(.038,.009),(.031,.0125),(.029,.0118),(.027,.0135),(.024,.0122),(.012,.0095),(.0075,.0105),(.0055,.0085),(.0045,.002)];t=np.linspace(0,2*np.pi,41)[:-1]
    noz=lambda t:1+.62*np.exp(-(np.arctan2(np.sin(t),np.cos(t))/.33)**2) # the spout grows out of the front
    X=np.array([[c+up*z+(fw*np.cos(a)+sd*np.sin(a))*r*(noz(a) if r>.026 else 1) for a in t] for r,z in pr]);add(*grid(X),0)
    ho=c+fw*.0545+up*.0125 # wick hole, wick, flame
    add(*grid(np.array([[ho+up*z+(fw*np.cos(a)+sd*np.sin(a))*r for a in t[::2]] for r,z in((.0105,-.004),(.0095,.0015),(.0065,.002),(.005,-.004))])),0)
    add(*grid(np.array([[ho+up*z+(fw*np.cos(a)+sd*np.sin(a))*r for a in t[::4]] for r,z in((.0028,-.004),(.0028,.005),(.0005,.006))])),1)
    add(*grid(np.array([[ho+up*(.004+.040*v)+fw*.004*np.sin(v*3)+(fw*np.cos(a)+sd*np.sin(a))*(.0078*np.sin(np.pi*min(1,v*.93+.07))**.8*(1-v)**.35+.0002) for a in t[::2]] for v in np.linspace(0,1,14)])),2)
    rc=c-fw*.046+up*.004;add(*grid(np.array([[rc+(fw*np.cos(b)+up*np.sin(b))*(.0135+.0042*np.cos(a))+sd*.0042*np.sin(a) for a in t[::4]] for b in np.linspace(0,2*np.pi,25)])),0)
    X=np.concatenate(LX);make('Lamp',X,LF,np.zeros((len(X),2)),['clay','wick','flame'],LM,mask=hm,it=0);log('lamp',ho)
if WHO['beads']: # glass and gold beads lying on the collarbones
    bt=BVHTree.FromPolygons(P.tolist(),tri.tolist());tt=BVHTree.FromPolygons(POSED['Tunic'].tolist(),[list(map(int,q_)) for q_ in F2]);X_=[];F_=[];M_=[];U_=[];n0=0;pts=[]
    for t in np.linspace(0,2*np.pi,400)[:-1]:
        ct,st=np.cos(t),np.sin(t);fr=max(0,-st);z=1.468-.052*fr**1.5+.02*max(0,st);h=bt.ray_cast(Vector((ct*.35,st*.35+.0,z)),Vector((-ct,-st,0)))
        h2=tt.ray_cast(Vector((ct*.35,st*.35,z)),Vector((-ct,-st,0)))
        if h2[0] and h[0] and h2[3]<h[3] and st<-.3:h=h2
        if h[0]:pts.append(np.array(h[0])+np.array(h[1])*np.sign(np.array(h[1])@[ct,st,0])*.006)
    pts=np.array(pts);k5=np.ones(9)/9;pts=np.stack([np.convolve(np.r_[pts[-4:,k],pts[:,k],pts[:4,k]],k5,'valid') for k in range(3)],1);L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[pts,pts[:1]],axis=0),axis=1))];s_=0;i=0;c2=np.r_[pts,pts[:1]]
    while s_<L_[-1]-.004:
        r_=.0062 if i%4==0 else .0042;s_+=r_;ce=np.array([np.interp(s_,L_,c2[:,k]) for k in range(3)]);s_+=r_*1.02
        th_=np.linspace(0,2*np.pi,11)[:-1];ph_=np.linspace(.15,np.pi-.15,6);v=np.array([ce+r_*np.array([np.sin(p)*np.cos(t),np.sin(p)*np.sin(t),np.cos(p)]) for p in ph_ for t in th_]);I=np.arange(60).reshape(6,10)+n0;X_.append(v);f_=np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4);F_.append(f_);M_+=[0 if i%4==0 else 1]*len(f_);n0+=60;i+=1
    x=np.concatenate(X_);make('Necklace',x,np.concatenate(F_),np.zeros((len(x),2)),['bronze','glass'],M_,mask=(arms<.05)&(head<.4)&(sp[:,2]>1.36),it=4)
log('garments')
# ---- sandals cut from the shape of his own feet
mw=np.array(man.matrix_world);bmw=man.matrix_world
def straps(side):
    sg=1 if side=='L' else -1;full=bmesh.new();full.from_mesh(man.data);full.transform(bmw);mi=[i for i,m in enumerate(man.data.materials) if m.name.endswith('_body')]
    bmesh.ops.delete(full,geom=[f for f in full.faces if f.material_index not in mi or f.calc_center_median().z>.42 or f.calc_center_median().x*sg<0],context='FACES')
    if full.verts.layers.shape:
        for k in list(full.verts.layers.shape.keys())[::-1]:full.verts.layers.shape.remove(full.verts.layers.shape[k])
    bmesh.ops.remove_doubles(full,verts=full.verts,dist=.0005);V=np.array([v.co for v in full.verts if v.co.z<.06]);t=V[V[:,1]<V[:,1].min()+.05].mean(0);h=V[V[:,1]>V[:,1].max()-.05].mean(0);fw=Vector((t-h)*[1,1,0]).normalized();rt=Vector((-fw.y,fw.x,0));o=Vector((h[0],h[1],0));Ln=(Vector(t)-o).dot(fw)
    out=bmesh.new();dl=out.verts.layers.deform.verify()
    def band(planes,test=None,off=.0035,shrink=0):
        b=full.copy();
        for co,no in planes:bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=co,plane_no=no,clear_outer=True)
        if test:bmesh.ops.delete(b,geom=[f for f in b.faces if not test(f)],context='FACES')
        bmesh.ops.subdivide_edges(b,edges=b.edges[:],cuts=1,use_grid_fill=True,smooth=.6);b.normal_update()
        N={v:v.normal.copy() for v in b.verts};bd={v for v in b.verts if v.is_boundary}
        for v in b.verts:v.co+=N[v]*(off if v not in bd else .0004)
        me=bpy.data.meshes.new('t');b.to_mesh(me);b.free();out.from_mesh(me)
    up=Vector((0,0,1))
    for z,hw,ti in((.093,.009,.25),(.150,.0065,-.12),(.200,.0065,.12),(.250,.0065,-.12),(.292,.010,0)):
        n=(up+fw*ti).normalized();c=o+fw*.05+up*z;band([(c+n*hw,n),(c-n*hw,-n)])
    top=lambda f:f.calc_center_median().z>.006
    for p,hw,ti in((.86*Ln+0,.010,.0),(.60*Ln,.010,.35),(.40*Ln,.009,.75)):
        n=(fw+up*ti).normalized();c=o+fw*p+up*.03;band([(c+n*hw,n),(c-n*hw,-n)],top)
    band([(o+rt*.0085,rt),(o-rt*.0085,-rt)],lambda f:f.normal.z>.15 and (f.calc_center_median()-o).dot(fw)>.10 and f.calc_center_median().z>.02 and (f.calc_center_median()-o).dot(fw)<.88*Ln,.0045)
    band([(o+fw*.045-fw*.0+up*0,fw),(o+up*.06,up)],lambda f:f.calc_center_median().z>.004)
    # sole
    p=np.array([v.co for v in full.verts if v.co.z<.055])[:,:2];s2=np.array([[ (Vector((*q_,0))-o).dot(fw),(Vector((*q_,0))-o).dot(rt)] for q_ in p]);us=np.linspace(s2[:,0].min()-.006,s2[:,0].max()+.006,26);lo=[];hi=[]
    for u in us:
        k=np.abs(s2[:,0]-u)<.028;lo.append(s2[k,1].min()-.004);hi.append(s2[k,1].max()+.004)
    sm=lambda a:np.convolve(np.pad(a,2,mode='edge'),[.1,.2,.4,.2,.1],'valid');lo,hi=sm(np.array(lo)),sm(np.array(hi));e=np.sqrt(np.clip(1-((us-us.mean())/(us[-1]-us.mean()))**8,0,1));mid=(lo+hi)/2;lo=mid+(lo-mid)*e;hi=mid+(hi-mid)*e
    ring=[(u,a) for u,a in zip(us,lo)]+[(u,a) for u,a in zip(us[::-1],hi[::-1])];vt=[out.verts.new(o+fw*u+rt*a+up*.004) for u,a in ring];vb=[out.verts.new(o+fw*u+rt*a+up*-.013) for u,a in ring];n=len(ring)
    for i in range(n):
        try:out.faces.new((vt[i],vt[(i+1)%n],vb[(i+1)%n],vb[i]))
        except ValueError:pass
    out.faces.new(vt[::-1]);out.faces.new(vb);bmesh.ops.triangulate(out,faces=out.faces[:]);bmesh.ops.recalc_face_normals(out,faces=out.faces[:]);out.verts.index_update()
    x=np.array([v.co for v in out.verts]);F=[[v.index for v in f.verts] for f in out.faces];rb=np.array([bmw@v.co for v in man.data.vertices]);d,i=cKDTree(rb).query(x,k=3);w=(wt[i]/(d[...,None]+.004)).sum(1);w/=w.sum(1,keepdims=True);t4=np.sort(w,1)[:,-4][:,None];w=np.where(w>=t4,w,0);w/=w.sum(1,keepdims=True)
    make('Sandal_'+side,x,F,np.stack([x[:,0]*5+x[:,2]*3,x[:,1]*5+x[:,2]*3],1),['leather'],w=w,posed=False)
straps('L');straps('R');log('sandals')
if WHO['cloak']:
    # ---- drop tunic faces that sit fully under the cloak, so they can never poke through
    t_o=bpy.data.objects['Tunic'];tp=POSED['Tunic'];cF=cl['F'];NC=NAp;rows=np.arange(len(cp))//NC;cols=np.arange(len(cp))%NC;ins=(rows>=2)&(rows<n1-4)&(cols>=2)&(cols<NC-2);b=bmesh.new();b.from_mesh(t_o.data);b.verts.ensure_lookup_table();ds=[]
    for fc in b.faces:
        p=np.mean([tp[v.index] for v in fc.verts],0);dx=np.array([p[0],p[1]-.0,0.]);dx/=np.linalg.norm(dx)+1e-9
        if p[2]>WHO['necktop']-.145:dx=dx*.5+np.array([0,0,.8]);dx/=np.linalg.norm(dx)
        sd=np.array([-dx[1],dx[0],0.]);cov=True # must stay covered from every side a viewer could stand
        for e_ in(dx,dx+.9*sd,dx-.9*sd,dx+np.array([0,0,-.6]),dx+np.array([0,0,.6])):
            e_=e_/np.linalg.norm(e_);h=ti.ray_cast(Vector(p-dx*.035),Vector(e_),.45)
            if h[0] is None or not ins[cF[h[2]]].all():cov=False;break
        if cov:ds.append(fc)
    print('## hidden tunic faces',len(ds),'of',len(b.faces));bmesh.ops.delete(b,geom=ds,context='FACES');b.to_mesh(t_o.data);b.free()
if WHO['shawl'] and WHO['cloak']: # same for the belt
    bo=bpy.data.objects['Belt'];bx=POSED['Belt'];b=bmesh.new();b.from_mesh(bo.data);ds=[]
    for fc in b.faces:
        p=np.mean([bx[v.index] for v in fc.verts],0);dx=np.array([p[0],p[1],0.]);dx/=np.linalg.norm(dx);sd=np.array([-dx[1],dx[0],0.]);cov=True
        for e_ in(dx,dx+.9*sd,dx-.9*sd,dx+np.array([0,0,-.6])):
            e_=e_/np.linalg.norm(e_);h=ti.ray_cast(Vector(p-dx*.035),Vector(e_),.45)
            if h[0] is None or not ins[cF[h[2]]].all():cov=False;break
        if cov:ds.append(fc)
    bmesh.ops.delete(b,geom=ds,context='FACES');b.to_mesh(bo.data);b.free()
# ---- remove skin that is always covered
b=bmesh.new();b.from_mesh(man.data);tw=lambda i,k:sum(wt[i,j] for j,bn in enumerate(bones) if any(q_ in bn for q_ in k));ds=[]
for fc in b.faces:
    if not man.data.materials[fc.material_index].name.startswith('m021'):continue
    z=np.mean([P[v.index][2] for v in fc.verts]);c=np.mean([tw(v.index,('Spine','Pelvis','Thigh','Clavicle')) for v in fc.verts])
    lu=b.loops.layers.uv.active;uu_=sum(l[lu].uv.x for l in fc.loops)/len(fc.loops);vv_=1-sum(l[lu].uv.y for l in fc.loops)/len(fc.loops);suit=WHO['body']=='Sports_Female_01' and man.data.materials[fc.material_index].name.startswith('m021_body') and .27<uu_<.73 and vv_>.755 # swimsuit of the base body
    if suit or (c>.75 and WHO['skin'][0]<z<WHO['skin'][1]):ds.append(fc)
bmesh.ops.delete(b,geom=ds,context='FACES');b.to_mesh(man.data);b.free();man.data.polygons.foreach_set('use_smooth',[True]*len(man.data.polygons))
# shape keys worth keeping for blinking, talking and mood
KEEP=('AK_09_EyeBlinkLeft','AK_10_EyeBlinkRight','AK_25_JawOpen','AK_01_BrowDownLeft','AK_02_BrowDownRight','AK_03_BrowInnerUp','AK_44_MouthSmileLeft','AK_45_MouthSmileRight','AK_19_EyeSquintLeft','AK_20_EyeSquintRight');kb=man.data.shape_keys.key_blocks;log([k.name for k in kb if k.name.startswith(('AK','AA'))])
for k in list(kb)[1:]:
    if not(k.name.startswith(('AA_','AK_'))):man.shape_key_remove(k)
# ---- soft contact shadows stored per vertex
arm.animation_data.action=bpy.data.actions['idle'];arm.animation_data.action_slot=bpy.data.actions['idle'].slots[0];sc.frame_set(60);dg=bpy.context.evaluated_depsgraph_get();AV=[];AF=[];per=[]
for o in OBJ+[man]:
    e=o.evaluated_get(dg);m=e.to_mesh();M=e.matrix_world;v=[M@k.co for k in m.vertices];nq=(M.to_3x3().inverted().transposed());nr=[(nq@k.normal).normalized() for k in m.vertices];off=len(AV)
    hair=[i for i,k in enumerate(o.data.materials) if 'opacity' in k.name];AF+=[[i+off for i in p.vertices] for p in m.polygons if p.material_index not in hair];AV+=v;per.append((o,v,nr));e.to_mesh_clear()
tree=BVHTree.FromPolygons(AV,AF);rr=np.random.default_rng(3).normal(size=(28,3));rr/=np.linalg.norm(rr,axis=1,keepdims=True);rr=[Vector(k) for k in rr]
for o,v,nr in per:
    two=o.name in('Tunic','Cloak');col=np.ones((len(v),4))
    for i,(p,n_) in enumerate(zip(v,nr)):
        occ=99
        for nn_ in((n_,-n_) if two else (n_,)):
            oc=0;q_=p+nn_*.004
            for d_ in rr:
                d_=(d_+nn_*1.02).normalized();h=tree.ray_cast(q_,d_,.35)
                if h[0] is not None:oc+=1-(h[3]/.35)*.7
            occ=min(occ,oc)
        col[i,:3]=max(.18,1-occ/28*1.05)
    c_=o.data.color_attributes.new('AO','FLOAT_COLOR','POINT');c_.data.foreach_set('color',col.ravel())
arm.animation_data.action=None;log('ao')
bpy.ops.wm.save_as_mainfile(filepath=D+'s2.blend');log('saved',[(o.name,len(o.data.polygons)) for o in OBJ+[man]])
