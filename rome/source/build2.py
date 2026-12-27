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
if WHO['cuirass']: # stiff leather armour around the chest; the tunic is held inside it
    bodyT=BVHTree.FromPolygons(P.tolist(),tri.tolist());tor=(arms<.12)&(head<.2);CT=np.linspace(0,2*np.pi,97)[:-1];CD=np.stack([np.cos(CT),np.sin(CT)],1);CZ=np.linspace(BZ-.07,1.345,30);CR=[]
    d_a,i_a=cKDTree(sp).query(x2);sleeve0=arms[i_a]>.35
    for z in CZ:
        q_=np.concatenate([sp[tor&(np.abs(sp[:,2]-z)<.02)][:,:2]*1.04])-[0,.01];q_=q_[np.abs(q_[:,0])<.235];h=ConvexHull(q_);den=CD@h.equations[:,:2].T;CR.append(np.where(den>1e-6,-h.equations[:,2]/np.maximum(den,1e-6),9).min(1))
    from scipy.ndimage import gaussian_filter as GF
    CR=GF(np.array(CR),(2.5,2.0),mode=('nearest','wrap'))+.016;CR[:6]+=np.linspace(.012,0,6)[:,None]
    sleeve=np.abs(x2[:,0])>np.interp(x2[:,2],CZ,np.maximum(CR[:,0],CR[:,48]))+.012;sleeve&=np.abs(x2[:,0])>np.interp(x2[:,2],[1.13,1.30],[.285,.185]);a_=x2-[0,.01,0];th_=np.arctan2(a_[:,1],a_[:,0])%(2*np.pi);rr_=np.linalg.norm(a_[:,:2],axis=1);iz=np.interp(x2[:,2],CZ,np.arange(30));lim=CR[np.round(iz).astype(int),np.round(th_/(2*np.pi)*96).astype(int)%96]-.007;sh_=np.clip((x2[:,2]-(BZ-.13))/.05,0,1)*(1-np.clip((x2[:,2]-1.31)/.05,0,1))*(~sleeve);k_=np.where(rr_>lim,(lim/rr_-1)*sh_+1,1);x2[:,0]*=k_;x2[:,1]=(x2[:,1]-.01)*k_+.01
    E9=grid_edges(F2);c9=np.maximum(np.bincount(E9.ravel(),minlength=len(x2)),1)[:,None];mv=(k_<.999).astype(float);nb=np.zeros(len(x2));np.add.at(nb,E9[:,0],mv[E9[:,1]]);np.add.at(nb,E9[:,1],mv[E9[:,0]]);ed_=((nb>0)&(nb<c9[:,0])).astype(float)[:,None]
    for _ in range(4):
        q9=np.zeros_like(ed_);np.add.at(q9,E9[:,0],ed_[E9[:,1]]);np.add.at(q9,E9[:,1],ed_[E9[:,0]]);ed_=np.maximum(ed_,.75*np.minimum(q9/2,1))
    for _ in range(14): # smooth the cloth where it comes out from under the armour
        q9=np.zeros_like(x2);np.add.at(q9,E9[:,0],x2[E9[:,1]]);np.add.at(q9,E9[:,1],x2[E9[:,0]]);x2=x2+(q9/c9-x2)*.6*ed_
    rr_=np.linalg.norm(x2[:,:2]-[0,.01],axis=1);k_=np.where((rr_>lim)&~sleeve,(lim/np.maximum(rr_,1e-6)-1)*sh_+1,1);x2[:,0]*=k_;x2[:,1]=(x2[:,1]-.01)*k_+.01
if WHO['cuirass']: # keep the sleeves outside his arms
    xS=x2.copy();ai_=np.where(arms>.3)[0];ta_=cKDTree(sp[ai_])
    for it9 in range(24):
        d9,i9=ta_.query(x2,k=4);j9=ai_[i9];h9=((x2[:,None]-sp[j9])*sn[j9]).sum(-1);w9=1/(d9+.004);h9=(h9*w9).sum(1)/w9.sum(1);n9=(sn[j9]*w9[...,None]).sum(1);n9/=np.linalg.norm(n9,axis=1,keepdims=True)+1e-9
        ex9=(np.linalg.norm(x2[:,:2]-[0,.01],axis=1)>lim+.004)|(sh_<.5);ex9&=np.abs(x2[:,0])>.187;g9=(d9[:,0]<.07)&(h9<.017)&ex9;x2=x2+n9*(np.clip(.017-h9,0,.03)*g9*.6)[:,None]
        if it9<20:
            q9=np.zeros_like(x2);np.add.at(q9,E9[:,0],x2[E9[:,1]]);np.add.at(q9,E9[:,1],x2[E9[:,0]]);x2=x2+(q9/c9-x2)*.35*np.minimum(ed_+.0,1)*ex9[:,None]
    # below the belt everything hangs straight down: no puffed-out hips or seat
    HZ=np.linspace(.50,BZ-.03,34);bd=sp[(arms<.12)&(sp[:,2]<1.0)];hr=lambda q:(lambda h:(lambda den:np.where(den>1e-6,-h.equations[:,2]/np.maximum(den,1e-6),9).min(1))(CD@h.equations[:,:2].T))(ConvexHull(q));Hs=[];Hb=[]
    for z in HZ:
        q_=x2[(np.abs(x2[:,2]-z)<.02)&(np.abs(x2[:,0])<.30)][:,:2]-[0,.01];Hs.append(hr(q_) if len(q_)>20 else np.full(96,np.nan));q_=bd[np.abs(bd[:,2]-z)<.02][:,:2]-[0,.01];Hb.append(hr(q_)+.024)
    Hs=np.array(Hs);ok_=~np.isnan(Hs[:,0]);Hs=Hs[ok_];HZ=HZ[ok_];Hb=np.array(Hb)[ok_];k7=int(np.argmin(np.abs(HZ-.76)));t7=np.clip((HZ-HZ[k7])/(HZ[-1]-HZ[k7]),0,1)[:,None];wst=CR[3]-.004;Lm=wst*t7+np.maximum(Hb[k7],wst*.98)*(1-t7);Lm=np.where(HZ[:,None]<HZ[k7],np.maximum(Hb,Lm),Lm);Lm=GF(Lm,(1.5,2),mode=('nearest','wrap'));fc=np.minimum(1,Lm/Hs);fc=GF(fc,(1.,2),mode=('nearest','wrap'))
    from scipy.ndimage import map_coordinates as MC
    b9=(x2[:,2]<BZ+.0)&(np.abs(x2[:,0])<.32);a9=np.arctan2(x2[:,1]-.01,x2[:,0])%(2*np.pi);f9=MC(np.concatenate([fc,fc[:,:1]],1),[np.interp(x2[:,2],HZ,np.arange(len(HZ))),a9/(2*np.pi)*96],order=1,mode='nearest');f9=1+(f9-1)*np.clip((BZ-x2[:,2])/.04,0,1)*b9;x2[:,0]*=f9;x2[:,1]=(x2[:,1]-.01)*f9+.01;print('## skirt pulled in to',f9.min().round(3))
    il_=np.where((sp[:,2]<.95)&(arms<.05))[0];tl_=cKDTree(sp[il_]);lo9=(x2[:,2]<.93)&(np.abs(x2[:,0])<.34)
    for it9 in range(22): # cloth always outside the legs, bridging softly between them
        d9,i9=tl_.query(x2,k=4);j9=il_[i9];h9=((x2[:,None]-sp[j9])*sn[j9]).sum(-1);w9=1/(d9+.004);h9=(h9*w9).sum(1)/w9.sum(1);out=x2-[0,.01,0];out[:,2]=0;out/=np.maximum(np.linalg.norm(out,axis=1),1e-6)[:,None];g9=lo9&(d9[:,0]<.09)&(h9<.013);x2=x2+out*(np.clip(.013-h9,0,.03)*g9*.7)[:,None]
        if it9<18:
            q9=np.zeros_like(x2);np.add.at(q9,E9[:,0],x2[E9[:,1]]);np.add.at(q9,E9[:,1],x2[E9[:,0]]);dl=q9/c9-x2;dl[:,2]=0;x2=x2+dl*(.22*lo9*(c9[:,0]>3.5))[:,None]
    print('## skirt points inside the legs',int((lo9&(h9<0)&(d9[:,0]<.05)).sum()))
    print('## sleeve points still inside the arm',int(((h9<0)&ex9&(d9[:,0]<.07)).sum()))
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
    if WHO['shawl'] or WHO['cloakborder']:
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
if WHO['cuirass']:
    q_w=lambda I:np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4);tm=(arms<.05)&(head<.1)&(sp[:,2]>.95)
    rel=np.zeros_like(CR);zc_=CZ[:,None];ax_=np.abs(CR*CD[:,0][None]);fr_=(CD[:,1]<0)[None] # shallow muscle relief pressed into the leather
    rel+=fr_*.009*np.exp(-((ax_-.075)/.052)**2-((zc_-1.285)/.045)**2);rel-=fr_*.004*np.exp(-(ax_/.010)**2)*np.exp(-((zc_-1.19)/.13)**2);rel+=fr_*.004*sum(np.exp(-((ax_-.035)/.024)**2-((zc_-z)/.022)**2) for z in(1.085,1.14,1.195))
    X_=np.stack([(CR+rel)*CD[:,0],.01+(CR+rel)*CD[:,1],np.repeat(CZ[:,None],96,1)],-1);inn=X_[[-1]].copy();inn[...,:2]=(inn[...,:2]-[0,.01])*.955+[0,.01];lo_=X_[[0]].copy();lo_[...,:2]=(lo_[...,:2]-[0,.01])*.965+[0,.01];X_=np.concatenate([lo_,X_,inn]);I=np.arange(32*96).reshape(32,96)
    make('Cuirass',X_.reshape(-1,3),q_w(I),np.stack([np.tile(np.arange(96)/96*3.4,32),np.repeat(np.arange(32)*.055,96)],1),['armour'],mask=tm,it=30)
    fl=tu['uv'].copy();n_h=len(x)//2;x_f=tu['x'] # shoulder straps follow the tunic over the shoulders
    fu=np.stack([tu['uv'][F][:,:,0].mean(1)%1.0 if 0 else tu['uv'][F][:,:,0].mean(1),tu['uv'][F][:,:,1].mean(1)],1);fu[len(F)//2:,0]-=1.0;ks=(np.abs(np.abs(fu[:,0])-.150)<.034)&(fu[:,1]>1.275);Fs_=F2[ks];us_=np.unique(Fs_);im2=-np.ones(len(x2),int);im2[us_]=np.arange(len(us_));nn2=np.zeros_like(xS);fq=np.cross(xS[Fs_][:,2]-xS[Fs_][:,0],xS[Fs_][:,3]-xS[Fs_][:,1])
    for k_i in range(4):np.add.at(nn2,Fs_[:,k_i],fq)
    nn2=nn2[us_];nn2/=np.linalg.norm(nn2,axis=1,keepdims=True)+1e-9;d_,i_=cKDTree(sp).query(xS[us_]);nn2*=np.sign((nn2*sn[i_]).sum(1))[:,None];xs_=xS[us_]+nn2*.011;E3=grid_edges(im2[Fs_]);c3=np.bincount(E3.ravel(),minlength=len(xs_))[:,None]
    for _ in range(8):
        a3=np.zeros_like(xs_);np.add.at(a3,E3[:,0],xs_[E3[:,1]]);np.add.at(a3,E3[:,1],xs_[E3[:,0]]);xs_=.6*xs_+.4*a3/c3
    lowz=np.clip((1.36-xs_[:,2])/.06,0,1);tt=np.arctan2(xs_[:,1]-.01,xs_[:,0])%(2*np.pi);RR=CR[np.clip(np.round(np.interp(xs_[:,2],CZ,np.arange(30))).astype(int),0,29),np.round(tt/(2*np.pi)*96).astype(int)%96]+.0175;rn=np.linalg.norm(xs_[:,:2]-[0,.01],axis=1);f3=np.where(rn<RR,1+(RR/rn-1)*lowz,1);xs_[:,0]*=f3;xs_[:,1]=(xs_[:,1]-.01)*f3+.01
    make('ShoulderStraps',xs_,im2[Fs_],tu['uv'][us_]*4,['leather'],mask=(arms<.3)&(head<.2)&(sp[:,2]>1.2),it=20)
    # hanging leather strips
    X_=[];F_=[];U_=[];n0=0;tpts=POSED['Tunic'];Hh=[]
    for z in np.linspace(BZ-.055,BZ-.255,7):
        q_=tpts[np.abs(tpts[:,2]-z)<.016][:,:2]-[0,.01];h=ConvexHull(q_);den=CD@h.equations[:,:2].T;Hh.append(np.where(den>1e-6,-h.equations[:,2]/np.maximum(den,1e-6),9).min(1)+.007)
    Hh=np.array(Hh);Hh[0]=np.minimum(Hh[0],CR[0]+.004);Hh=np.maximum(np.maximum.accumulate(Hh,0),CR[0]+.003)
    for k in range(22):
        t0=2*np.pi*k/22;w_=2*np.pi/22*.43
        for lay in(0,1):
            g_=np.array([[(lambda R_:[R_*np.cos(t),.01+R_*np.sin(t),BZ-.055-.20*min(1,(j/6))-(.012*(1-((c-1)/1.0)**2) if j==6 else 0)])(np.interp(t%(2*np.pi),np.r_[CT,2*np.pi],np.r_[Hh[j],Hh[j][0]])+(.003 if lay==0 else 0)+.002*(1-abs(c-1))) for c,t in enumerate((t0-w_,t0,t0+w_))] for j in range(7)])
            I=np.arange(21).reshape(7,3)+n0;X_.append(g_.reshape(-1,3));f_=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4);F_.append(f_ if lay==0 else f_[:,::-1]);U_.append(np.array([[c*.06+k*.13,j*.14] for j in range(7) for c in range(3)]));n0+=21
    make('Strips',np.concatenate(X_),np.concatenate(F_),np.concatenate(U_),['leather'],mask=m,it=0)
tx=POSED['Tunic']
if WHO['cuirass']:tx=np.concatenate([tx,POSED['Cuirass'][96:-96]])
if WHO['apron']: # baker's apron: lies over the front of the tunic, bib and skirt in one piece
    nf=len(F2)//2;fu=tu['uv'][F[:nf]].mean(1);T_=WHO['tunic']['top'];w_=np.where(fu[:,1]>BZ+.02,.15,.26);ka=(np.abs(fu[:,0])<w_)&(fu[:,1]<BZ+.31)&(fu[:,1]>BZ-.42);Fa=F2[:nf][ka];ua=np.unique(Fa);im_=-np.ones(len(x2),int);im_[ua]=np.arange(len(ua));qv=tx[Fa];nv=np.zeros_like(tx);fq=np.cross(qv[:,2]-qv[:,0],qv[:,3]-qv[:,1])
    for k_i in range(4):np.add.at(nv,Fa[:,k_i],fq)
    nv=nv[ua];nv/=np.linalg.norm(nv,axis=1,keepdims=True)+1e-12;nv*=np.sign(-nv[:,1].mean());xa=tx[ua];Ea=grid_edges(im_[Fa]);ca=np.bincount(Ea.ravel(),minlength=len(xa))[:,None]
    for _ in range(6): # thicker cloth, softer folds
        a_=np.zeros_like(xa);np.add.at(a_,Ea[:,0],xa[Ea[:,1]]);np.add.at(a_,Ea[:,1],xa[Ea[:,0]]);xa=.5*xa+.5*a_/ca
    xa=outside(xa+nv*.008,Ea,tx[ua],nv,.0075,.08,np.ones(len(xa),bool),8);make('Apron',xa,im_[Fa],tu['uv'][ua]*3.2,['scarf'],mask=m,it=40);tx=np.concatenate([tx,xa])
zc=BZ+.005;K=[];th=np.linspace(0,2*np.pi,129)[:-1];dr=np.stack([np.cos(th),np.sin(th)],1)
p=tx[np.abs(tx[:,2]-zc)<.016][:,:2];p=p[np.linalg.norm(p,axis=1)<.5];h=ConvexHull(p);den=dr@h.equations[:,:2].T;Rb=np.where(den>1e-6,-h.equations[:,2]/np.maximum(den,1e-6),9).min(1)
pr=[(z_*WHO['beltw'],o_) for z_,o_ in[(-.024,.0),(-.023,.006),(-.018,.0075),(0,.0085),(.018,.0075),(.023,.006),(.024,.0)]];x=np.array([[(Rb[i]+o)*dr[i,0],(Rb[i]+o)*dr[i,1],zc+dz] for i in range(128) for dz,o in pr]);I=np.arange(len(x)).reshape(128,7)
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
if WHO['bracers']: # leather wrist guards, laced, shaped on his own forearms
    bt_=BVHTree.FromPolygons(P.tolist(),tri.tolist())
    for s_ in 'LR':
        a_=A['pose'][f'Bip01 {s_} Forearm'][:3,3];b_=A['pose'][f'Bip01 {s_} Hand'][:3,3];d_=(b_-a_);L_=np.linalg.norm(d_);d_/=L_;e1=np.cross(d_,[0,1,0]);e1/=np.linalg.norm(e1);e2=np.cross(d_,e1);rows=[]
        for i_,t in enumerate(np.linspace(.40,.93,16)):
            c_=a_+d_*L_*t;rw=[]
            for g_ in np.linspace(0,2*np.pi,33)[:-1]:
                v_=e1*np.cos(g_)+e2*np.sin(g_);h=bt_.ray_cast(Vector(c_),Vector(v_),.12);rw.append(h[3] if h[0] is not None else .035)
            rows.append(rw)
        from scipy.ndimage import gaussian_filter as GF
        rw=GF(np.array(rows),(1.2,1.5),mode=('nearest','wrap'))+.0055;rw[[0,-1]]+=.002;rw[[4,11]]+=.0022;rw[[5,12]]+=.0022
        X_=np.array([[a_+d_*L_*t+(e1*np.cos(g_)+e2*np.sin(g_))*rw[i_,j_] for j_,g_ in enumerate(np.linspace(0,2*np.pi,33)[:-1])] for i_,t in enumerate(np.linspace(.40,.93,16))]);c0=X_.mean(1,keepdims=True);X_=np.concatenate([c0[:1]+(X_[:1]-c0[:1])*.88,X_,c0[-1:]+(X_[-1:]-c0[-1:])*.88]);I=np.arange(18*32).reshape(18,32)
        make('Bracer_'+s_,X_.reshape(-1,3),np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4),np.stack([np.tile(np.arange(32)/32*.9,18),np.repeat(np.arange(18)*.06,32)],1),['leather'],mask=fam(sw,(f'{s_} Forearm',f'{s_} Hand'))>.8,it=3)
if WHO['sword']: # short Roman sword in its scabbard, hung from the belt
    i_=int(np.argmin(np.abs(th-np.radians(222))));o_=np.array([dr[i_,0],dr[i_,1],0]);s_=np.array([-o_[1],o_[0],0]);dn=np.array([0,0,-1.])+s_*.0-np.array([0,-.10,0]);u_=o_/np.linalg.norm(o_);p0=o_*(Rb[i_]+.030)+np.array([0,0,zc+.03])
    if WHO['cuirass']: # hang it clear of the chest above and the leather strips below
        a9=np.arctan2(o_[1],o_[0])%(2*np.pi);at=lambda R_:np.interp(a9,np.r_[CT,2*np.pi],np.r_[R_,R_[0]]);rh=max(at(CR[k]) for k in np.where((CZ>zc)&(CZ<zc+.20))[0])+.026;rs=at(Hh[-1])+.020;zh,zl=zc+.17,BZ-.255;f0=(zc+.03-zl)/(zh-zl);r0=max(rs+(rh-rs)*f0,Rb[i_]+.026);p0=u_*r0+np.array([0,.01,zc+.03]);dn=dn+u_*(rs-rh)/(zh-zl)
    dn/=np.linalg.norm(dn);X_=[];F_=[];M_=[];n0=0
    def ring(prof,mt,N=20):
        global n0
        t_=np.linspace(0,2*np.pi,N+1)[:-1];g_=np.array([[p0+dn*l+(s_*np.sign(np.cos(t))*abs(np.cos(t))**e*w_+o_*np.sign(np.sin(t))*abs(np.sin(t))**e*h_) for t in t_] for l,w_,h_,e in prof]);I=np.arange(len(prof)*N).reshape(-1,N)+n0;X_.append(g_.reshape(-1,3));f_=np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4);F_.append(f_);M_.extend([mt]*len(f_));n0+=len(prof)*N
    ring([(-.002,.001,.001,.6),(0,.034,.013,.6),(.40,.031,.012,.6),(.46,.020,.010,.8),(.495,.004,.004,1),(.50,.0005,.0005,1)],0)
    for l in(.005,.075,.36):ring([(l,.030,.010,.6),(l,.0365,.0155,.6),(l+.016,.0362,.0153,.6),(l+.016,.030,.010,.6)],1)
    ring([(.485,.001,.001,1),(.488,.008,.008,1),(.498,.010,.010,1),(.508,.006,.006,1),(.511,.0005,.0005,1)],1)
    ring([(-.028,.001,.001,1),(-.027,.036,.016,.8),(-.014,.040,.019,.8),(-.003,.036,.016,.8),(-.002,.001,.001,1)],2)
    ring([(-.115,.012,.010,1)]+[(-.115+.088*k/16,.0135+.0022*np.cos(k/16*8*np.pi),.0115+.002*np.cos(k/16*8*np.pi),1) for k in range(17)],3)
    ring([(-.158,.0005,.0005,1),(-.155,.012,.012,1),(-.145,.021,.020,1),(-.134,.0235,.022,1),(-.122,.018,.017,1),(-.114,.010,.010,1)],2)
    X_=np.concatenate(X_);make('Sword',X_,np.concatenate(F_),np.stack([X_[:,0]*5,X_[:,2]*5],1),['leather','bronze','wood','bone'],M_,mask=torso,it=2)
def path_tube(pts,rad,N=12):
    pts=np.asarray(pts,float);T_=np.gradient(pts,axis=0);T_/=np.linalg.norm(T_,axis=1,keepdims=True);n_=np.cross(T_[0],[0,0,1.]);n_=n_ if np.linalg.norm(n_)>.1 else np.cross(T_[0],[1.,0,0]);X_=[]
    for p_,t_,r_ in zip(pts,T_,np.broadcast_to(rad,len(pts))):
        n_=n_-t_*(n_@t_);n_/=np.linalg.norm(n_);b_=np.cross(t_,n_);X_.append([p_+(n_*np.cos(a)+b_*np.sin(a))*r_ for a in np.linspace(0,2*np.pi,N+1)[:-1]])
    X_=np.array(X_);I=np.arange(len(pts)*N).reshape(-1,N);return X_.reshape(-1,3),np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4)
if WHO['torc']: # twisted bronze neck ring, open at the front
    bt=BVHTree.FromPolygons(P.tolist(),tri.tolist());pts=[]
    for t in np.linspace(-np.pi/2+.17,1.5*np.pi-.17,220):
        ct,st=np.cos(t),np.sin(t);fr=max(0,-st);z=WHO['torc']-.030*fr**1.5+.012*max(0,st);h=bt.ray_cast(Vector((ct*.35,st*.35,z)),Vector((-ct,-st,0)));pts.append(np.array([.35-h[3] if h[0] is not None else np.nan,ct,st,z]))
    pts=np.array(pts);ok=~np.isnan(pts[:,0]);print('## torc misses',(~ok).sum());rr=np.interp(np.arange(220),np.where(ok)[0],pts[ok,0]);rr=np.array([np.median(rr[max(0,i-9):i+10]) for i in range(220)])+.0085;pts=np.stack([pts[:,1]*rr,pts[:,2]*rr,pts[:,3]+.0025],1)
    for _ in range(12):pts[1:-1]=.5*pts[1:-1]+.25*(pts[2:]+pts[:-2])
    T_=np.gradient(pts,axis=0);T_/=np.linalg.norm(T_,axis=1,keepdims=True);X_=[];F_=[];n0=0
    for ph0 in(0,2*np.pi/3,4*np.pi/3):
        n_=np.cross(T_,[0,0,1.]);n_/=np.linalg.norm(n_,axis=1,keepdims=True);b_=np.cross(T_,n_);a=np.linspace(0,38,220)*1.0+ph0;x_,f_=path_tube(pts+(n_*np.cos(a)[:,None]+b_*np.sin(a)[:,None])*.0032,.0040,8);X_.append(x_);F_.append(f_+n0);n0+=len(x_)
    for e_ in(0,-1):
        u_=np.linspace(0,np.pi,9)[1:-1];w_=np.linspace(0,2*np.pi,15)[:-1];g_=np.array([[pts[e_]+.0125*np.array([np.sin(a)*np.cos(c),np.sin(a)*np.sin(c),np.cos(a)]) for c in w_] for a in np.r_[.02,u_,np.pi-.02]]);I=np.arange(9*14).reshape(9,14)+n0;X_.append(g_.reshape(-1,3));F_.append(np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4));n0+=126
    x=np.concatenate(X_);make('Torc',x,np.concatenate(F_),np.zeros((len(x),2)),['bronze'],mask=(arms<.05)&(head<.4)&(sp[:,2]>1.36),it=3)
if WHO['braids']: # two plaits from behind the ears, lying on the front of the shoulders
    tq=POSED['Tunic'];d_b,i_b=cKDTree(sp).query(tq);qa=np.concatenate([sp,tq]);na=np.concatenate([sn,sn[i_b]]);tk=cKDTree(qa)
    for s_,sg in(('L',1),('R',-1)):
        kp=np.array([(.044,.066,1.590),(.056,.064,1.556),(.066,.054,1.515),(.077,.030,1.465),(.088,-.025,1.425),(.088,-.085,1.375),(.083,-.120,1.30),(.080,-.130,1.21),(.079,-.125,1.13)]);kp[:,0]*=sg;tt=np.linspace(0,len(kp)-1,150);pts=np.stack([np.interp(tt,np.arange(len(kp)),kp[:,k]) for k in range(3)],1)
        for it_ in range(40):
            pts[1:-1]=.5*pts[1:-1]+.25*(pts[2:]+pts[:-2]);d_,i_=tk.query(pts[25:]);h_=((pts[25:]-qa[i_])*na[i_]).sum(1);pts[25:]+=np.clip(.0165-h_,0,.02)[:,None]*na[i_]*.7
        L_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))];g=np.linspace(0,L_[-1],260);pts=np.stack([np.interp(g,L_,pts[:,k]) for k in range(3)],1);T_=np.gradient(pts,axis=0);T_/=np.linalg.norm(T_,axis=1,keepdims=True);d_,i_=tk.query(pts);N_=na[i_];N_=np.stack([np.convolve(np.pad(N_[:,k],15,mode='edge'),np.ones(31)/31,'valid') for k in range(3)],1);N_-=T_*(N_*T_).sum(1,keepdims=True);N_/=np.linalg.norm(N_,axis=1,keepdims=True);B_=np.cross(T_,N_)
        tap=np.interp(g/g[-1],[0,.12,.8,.93,1],[.55,1,.85,.62,.62]);X_=[];F_=[];U_=[];n0=0
        for k in range(3):
            a=g/.052*2*np.pi/2+k*2*np.pi/3;c_=pts+(B_*np.sin(a)[:,None]*.0095+N_*np.sin(2*a)[:,None]*.0048)*tap[:,None];x_,f_=path_tube(c_,.0080*tap,12);X_.append(x_);F_.append(f_+n0);n0+=len(x_);U_.append(np.stack([np.repeat(g*5,12),np.tile(np.arange(12)/12*.5+k*.3,260)],1))
        e_=pts[-1];q_=np.linspace(0,1,14);x_,f_=path_tube(e_+T_[-1]*(q_*.055)[:,None],.0085*np.array([.9,1.05,1.15,1.2,1.2,1.15,1.1,1.0,.9,.8,.65,.5,.3,.05]),14);X_.append(x_);F_.append(f_+n0);n0+=len(x_);U_.append(np.stack([np.repeat(q_*.28,14),np.tile(np.arange(14)/14*.5,14)],1))
        nF=sum(len(f) for f in F_);x_,f_=path_tube(e_+T_[-1]*np.linspace(-.006,.008,6)[:,None],.0105,14);X_.append(x_);F_.append(f_+n0);U_.append(np.zeros((len(x_),2)))
        make('Braid_'+s_,np.concatenate(X_),np.concatenate(F_),np.concatenate(U_),['hairs','leather'],[0]*nF+[1]*len(f_),mask=(arms<.1),it=25)
log('garments')
# ---- sandals cut from the shape of his own feet
mw=np.array(man.matrix_world);bmw=man.matrix_world
def straps(side):
    sg=1 if side=='L' else -1;full=bmesh.new();full.from_mesh(man.data);full.transform(bmw);mi=[i for i,m in enumerate(man.data.materials) if m.name.endswith('_body')]
    bmesh.ops.delete(full,geom=[f for f in full.faces if f.material_index not in mi or f.calc_center_median().z>.42 or f.calc_center_median().x*sg<0],context='FACES')
    fx=np.array([v.co.x for v in full.verts if v.co.z<.06]);fx=np.median(fx);bmesh.ops.delete(full,geom=[v for v in full.verts if v.co.z<.12 and abs(v.co.x-fx)>.10],context='VERTS') # stray bits near the floor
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
    top=lambda f:.006<f.calc_center_median().z<.15
    for p,hw,ti in((.86*Ln+0,.010,.0),(.60*Ln,.010,.35),(.40*Ln,.009,.75)):
        n=(fw+up*ti).normalized();c=o+fw*p+up*.03;band([(c+n*hw,n),(c-n*hw,-n)],top)
    band([(o+rt*.0085,rt),(o-rt*.0085,-rt)],lambda f:f.normal.z>.15 and (f.calc_center_median()-o).dot(fw)>.10 and f.calc_center_median().z>.02 and (f.calc_center_median()-o).dot(fw)<.88*Ln,.0045)
    band([(o+fw*.045-fw*.0+up*0,fw),(o+up*.06,up)],lambda f:f.calc_center_median().z>.004)
    # sole
    print('## foot width',side,np.ptp(np.array([v.co for v in full.verts if v.co.z<.055])[:,0]).round(3),Ln)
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
if WHO['cloak'] and not WHO['live']:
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
if WHO['shawl'] and WHO['cloak'] and not WHO['live']: # same for the belt
    bo=bpy.data.objects['Belt'];bx=POSED['Belt'];b=bmesh.new();b.from_mesh(bo.data);ds=[]
    for fc in b.faces:
        p=np.mean([bx[v.index] for v in fc.verts],0);dx=np.array([p[0],p[1],0.]);dx/=np.linalg.norm(dx);sd=np.array([-dx[1],dx[0],0.]);cov=True
        for e_ in(dx,dx+.9*sd,dx-.9*sd,dx+np.array([0,0,-.6])):
            e_=e_/np.linalg.norm(e_);h=ti.ray_cast(Vector(p-dx*.035),Vector(e_),.45)
            if h[0] is None or not ins[cF[h[2]]].all():cov=False;break
        if cov:ds.append(fc)
    bmesh.ops.delete(b,geom=ds,context='FACES');b.to_mesh(bo.data);b.free()
# ---- moving version: keep the whole body, but draw covered skin in a little so it can never show through the cloth
if WHO['live']:
    from scipy.spatial import cKDTree as _K
    me_=man.data;sl_=np.zeros(len(me_.vertices),bool)
    for p_ in me_.polygons:
        if man.data.materials[p_.material_index].name.startswith('m021'):sl_[list(p_.vertices)]=True
    tw_=wt[:,[j for j,bn in enumerate(bones) if any(q_ in bn for q_ in('Spine','Pelvis','Thigh','Clavicle'))]].sum(1);z_=P[:,2];lo_,hi_=WHO['skin'];k_=np.clip((z_-(lo_-.06))/.08,0,1)*np.clip((hi_+.03-z_)/.05,0,1)*np.clip((tw_-.45)/.4,0,1)*sl_
    co_=np.array([v.co for v in me_.vertices]);nn_=np.array([v.normal for v in me_.vertices]);_,iv_=np.unique(np.round(co_,4),axis=0,return_inverse=True);iv_=iv_.ravel();ac_=np.zeros((iv_.max()+1,3));np.add.at(ac_,iv_,nn_);nn_=ac_[iv_];nn_/=np.linalg.norm(nn_,axis=1,keepdims=True)+1e-9
    sc_=1/np.linalg.norm(np.array(man.matrix_world)[:3,0]);mv_=-nn_*(k_*.013*sc_)[:,None]
    for kb_ in(me_.shape_keys.key_blocks if me_.shape_keys else [me_]):
        dd_=kb_.data if me_.shape_keys else me_.vertices;q_=np.empty(len(dd_)*3);dd_.foreach_get('co',q_);dd_.foreach_set('co',(q_.reshape(-1,3)+mv_).ravel())
    me_.vertices.foreach_set('co',(co_+mv_).ravel());print('## covered skin drawn in:',int((k_>.5).sum()),'points')
# ---- remove skin that is always covered
b=bmesh.new();b.from_mesh(man.data);tw=lambda i,k:sum(wt[i,j] for j,bn in enumerate(bones) if any(q_ in bn for q_ in k));ds=[]
for fc in b.faces:
    if not man.data.materials[fc.material_index].name.startswith('m021'):continue
    z=np.mean([P[v.index][2] for v in fc.verts]);c=np.mean([tw(v.index,('Spine','Pelvis','Thigh','Clavicle')) for v in fc.verts])
    lu=b.loops.layers.uv.active;uu_=sum(l[lu].uv.x for l in fc.loops)/len(fc.loops);vv_=1-sum(l[lu].uv.y for l in fc.loops)/len(fc.loops);suit=WHO['body']=='Sports_Female_01' and man.data.materials[fc.material_index].name.startswith('m021_body') and .27<uu_<.73 and vv_>.755 # swimsuit of the base body
    if WHO['live']:continue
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
