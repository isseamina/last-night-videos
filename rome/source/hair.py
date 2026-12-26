# Grows real hair strands out of the scalp. Hair goes wherever the head texture shows hair, thinning at the edge.
import bpy,numpy as np,os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageFilter
def grow(man,arm,tex,name='Hair',headmat='m009_head',n=15000,seed=4,length=lambda p,c:.03,comb=None,dark=(.10,.24),zmin=1.60,width=.0011,seg=3,lift=.35,keep=None,wild=.25,mat='hairs',root=.45,rough=.22,gray=None):
    rng=np.random.default_rng(seed);me=man.data;me.calc_loop_triangles();mw=np.array(man.matrix_world);V=np.array([v.co for v in me.vertices])@mw[:3,:3].T+mw[:3,3]
    im=Image.open(tex).convert('L').filter(ImageFilter.GaussianBlur(9));L=np.asarray(im).astype(float)/255;H,W=L.shape
    mi=[i for i,m in enumerate(me.materials) if m.name.startswith(headmat)];T=[t for t in me.loop_triangles if t.material_index in mi];tv=np.array([t.vertices[:] for t in T]);uv=me.uv_layers.active.data;tu=np.array([[uv[l].uv[:] for l in t.loops] for t in T])
    a=np.linalg.norm(np.cross(V[tv[:,1]]-V[tv[:,0]],V[tv[:,2]]-V[tv[:,0]]),axis=1);a*=V[tv].mean(1)[:,2]>zmin-.02;f=rng.choice(len(tv),n*6,p=a/a.sum());r=rng.random((n*6,2));s=np.sqrt(r[:,0]);b=np.stack([1-s,s*(1-r[:,1]),s*r[:,1]],1)
    P=(V[tv[f]]*b[...,None]).sum(1);U=(tu[f]*b[...,None]).sum(1);l=L[np.clip(((1-U[:,1])*H).astype(int),0,H-1),np.clip((U[:,0]*W).astype(int),0,W-1)]
    pr=np.clip((dark[1]-l)/(dark[1]-dark[0]),0,1)**1.3*(P[:,2]>zmin)
    if keep is not None:pr=pr*keep(P)
    k=np.where(rng.random(len(P))<pr)[0][:n];P=P[k];k=len(P);tree=BVHTree.FromPolygons(V.tolist(),tv.tolist());c=np.array([0,V[tv].reshape(-1,3)[:,1].mean(),P[:,2].mean()])
    x=P.copy();rows=[];nrm=[];ln=np.array([length(p,c) for p in P])*rng.uniform(.75,1.15,k);jit=rng.normal(size=(k,3))*wild
    for j in range(seg+1):
        N=np.zeros_like(x);Q=np.zeros_like(x)
        for i,p in enumerate(x):
            q,nn,_,_=tree.find_nearest(Vector(p));nn=np.array(nn);N[i]=nn if nn@(p-c)>0 else -nn;Q[i]=q
        h=((x-Q)*N).sum(1);low=h<.0008*(j>0)+.0012*j;x=np.where(low[:,None],Q+N*(.0012*j+.0003),x)
        rows.append(x.copy());nrm.append(N)
        if j==seg:break
        d=comb(x,c)+jit;d-=N*(d*N).sum(1,keepdims=True);d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;d+=N*lift*(1-j/seg);d/=np.linalg.norm(d,axis=1,keepdims=True);x=x+d*(ln/seg)[:,None]
    return ribbons(arm,np.stack(rows,1),np.stack(nrm,1),rng,width,seg,name,mat,root,rough,None if gray is None else gray(P))
def ribbons(arm,R,Nn,rng,width,seg,name,mat,root=.45,rough=.22,gray=None):
    k=len(R);D=np.gradient(R,axis=1);S=np.cross(D,Nn);S/=np.linalg.norm(S,axis=2,keepdims=True)+1e-9;tw=rng.uniform(-.7,.7,k)[:,None,None];S=S*np.cos(tw)+Nn*np.sin(tw)
    w=width*np.array([.8]+[1]*(seg-1)+[.12])[None,:,None]*rng.uniform(.6,1.4,k)[:,None,None];X=np.stack([R-S*w/2,R+S*w/2],2).reshape(-1,3);idx=np.arange(len(X)).reshape(k,seg+1,2);F=np.stack([idx[:,:-1,0],idx[:,:-1,1],idx[:,1:,1],idx[:,1:,0]],-1).reshape(-1,4)
    u=rng.random(k);u=u if gray is None else np.where(rng.random(k)<gray,u*.28+.01,.32+u*.67);u=np.repeat(u,(seg+1)*2);v=np.tile(np.repeat(np.linspace(0,1,seg+1),2),k);awi=np.linalg.inv(np.array(arm.matrix_world))
    m=bpy.data.meshes.new(name);m.from_pydata((X@awi[:3,:3].T+awi[:3,3]).tolist(),[],F.tolist());ul=m.uv_layers.new(name='UVMap');li=np.array([q.vertex_index for q in m.loops]);ul.data.foreach_set('uv',np.stack([u[li],v[li]],1).ravel());m.polygons.foreach_set('use_smooth',[True]*len(F))
    Ns=np.repeat(Nn[:,:,None],2,2).reshape(-1,3)@np.linalg.inv(awi[:3,:3]).T@np.eye(3);Ns=Nn.repeat(2,1).reshape(-1,3)@awi[:3,:3].T;Ns+=np.repeat(rng.normal(size=(k,3))*rough,(seg+1)*2,0)@awi[:3,:3].T*np.linalg.norm(Ns,axis=1).mean();Ns/=np.linalg.norm(Ns,axis=1,keepdims=True);m.normals_split_custom_set_from_vertices(Ns.tolist())
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);o.parent=arm;o.modifiers.new('arm','ARMATURE').object=arm;g=o.vertex_groups.new(name='Bip01 Head');g.add(list(range(len(X))),1,'REPLACE');m.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    ao=np.ones((len(X),4));ao[:,:3]=(root+(1-root)*v)[:,None];cl=m.color_attributes.new('AO','FLOAT_COLOR','POINT');cl.data.foreach_set('color',ao.ravel());print('## hair strands',k,'faces',len(F));return o
def bun(arm,c,R,n=5200,seed=6,name='Bun',width=.0007,seg=8,mat='hairs'):
    rng=np.random.default_rng(seed);ax=np.array([0,.80,.60]);e1=np.array([1.,0,0]);e2=np.cross(ax,e1);t0=rng.uniform(0,2*np.pi,n);h=rng.uniform(-.95,.98,n);ln=rng.uniform(.9,1.9,n);dp=np.abs(rng.normal(size=n))*.0016-.002;tl=rng.normal(size=n)*.10+.16;rows=[];nr=[]
    for j in range(seg+1):
        t=t0+ln*j/seg;hh=np.clip(h+tl*(j/seg-.5),-.98,.985);r=np.sqrt(1-hh**2);groove=1+.05*np.sin(hh*8+t*1.0);d=(np.cos(t)*r)[:,None]*e1+(np.sin(t)*r)[:,None]*e2;p=(d*R[0]+hh[:,None]*ax*R[1])*groove[:,None];nn=d/R[0]+hh[:,None]*ax/R[1];nn/=np.linalg.norm(nn,axis=1,keepdims=True);rows.append(c+p+nn*dp[:,None]);nr.append(nn)
    return ribbons(arm,np.stack(rows,1),np.stack(nr,1),rng,width,seg,name,mat,.8,.12)
def palette(out,cols,seed=1,split=None):
    rng=np.random.default_rng(seed);a=np.zeros((64,256,3));cs=np.array([c for c,_ in cols]);p=np.array([w for _,w in cols],float);p/=p.sum()
    for i in range(256):a[:,i]=cs[rng.choice(len(cs),p=p)]*rng.uniform(.8,1.2)*np.linspace(1.15,.85,64)[:,None]
    if split is not None:a[:,:77]=np.array(split)*rng.uniform(.8,1.2,77)[None,:,None]
    Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).resize((512,64),0).save(out)
def drop(man,mat):
    import bmesh
    b=bmesh.new();b.from_mesh(man.data);bmesh.ops.delete(b,geom=[f for f in b.faces if mat in man.data.materials[f.material_index].name],context='FACES');b.to_mesh(man.data);b.free()
if __name__=='__main__':
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2.blend'));man=bpy.data.objects['Cassius'];arm=bpy.data.objects['Rig'];drop(man,'opacity')
    rg=np.random.default_rng(8);wv=rg.uniform(0,6.28,4)
    st=lambda a,b,t:np.clip((t-a)/(b-a),0,1)
    def length(p,c):return .008+.018*st(1.70,1.765,p[2])-.006*st(-.06,-.10,p[1])*(p[2]>1.7)
    def comb(x,c): # forward on top, down at the sides and back
        t=st(1.69,1.76,x[:,2])[:,None];ang=.35*np.sin(x[:,0]*40)[:,None];return t*np.concatenate([np.sign(x[:,:1])*.18+ang*.5,-np.ones((len(x),1)),-.1*np.ones((len(x),1))],1)+(1-t)*np.array([0,-.35,-1.])
    edge=lambda P:rg.random(len(P))<np.clip((P[:,2]-(1.715+.006*np.sin(P[:,0]*70+wv[0])+.004*np.sin(P[:,0]*160+wv[1])))/.012,.0,1)+(P[:,1]>-.045)+(np.abs(P[:,0])>.062) # uneven hairline
    ears=lambda P:~((np.abs(P[:,0])>.066)&(P[:,2]<1.668)&(P[:,1]<.075))
    face=lambda P:edge(P)&ears(P)&~((P[:,1]<-.035)&(P[:,2]<1.715)&(np.abs(P[:,0])<.066)) # never on eyes, lips or brows
    grow(man,arm,'tx/head.jpg',n=26000,length=length,comb=comb,width=.00062,seg=2,wild=.17,lift=.26,dark=(.12,.36),root=.6,rough=.15,gray=lambda P:.10+.55*np.clip((1.735-P[:,2])/.05,0,1)*np.clip((np.abs(P[:,0])-.045)/.02,0,1),keep=face);palette('tx/hairs.png',[((.17,.125,.092),6),((.235,.18,.135),3),((.29,.23,.18),1)],split=(.56,.53,.49))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('s2.blend'))
