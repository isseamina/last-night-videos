import bpy,numpy as np,bmesh,pickle,sys
sys.path.insert(0,'.')
from who import W as WHO
from mathutils import Vector,Matrix,Quaternion
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.fps=30
def load(f):
    s=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=f);return [o for o in bpy.data.objects if o not in s]
pick=lambda L,t:[o for o in L if o.type==t][0]
S=load(f"rbx/{WHO['body']}_facial.fbx");H=load(f"rbx/{WHO['head']}_facial.fbx")
b0,ba=pick(S,'MESH'),pick(S,'ARMATURE');man,arm=pick(H,'MESH'),pick(H,'ARMATURE');b0.shape_key_clear()
if WHO['sculpt']:
    import sculpt;sculpt.sculpt(man,WHO['headcode']+'_head')
if WHO['dropback']: # remove a ponytail: loose pieces that sit behind the head
    b=bmesh.new();b.from_mesh(man.data);seen=set();kill=[]
    for f0 in b.faces:
        if f0 in seen or man.data.materials[f0.material_index].name.endswith('body'):continue
        st=[f0];part=[];seen.add(f0)
        while st:
            f=st.pop();part.append(f)
            for v in f.verts:
                for g in v.link_faces:
                    if g not in seen and g.material_index==f0.material_index:seen.add(g);st.append(g)
        c=sum(((man.matrix_world@f.calc_center_median()) for f in part),Vector())/len(part);print('## part',man.data.materials[f0.material_index].name,len(part),tuple(round(x,3) for x in c))
        if c.y>.05 and len(part)<900 or (len(part)==48 and c.z<1.42) or 'opacity' in man.data.materials[f0.material_index].name:kill+=part
    ul=b.loops.layers.uv.active;ks=set(kill) # the part of a ponytail that is welded to the head: found by where it sits on the texture
    for f in b.faces:
        if f not in ks and man.data.materials[f.material_index].name.endswith('head'):
            v=1-sum(l[ul].uv.y for l in f.loops)/len(f.loops);c=man.matrix_world@f.calc_center_median()
            if v>.58 and c.y>.075:kill.append(f)
    print('## ponytail faces',len(kill));bmesh.ops.delete(b,geom=kill,context='FACES');b.to_mesh(man.data);b.free()
for o,c,k in((b0,WHO['bodycode'],'m021'),(man,WHO['headcode'],'m009')):
    for m in o.data.materials:
        if m.name.startswith(c+'_'):m.name=m.name.split('.')[0].replace(c+'_',k+'_')
def cut(o,keep):
    b=bmesh.new();b.from_mesh(o.data);W=o.matrix_world
    bmesh.ops.delete(b,geom=[f for f in b.faces if not keep(o.data.materials[f.material_index].name,W@f.calc_center_median())],context='FACES');b.to_mesh(o.data);b.free()
cut(b0,lambda n,c:not n.endswith('head') or c.z<WHO['cut']);cut(man,lambda n,c:not n.endswith('body'))
bpy.ops.object.select_all(action='DESELECT');b0.select_set(True);man.select_set(True);bpy.context.view_layer.objects.active=man;bpy.ops.object.join();bpy.data.objects.remove(ba)
man.name='Cassius';arm.name='Rig'
if WHO['neck']: # open collar: grow the neck down from the edge of the head piece, in its own skin, so there is no seam
    me=man.data;mw_=man.matrix_world;iw_=mw_.inverted().to_3x3();b=bmesh.new();b.from_mesh(me);ul=b.loops.layers.uv.active;isn=lambda f:me.materials[f.material_index].name.startswith('m009_head')
    be=[e for e in b.edges if len([f for f in e.link_faces if isn(f)])==1 and max((mw_@v.co).z for v in e.verts)<1.60];left=set(be);comps=[]
    while left:
        st=[left.pop()];c=list(st)
        while st:
            for v in st.pop().verts:
                for e in v.link_edges:
                    if e in left:left.discard(e);st.append(e);c.append(e)
        comps.append(c)
    wd=lambda c:max((mw_@v.co).x for e in c for v in e.verts)-min((mw_@v.co).x for e in c for v in e.verts);ring=max(comps,key=wd);print('## neck edge',len(ring),'width',round(wd(ring),3),[len(c) for c in comps])
    b.faces.ensure_lookup_table();mi=[f.material_index for f in ring[0].link_faces if isn(f)][0];shp=list(b.verts.layers.shape.values());org={v:(mw_@v.co).copy() for e in ring for v in e.verts};N_=7;Lv=[{v:v for v in org}];dl=b.verts.layers.deform.active
    for k in range(1,N_+1):
        t=k/N_;m_={}
        for v,p in org.items():
            back=min(1,max(0,(p.y+.02)/.07));zt=p.z+(1.385-p.z)*t;e_=t**1.8;q=Vector((p.x*(1+.42*e_),p.y+(.030*back-.012*(1-back))*e_+.25*p.y*e_,zt));w=b.verts.new(v.co+iw_@(q-p));dv=iw_@(q-p)
            for l_ in shp:w[l_]=v[l_]+dv
            for g_,x_ in v[dl].items():w[dl][g_]=x_
            m_[v]=w
        Lv.append(m_)
    np.save('ring.npy',np.array([[*l[ul].uv] for e in ring for f in e.link_faces if isn(f) for l in f.loops if l.vert in e.verts and f.calc_center_median()]))
    for e in ring:
        f0=[f for f in e.link_faces if isn(f)][0];uv={l.vert:l[ul].uv.copy() for l in f0.loops};a_,b_=e.verts
        for k in range(N_):
            f=b.faces.new((Lv[k][a_],Lv[k][b_],Lv[k+1][b_],Lv[k+1][a_]));f.material_index=mi;f.smooth=True;f.normal_update()
            for l in f.loops:
                src=a_ if l.vert in(Lv[k][a_],Lv[k+1][a_]) else b_;dn=k if l.vert in(Lv[k][a_],Lv[k][b_]) else k+1;l[ul].uv=uv[src]-Vector((0,.0004*dn))
            c_=mw_@f.calc_center_median();n_=mw_.to_3x3()@f.normal
            if n_.dot(c_-Vector((0,0,c_.z)))<0:f.normal_flip()
    b.to_mesh(me);b.free()
    # the body's own neck is no longer needed
    cut(man,lambda n,c:not(n.startswith('m021_head')))
    if me.has_custom_normals:
        bpy.context.view_layer.objects.active=man;bpy.ops.mesh.customdata_custom_splitnormals_clear()
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
if WHO['bulk']: # thinner or heavier: limbs and torso move toward or away from their bones; hands, feet and head stay
    BK=WHO['bulk'];me=man.data;mw_=np.array(man.matrix_world);iw_=np.linalg.inv(mw_);nv_=len(me.vertices);c_=np.zeros(nv_*3);me.vertices.foreach_get('co',c_);P_=c_.reshape(-1,3)@mw_[:3,:3].T+mw_[:3,3];D_=np.zeros_like(P_);gname=[g.name for g in man.vertex_groups];sm_=lambda a,b,t:(lambda q:q*q*(3-2*q))(np.clip((t-a)/(b-a),0,1))
    jw=lambda n:np.array((arm.matrix_world@arm.data.bones[n].matrix_local).translation);SEG={}
    for s_ in 'LR':
        for a_,b_ in(('UpperArm','Forearm'),('Forearm','Hand'),('Thigh','Calf'),('Calf','Foot')):SEG[f'Bip01 {s_} {a_}']=(jw(f'Bip01 {s_} {a_}'),jw(f'Bip01 {s_} {b_}'))
    bodyv=np.zeros(nv_,bool)
    for p in me.polygons:
        if me.materials[p.material_index].name.startswith('m021'):bodyv[list(p.vertices)]=True
    for v in me.vertices:
        if not bodyv[v.index]:continue
        p=P_[v.index]
        for g in v.groups:
            n=gname[g.group]
            if n in SEG:
                a_,b_=SEG[n];t_=np.clip((p-a_)@(b_-a_)/((b_-a_)@(b_-a_)),0,1);fade=1-(sm_(.75,1,t_) if ('Forearm' in n or 'Calf' in n) else 0);D_[v.index]+=g.weight*(BK['limb']-1)*fade*(p-(a_+t_*(b_-a_)))
            elif any(k in n for k in('Spine','Pelvis','Clavicle')):
                f_=g.weight*(1-sm_(1.36,1.47,p[2]));D_[v.index]+=f_*(BK['torso']-1-BK.get('waist',0)*np.exp(-((p[2]-1.06)/.105)**2)+BK.get('chest',0)*np.exp(-((p[2]-1.30)/.09)**2))*np.array([p[0],p[1]-.01,0])
                if p[1]<0:D_[v.index]+=np.array([0,-1,0])*g.weight*BK.get('belly',0)*np.exp(-((p[2]-1.08)/.13)**2)*np.exp(-(p[0]/.12)**2)
    d_=(D_@iw_[:3,:3].T).ravel()
    for blk in ([k.data for k in me.shape_keys.key_blocks] if me.shape_keys else [])+[me.vertices]:
        q_=np.zeros(nv_*3);blk.foreach_get('co',q_);blk.foreach_set('co',q_+d_)
    me.update();print('## bulk moved up to',np.linalg.norm(D_,axis=1).max().round(3))
for o in(man,arm):o.animation_data_clear()
if man.data.shape_keys:man.data.shape_keys.animation_data_clear()
rest_basis={b.name:b.matrix_basis.copy() for b in arm.pose.bones}
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
for k in man.data.shape_keys.key_blocks[1:]:k.value=0
ACTS={'idle':'m_idle_neutral_01','talk':'m_gestic_talk_neutral_01','talk2':'m_gestic_talk_relaxed_01','listen':'m_gestic_listen_neutral_01'}
CUT={'idle':(1,351),'talk':(20,440),'talk2':(20,420),'listen':(20,320)}
rl={b.name:((b.parent.bone.matrix_local.inverted()@b.bone.matrix_local) if b.parent else b.bone.matrix_local.copy()).inverted() for b in arm.pose.bones}
awi=arm.matrix_world.inverted();arm.animation_data_create()
for n,f in ACTS.items():
    A=load(f"an/{WHO['sex']}{f[1:]}.fbx");aa=pick(A,'ARMATURE');lo,hi=CUT[n];fs=list(range(lo,hi+1,2));B=[b for b in arm.pose.bones if b.name in aa.pose.bones];D={b.name:[] for b in B};Lc=[]
    for q in fs:
        sc.frame_set(q);M={b.name:awi@aa.matrix_world@aa.pose.bones[b.name].matrix for b in B}
        for b in B:
            m=rl[b.name]@((M[b.parent.name].inverted()@M[b.name]) if b.parent else M[b.name]);r=m.to_quaternion();d=D[b.name]
            if d and d[-1].dot(r)<0:r.negate()
            d.append(r)
            if not b.parent:Lc.append(m.translation.copy())
    act=bpy.data.actions.new(n);act.use_fake_user=True;arm.animation_data.action=act
    def fc(path,i,v):
        c=act.fcurve_ensure_for_datablock(arm,path,index=i);c.keyframe_points.add(len(v));c.keyframe_points.foreach_set('co',[z for k,w in enumerate(v) for z in(k*2+1,w)]);c.update()
    for b in B:
        b.rotation_mode='QUATERNION'
        for i in range(4):fc(f'pose.bones["{b.name}"].rotation_quaternion',i,[r[i] for r in D[b.name]])
        if not b.parent:
            for i in range(3):fc(f'pose.bones["{b.name}"].location',i,[v[i] for v in Lc])
    for o in A:bpy.data.objects.remove(o)
    for z in list(bpy.data.actions):
        if z.name not in ACTS:bpy.data.actions.remove(z)
    print('##',n,act.frame_range[:])
POSE=WHO['pose']
if POSE: # one still pose instead of the usual clips
    import pose as PZ
    from bpy_extras import anim_utils
    I=bpy.data.actions['idle'];cbg=anim_utils.action_get_channelbag_for_slot(I,I.slots[0]);arm.animation_data.action=I;arm.animation_data.action_slot=I.slots[0]
    if POSE=='walk':
        A=load('an/m_walk_slow_01.fbx');aa=pick(A,'ARMATURE');R_=[int(v) for v in bpy.data.actions[aa.animation_data.action.name].frame_range];best=None
        hd=lambda n:(aa.matrix_world@aa.pose.bones[n].matrix).translation
        for q in range(R_[0],R_[1]+1):
            sc.frame_set(q);g=hd('Bip01 R Foot').y-hd('Bip01 L Foot').y
            if best is None or g>best[0]:best=(g,q)
        sc.frame_set(best[1]);print('## stride',best,R_);fw=hd('Bip01 L Toe0')-hd('Bip01 L Foot');print('## toes point',fw)
        M={b.name:awi@aa.matrix_world@aa.pose.bones[b.name].matrix for b in aa.pose.bones};wk={}
        for b in arm.pose.bones:
            if b.name in M:
                m=rl[b.name]@((M[b.parent.name].inverted()@M[b.name]) if b.parent else M[b.name]);wk[b.name]=m
        for o in A:bpy.data.objects.remove(o)
        for z in list(bpy.data.actions):
            if z.name not in ACTS:bpy.data.actions.remove(z)
        sc.frame_set(60)
        for b in arm.pose.bones:
            if b.name in wk:
                b.rotation_quaternion=wk[b.name].to_quaternion()
                if not b.parent:
                    t=wk[b.name].translation;b.location=t
        bpy.context.view_layer.update();h=(arm.matrix_world@arm.pose.bones['Bip01 Pelvis'].matrix).translation;ro=[b for b in arm.pose.bones if not b.parent][0];mm=arm.matrix_world@ro.matrix;mm.translation-=Vector((h.x,h.y+.0,0));ro.matrix=arm.matrix_world.inverted()@mm;bpy.context.view_layer.update()
    else:sc.frame_set(60);PZ.apply(POSE,arm)
    new={b.name:(b.rotation_quaternion.copy(),b.location.copy()) for b in arm.pose.bones if b.rotation_mode=='QUATERNION'};fcs={}
    for f in cbg.fcurves:fcs.setdefault(f.data_path.split('"')[1],{})[(f.data_path.split('.')[-1],f.array_index)]=f
    for n,fs_ in fcs.items():
        qf=[fs_[('rotation_quaternion',i)] for i in range(4)];q60=Quaternion([f.evaluate(60) for f in qf]);live=any(k in n for k in('Spine','Neck','Head'));ks=[k.co.x for k in qf[0].keyframe_points];L_=[];pv=None
        for x in ks:
            q=new[n][0]@(q60.inverted()@Quaternion([f.evaluate(x) for f in qf])) if live else new[n][0].copy()
            if pv and pv.dot(q)<0:q.negate()
            pv=q;L_.append(q)
        for i in range(4):
            for k,q in zip(qf[i].keyframe_points,L_):k.co.y=q[i]
            qf[i].update()
        for i in range(3):
            f=fs_.get(('location',i))
            if f:
                for k in f.keyframe_points:k.co.y=new[n][1][i]
                f.update()
    for z in list(bpy.data.actions):
        if z.name!='idle':bpy.data.actions.remove(z)
arm.animation_data_create();arm.animation_data.action=bpy.data.actions['idle'];arm.animation_data.action_slot=bpy.data.actions['idle'].slots[0]
for q in(1,2,5,20,60,200,351):
    sc.frame_set(q);print('## fr',q,[tuple(round(v,2) for v in (arm.matrix_world@arm.pose.bones[f'Bip01 {s} Hand'].matrix).translation) for s in 'LR'])
sc.frame_set(60);bpy.context.view_layer.update();mw=arm.matrix_world.copy()
W=lambda n:(mw@arm.pose.bones[n].matrix).translation
print('## hands',[tuple(round(v,2) for v in W(f'Bip01 {s} Hand')) for s in 'LR'],'head',tuple(round(v,2) for v in W('Bip01 Head')))
idle={b.name:b.matrix_basis.copy() for b in arm.pose.bones};pose={b.name:np.array(mw@b.matrix) for b in arm.pose.bones};mwi=mw.copy()
arm.animation_data.action=None
def setp(B):
    for b in arm.pose.bones:b.matrix_basis=B[b.name]
    bpy.context.view_layer.update()
setp({k:Matrix() for k in idle})
restW={b.name:np.array(arm.matrix_world@b.bone.matrix_local) for b in arm.pose.bones}
for s,sg in(('L',1),('R',-1)):
    b=arm.pose.bones[f'Bip01 {s} UpperArm'];h=W(b.name);d=W(f'Bip01 {s} Forearm')-h;q=d.rotation_difference(Vector((sg,0,-.1)))
    b.matrix=mw.inverted()@Matrix.Translation(h)@q.to_matrix().to_4x4()@Matrix.Translation(-h)@(mw@b.matrix)
bpy.context.view_layer.update();TP={b.name:b.matrix_basis.copy() for b in arm.pose.bones}
def bake():
    e=man.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();P=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',P);w=np.array(e.matrix_world);e.to_mesh_clear();return P.reshape(-1,3)@w[:3,:3].T+w[:3,3]
fr=[];N=16
for i in range(N+1):
    t=i/N;setp({k:TP[k].lerp(idle[k],t) for k in idle});fr.append(bake())
man.data.calc_loop_triangles()
tri=np.array([t.vertices[:] for t in man.data.loop_triangles if not man.data.materials[t.material_index].name.endswith('opacity')])
gn=[g.name for g in man.vertex_groups];wt=np.zeros((len(man.data.vertices),len(gn)))
for v in man.data.vertices:
    for g in v.groups:wt[v.index,g.group]=g.weight
setp(idle);import pose as PZ;hand_=[np.array(v) for v in PZ.palm(PZ.poser(arm)[0],'R')];pickle.dump(dict(hand=hand_,fr=np.array(fr),tri=tri,gn=gn,wt=wt,pose=pose,rest=restW),open('A.pkl','wb'))
setp({k:Matrix() for k in idle});bpy.ops.wm.save_as_mainfile(filepath=__import__('os').path.abspath('s0.blend'))
