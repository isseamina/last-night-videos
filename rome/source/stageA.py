import bpy,numpy as np,bmesh,pickle,sys
sys.path.insert(0,'.')
from who import W as WHO
from mathutils import Vector,Matrix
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
pickle.dump(dict(fr=np.array(fr),tri=tri,gn=gn,wt=wt,pose=pose,rest=restW),open('A.pkl','wb'))
setp({k:Matrix() for k in idle});bpy.ops.wm.save_as_mainfile(filepath=__import__('os').path.abspath('s0.blend'))
