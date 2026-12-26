import numpy as np,pickle,time,sys
sys.path.insert(0,'.')
from who import W as WHO
from numba import njit
from scipy.spatial import cKDTree
A=pickle.load(open('A.pkl','rb'));T0=time.time();log=lambda *a:print('##',round(time.time()-T0,1),*a,flush=True)
tri=A['tri'];rng=np.random.default_rng(1)
def sampler(P,tri,den):
    a=np.linalg.norm(np.cross(P[tri[:,1]]-P[tri[:,0]],P[tri[:,2]]-P[tri[:,0]]),axis=1)/2;n=np.ceil(a*den).astype(int);f=np.repeat(np.arange(len(tri)),n);r=rng.random((len(f),2));s=np.sqrt(r[:,0]);return f,np.stack([1-s,s*(1-r[:,1]),s*r[:,1]],1)
def surf(P,tri,f,b):
    N=np.zeros_like(P);fn=np.cross(P[tri[:,1]]-P[tri[:,0]],P[tri[:,2]]-P[tri[:,0]])
    for k in range(3):np.add.at(N,tri[:,k],fn)
    # weld duplicate vertices so normals are smooth across seams
    key=np.round(P,4);_,inv=np.unique(key,axis=0,return_inverse=True);inv=inv.ravel();M=np.zeros((inv.max()+1,3));np.add.at(M,inv,N);N=M[inv];N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
    q=(P[tri[f]]*b[:,:,None]).sum(1);n=(N[tri[f]]*b[:,:,None]).sum(1);return q,n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
@njit(cache=True,fastmath=True)
def solve(x,p,im,C,L,K,cq,cn,cd,thick,fr,its,sp,sm,smk):
    n=len(x)
    for it in range(its):
        for c in range(len(C)):
            i=C[c,0];j=C[c,1];wi=im[i];wj=im[j];w=wi+wj
            if w==0:continue
            dx=x[i,0]-x[j,0];dy=x[i,1]-x[j,1];dz=x[i,2]-x[j,2];d=(dx*dx+dy*dy+dz*dz)**.5+1e-9;s=K[c]*(d-L[c])/d/w
            x[i,0]-=s*wi*dx;x[i,1]-=s*wi*dy;x[i,2]-=s*wi*dz;x[j,0]+=s*wj*dx;x[j,1]+=s*wj*dy;x[j,2]+=s*wj*dz
        for c in range(len(sp)):
            i=sp[c,0];j=sp[c,1];dx=x[i,0]-x[j,0];dy=x[i,1]-x[j,1];dz=x[i,2]-x[j,2];d=(dx*dx+dy*dy+dz*dz)**.5+1e-9
            if d<sm:
                s=.3*(sm-d)/d;x[i,0]+=s*dx;x[i,1]+=s*dy;x[i,2]+=s*dz;x[j,0]-=s*dx;x[j,1]-=s*dy;x[j,2]-=s*dz
        for i in range(n):
            if im[i]==0:continue
            h=(x[i,0]-cq[i,0])*cn[i,0]+(x[i,1]-cq[i,1])*cn[i,1]+(x[i,2]-cq[i,2])*cn[i,2]
            if h<thick and cd[i]<.09:
                e=thick-h;x[i,0]+=e*cn[i,0];x[i,1]+=e*cn[i,1];x[i,2]+=e*cn[i,2]
                vx=x[i,0]-p[i,0];vy=x[i,1]-p[i,1];vz=x[i,2]-p[i,2];vn=vx*cn[i,0]+vy*cn[i,1]+vz*cn[i,2]
                x[i,0]-=fr*(vx-vn*cn[i,0]);x[i,1]-=fr*(vy-vn*cn[i,1]);x[i,2]-=fr*(vz-vn*cn[i,2])
def run(X,C,L,K,frames,coll,thick,g=lambda f:9.8,upd=None,sub=8,its=8,fr=.25,damp=.985,selfd=0,im=None,hold=None):
    x=X.copy();v=np.zeros_like(x);im=np.ones(len(x)) if im is None else im;o=rng.permutation(len(C));C,L0,K=C[o],L[o],K[o];dt=1/30/sub;sp=np.zeros((0,2),np.int64);topo=None
    for f in range(frames):
        q0,n0,q1,n1=coll(f);
        if selfd and f%2==0:
            P=cKDTree(x).query_pairs(selfd,output_type='ndarray').astype(np.int64)
            sp=P[np.linalg.norm(X[P[:,0]]-X[P[:,1]],axis=1)>selfd*2.2] if len(P) else np.zeros((0,2),np.int64)
        L=L0 if upd is None else upd(f,L0,o)
        for s in range(sub):
            t=(s+1)/sub;q=q0+(q1-q0)*t;n=n0+(n1-n0)*t
            if s%4==0:
                tr=cKDTree(q);d,i=tr.query(x,k=1,workers=4)
            p=x.copy();v[:,2]-=g(f)*dt*im;v*=damp;sp_=np.linalg.norm(v,axis=1,keepdims=True);v*=np.minimum(1,2.5/(sp_+1e-9));x=x+v*dt
            solve(x,p,im,C,L,K,q[i],n[i],d,thick,fr,its,sp,selfd,0)
            if hold is not None and f>=hold[2]:
                k_=hold[0];x[k_,2]+=.12*(hold[1]-x[k_,2])
            v=(x-p)/dt
        if f%20==19:log(f+1,'z',x[:,2].min().round(2),x[:,2].max().round(2),'x',x[:,0].min().round(2),x[:,0].max().round(2),'speed',np.linalg.norm(v,axis=1).mean().round(3),'stretch',(np.linalg.norm(x[C[:,0]]-x[C[:,1]],axis=1)/np.maximum(L,1e-3))[K>.8].mean().round(3))
    return x
def springs(I,X,wrap=False,bend=.08,shear=.35):
    R,Cc=I.shape;cs=[];ks=[]
    def add(a,b,k):
        a=a.ravel();b=b.ravel();m=(a>=0)&(b>=0)&(a!=b);cs.append(np.stack([a[m],b[m]],1));ks.append(np.full(m.sum(),k))
    add(I[1:],I[:-1],1.);add(I[:,1:],I[:,:-1],1.);add(I[1:,1:],I[:-1,:-1],shear);add(I[1:,:-1],I[:-1,1:],shear);add(I[2:],I[:-2],bend);add(I[:,2:],I[:,:-2],bend)
    return np.concatenate(cs),np.concatenate(ks)
FR=A['fr'];sf,sb=sampler(FR[0],tri,60000);BS=[surf(P,tri,sf,sb) for P in FR];log('body samples',len(sf))
which=sys.argv[1]
if which=='tunic':
    patches=lambda s,px,pz:np.any([(np.abs(px-a)<w)&(np.abs(pz-b)<h)&(s==t) for t,a,b,w,h in((0,-.13,.76,.036,.045),(0,.17,.24,.03,.036),(1,.08,.62,.045,.05),(1,-.14,.22,.035,.03))],0)
    ST=float(sys.argv[2]);Q=WHO['tunic'];HW=Q['hw'];TOP=Q['top'];LEN=Q['len'];nx=int(2*HW/ST);nz=int(LEN/ST);xs=np.linspace(-HW,HW,nx+1);zs=TOP-np.linspace(0,LEN,nz+1);sz=(nx+1)*(nz+1)
    I=[np.arange(sz).reshape(nz+1,nx+1)+s*sz for s in(0,1)];X=np.zeros((2*sz,3));gx,gz=np.meshgrid(xs,zs)
    for s,y in((0,-.2),(1,.16)):X[I[s].ravel()]=np.stack([gx.ravel(),np.full(sz,y),gz.ravel()],1)
    Xr=X.copy();cs=[springs(i,X) for i in I];C=np.concatenate([c[0] for c in cs]);K=np.concatenate([c[1] for c in cs]);L=np.linalg.norm(X[C[:,0]]-X[C[:,1]],axis=1)
    top=[(I[0][0,i],I[1][0,i]) for i,x in enumerate(xs) if abs(x)>Q['neck']];side=[(I[0][j,i],I[1][j,i]) for j,z in enumerate(zs) for i in(0,nx) if TOP-z>Q['arm']];W=np.array(top+side)
    ns=len(C);C=np.concatenate([C,W]);K=np.concatenate([K,np.full(len(W),.9)]);L=np.concatenate([L,np.linalg.norm(X[W[:,0]]-X[W[:,1]],axis=1)])
    BZ=WHO['belt'];row=np.round((TOP-X[:,2])/ (LEN/nz)).astype(int);hor=(np.arange(len(C))<ns)&(row[C[:,0]]==row[C[:,1]])&(np.abs(X[C[:,0],2]-BZ)<.020);jit=1+.0*L
    def upd(f,L0,o):
        l=L0.copy();sw=(o>=ns);l[sw]*=max(0,1-f/14)**1.3;h=hor[o];l[h]*=1-Q['gather']*np.clip((f-45)/25,0,1);return l
    def coll(f):
        i=np.clip((f-18)/28*16,0,16);j=np.clip((f-17)/28*16,0,16);g=lambda t:(lambda a,u:tuple(BS[a][k]*(1-u)+BS[min(a+1,16)][k]*u for k in(0,1)))(int(t),t-int(t));return g(i)+g(j)
    X[:,1]+=.004*np.sin(X[:,0]*61)*np.cos(X[:,2]*9)
    x=run(X,C,L,K,int(sys.argv[3]),coll,.007,g=lambda f:0 if f<12 else 9.8,upd=upd,selfd=ST*.75,fr=.18,hold=(np.where(np.abs(X[:,2]-BZ)<.020)[0],BZ+.005,42));band_=np.abs(X[:,2]-BZ)<.02;log('gather height',x[band_,2].mean().round(3),x[band_,2].std().round(3))
    for a,b in W:x[a]=x[b]=(x[a]+x[b])/2
    F=[];mat=[]
    for s in(0,1):
        i=I[s];q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4);F.append(q[:,::-1] if s==0 else q);cx=np.abs((xs[1:]+xs[:-1])/2);rz=np.repeat((np.arange(nz)+.5)*LEN/nz,nx);mat.append(np.tile((cx>.088)&(cx<.122),nz) if Q['stripe']=='clavi' else patches(s,np.tile((xs[1:]+xs[:-1])/2,nz),rz) if Q['stripe']=='patch' else np.zeros(nx*nz,bool) if Q['stripe']=='none' else (rz>LEN-.085)&(rz<LEN-.03))
    pickle.dump(dict(x=x,F=np.concatenate(F),mat=np.concatenate(mat),uv=Xr[:,[0,2]]+np.where(np.arange(len(x))[:,None]>=sz,[1.0,0],[0,0]),W=W),open('tunic.pkl','wb'))
else:
    from scipy.spatial import ConvexHull
    from scipy.ndimage import gaussian_filter
    t=pickle.load(open('tunic.pkl','rb'));x=t['x'];q,n=BS[16];OUT=None;kb=np.ones(len(q),bool);kx=np.ones(len(x),bool)
    if WHO['pose']: # a moving right arm stays outside the cloak: it does not widen the drape, but the cloth still slides around it
        ra=[i for i,g in enumerate(A['gn']) if any(k in g for k in('R UpperArm','R Forearm','R Hand','R Finger'))];aw=(A['wt'][:,ra].sum(1)[tri[sf]]*sb).sum(1);kb=aw<.5;kx=kb[cKDTree(q).query(x)[1]]|(x[:,0]>-.17);OUT=(np.concatenate([q[~kb],x[~kx]]),)
    pts=np.concatenate([q[kb&(q[:,2]<WHO['necktop']+.015)],x[kx]]);ctr=np.array([0,.012])
    TH=np.linspace(0,2*np.pi,181)[:-1];ZZ=np.arange(WHO['necktop'],.3,-.01);R=np.zeros((len(ZZ),180));dirs=np.stack([np.cos(TH),np.sin(TH)],1)
    for k,z in enumerate(ZZ):
        p=pts[np.abs(pts[:,2]-z)<.012][:,:2]-ctr;h=ConvexHull(p);eq=h.equations  # radius where each ray leaves the hull
        den=dirs@eq[:,:2].T;R[k]=np.where(den>1e-6,-eq[:,2]/np.maximum(den,1e-6),1e9).min(1)
    R=np.maximum.accumulate(R,0);R=gaussian_filter(R,(1.5,2),mode=('nearest','wrap'))
    G=np.stack([ctr[0]+R*dirs[:,0],ctr[1]+R*dirs[:,1],np.repeat(ZZ[:,None],180,1)],-1)
    up=np.gradient(G,axis=0);ar=np.gradient(np.concatenate([G[:,-2:],G,G[:,:2]],1),axis=1)[:,2:-2];Nn=np.cross(up,ar);Nn/=np.linalg.norm(Nn,axis=2,keepdims=True);sg=np.sign((Nn[...,:2]*dirs).sum(-1).mean());Nn*=sg;GG,NN=G.reshape(-1,3),Nn.reshape(-1,3)
    if OUT is not None:
        o=q[~kb];on=n[~kb];th_=np.arctan2(o[:,1]-ctr[1],o[:,0]-ctr[0])%(2*np.pi);kz=np.clip(np.round((ZZ[0]-o[:,2])/.01).astype(int),0,len(ZZ)-1);far=np.linalg.norm(o[:,:2]-ctr,axis=1)>R[kz,np.round(th_/(2*np.pi)*180).astype(int)%180]+.012
        GG=np.concatenate([GG,o[far]+on[far]*.010]);NN=np.concatenate([NN,on[far]]);log('arm points outside the cloak',far.sum())
    coll=lambda f:(GG,NN)*2
    ST=float(sys.argv[2]);NA=int(2.3/ST);NR=int(1.12*WHO['cloaklen']/ST);u=np.linspace(0,1,NA+1);th=np.pi+.2+u*(2*np.pi-.3)
    ln=np.interp(u,[0,.10,.25,.42,.55,.72,.9,1],[.20,.26,.36,.62,.88,1.08,1.10,1.02])*WHO['cloaklen'];SH=WHO['shawl']
    if SH:NA=int(1.75/ST);NR=int(.78/ST);u=np.linspace(0,1,NA+1);th=-np.pi/2+.50+u*(2*np.pi-.94);ln=np.interp(u,[0,.10,.25,.5,.75,.90,1],[.80,.70,.50,.62,.50,.66,.72])
    X=np.zeros((NR+1,NA+1,3));AR=np.zeros((NR+1,NA+1))
    for i in range(NA+1):
        c=np.interp(th[i]%(2*np.pi),np.append(TH,2*np.pi),np.arange(181))%180;lo=int(c)%180;w=c-int(c);P=G[:,lo]*(1-w)+G[:,(lo+1)%180]*w;P=P+(Nn[:,lo]*(.014))
        A_=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]);a0=.012 if not SH else .016;a_=np.linspace(a0,a0+ln[i],NR+1);AR[:,i]=a_
        for k in range(3):X[:,i,k]=np.interp(a_,A_,P[:,k])
    rip=.034*np.clip((AR-.16)/.6,0,1)*(np.sin(u*2*np.pi*9+1.1*np.sin(u*8))+.35*np.sin(u*2*np.pi*14+1));X[...,0]+=rip*np.cos(th);X[...,1]+=rip*np.sin(th);flat=X.reshape(-1,3)
    I=np.arange(len(flat)).reshape(NR+1,NA+1);C,K=springs(I,flat,bend=.3);E_=np.concatenate([np.stack([I[4:].ravel(),I[:-4].ravel()],1),np.stack([I[:,4:].ravel(),I[:,:-4].ravel()],1)]);C=np.concatenate([C,E_]);K=np.concatenate([K,np.full(len(E_),.15)]);L=np.linalg.norm(flat[C[:,0]]-flat[C[:,1]],axis=1);nr=L.copy()
    arc=AR.ravel();rowi=np.repeat(np.arange(NR+1),NA+1);same=rowi[C[:,0]]==rowi[C[:,1]];L=L*np.where(same,1+.20*np.clip((arc[C[:,0]]-.2)/.7,0,1),1)
    nb=max(2,int(.05/(ln[0]/NR)));j0=int(.055/(ln[0]/NR));j1=[int(np.argmin(np.abs(AR[:,-1]-AR[j,0]))) for j in range(j0,j0+nb)];W=np.array([(I[j,0],I[k,-1]) for j,k in zip(range(j0,j0+nb),j1)])
    C=np.concatenate([C,W]);K=np.concatenate([K,np.full(len(W),.9)]);d0=np.linalg.norm(flat[W[:,0]]-flat[W[:,1]],axis=1);L=np.concatenate([L,d0]);ns=len(C)-len(W)
    im=np.ones(len(flat))
    if SH:C=C[:ns];K=K[:ns];L=L[:ns];pin=np.where(np.abs(u-.5)<.30)[0];im[pin]=0;im[pin+NA+1]=0
    def upd(f,L0,o):
        l=L0.copy();l[o>=ns]*=max(0,1-f/12);return l
    x=run(flat,C,L,K,int(sys.argv[3]),coll,.011,upd=upd,selfd=ST*.7,fr=.3,damp=.95,im=im)
    g_=x.reshape(NR+1,NA+1,3)
    for _ in range(4):
        g2=g_.copy();g2[1:-1]=.5*g_[1:-1]+.25*(g_[2:]+g_[:-2]);g3=g2.copy();g3[:,1:-1]=.5*g2[:,1:-1]+.25*(g2[:,2:]+g2[:,:-2]);g_=g3
    x=g_.reshape(-1,3)
    br=(x[W[:,0]]+x[W[:,1]]).mean(0)/2;log('brooch',br)
    pickle.dump(dict(x=x,F=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4),uv=np.stack([np.tile(u*2.2,NR+1),arc],1),W=W,brooch=br),open('cloak.pkl','wb'))
log('done',len(x))
