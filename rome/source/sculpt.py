import bpy,numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
def sculpt(man,mat,k=1.0):
    me=man.data;ul=me.uv_layers.active.data;mi=[i for i,m in enumerate(me.materials) if m.name.startswith(mat)];mw=np.array(man.matrix_world);V=np.array([v.co for v in me.vertices])@mw[:3,:3].T+mw[:3,3];uv=np.full((len(V),2),9.)
    for p in me.polygons:
        if p.material_index in mi:
            for l in p.loop_indices:uv[me.loops[l].vertex_index]=ul[l].uv
    at=lambda x,y:V[np.argmin(((uv-np.array([(500+x*1050/800)/2048,1-(350+y*950/720)/2048]))**2).sum(1))]
    D=np.zeros_like(V);on=uv[:,0]<5
    def push(x,y,r,d,sym=True):
        for sx in((x,796-x) if sym else (x,)):
            c=at(sx,y);s=np.sign(c[0]) if sym else 1;w=np.exp(-((V-c)**2).sum(1)/(2*(r/2)**2))*on;D[:]+=w[:,None]*np.array([d[0]*s,d[1],d[2]])*k/1000
    push(225,455,42,(2.0,-1.5,-5.0));push(250,420,30,(1.5,-1.5,-2.5)) # jowls
    push(190,300,44,(-2.8,1.8,-2.5));push(140,90,48,(-3.0,1.0,0)) # hollow cheeks and temples
    push(287,205,20,(0,-1.6,-1.4));push(300,120,30,(0,-.6,-2.6)) # eye bags, lower brows
    push(300,300,18,(0,1.6,0));push(262,330,26,(1,-2.2,-2)) # cheek fold
    push(398,298,20,(0,-.8,-2.6),False);push(398,350,20,(0,1.5,0),False);push(398,380,20,(0,1.2,.6),False);push(398,560,46,(0,-4.5,-3.5),False) # nose tip, thinner lips, loose neck
    L=D@np.linalg.inv(mw[:3,:3]).T
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks:
            a=np.empty(len(V)*3);kb.data.foreach_get('co',a);kb.data.foreach_set('co',(a.reshape(-1,3)+L).ravel())
    a=np.empty(len(V)*3);me.vertices.foreach_get('co',a);me.vertices.foreach_set('co',(a.reshape(-1,3)+L).ravel());me.update()
