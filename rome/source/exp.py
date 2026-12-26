import bpy,sys,os
sys.path.insert(0,'.')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2.blend'))
from bpy_extras import anim_utils
import mats
T=mats.T;PLAIN=mats.PLAIN;arm=bpy.data.objects['Rig'];cb=lambda a:anim_utils.action_get_channelbag_for_slot(a,a.slots[0]);I=bpy.data.actions['idle']
base={(f.data_path,f.array_index):f.evaluate(60) for f in cb(I).fcurves}
for n in(() if len(bpy.data.actions)<4 else ('talk','talk2','listen')):
    for f in cb(bpy.data.actions[n]).fcurves:
        if any(k in f.data_path for k in('L Clavicle','L UpperArm','L Forearm','L Hand','L Finger')):
            for k in f.keyframe_points:k.co.y=base[(f.data_path,f.array_index)]
            f.update()
for m in bpy.data.materials:
    k=m.name.split('.')[0]
    if k not in T and k not in('bronze','glass') and k not in PLAIN:continue
    if k in T and not os.path.exists('tx/'+T[k][0]):continue # this person does not wear it
    m.use_nodes=True;N=m.node_tree.nodes;l=m.node_tree.links;N.clear();b=N.new('ShaderNodeBsdfPrincipled');o=N.new('ShaderNodeOutputMaterial');l.new(b.outputs[0],o.inputs[0])
    if k in PLAIN:b.inputs['Base Color'].default_value=PLAIN[k][0];b.inputs['Roughness'].default_value=PLAIN[k][1];b.inputs['Emission Color'].default_value=PLAIN[k][0];b.inputs['Emission Strength'].default_value=PLAIN[k][2];continue
    if k=='glass':b.inputs['Base Color'].default_value=(.02,.10,.13,1);b.inputs['Roughness'].default_value=.12;continue
    if k=='bronze':b.inputs['Base Color'].default_value=(.62,.36,.13,1);b.inputs['Metallic'].default_value=1;b.inputs['Roughness'].default_value=.36;continue
    c,nm,r,s=T[k];t=N.new('ShaderNodeTexImage');t.image=bpy.data.images.load(os.path.abspath('tx/'+c),check_existing=True);l.new(t.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=0
    if k in('hairs','hair_soft','m009_opacity'):b.inputs['Specular IOR Level'].default_value=.22
    if k=='hairs':b.inputs['Specular IOR Level'].default_value=.25;l.new(t.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.0
    if k=='m009_head' and os.path.exists('tx/head_r.png'): # skin has a soft shine, hair does not
        rr=(N).new('ShaderNodeTexImage');rr.image=bpy.data.images.load(os.path.abspath('tx/head_r.png'),check_existing=True);rr.image.colorspace_settings.name='Non-Color';sc_=(N).new('ShaderNodeSeparateColor');l.new(rr.outputs[0],sc_.inputs[0]);l.new(sc_.outputs[1],b.inputs['Roughness'])
    if k=='m009_opacity':l.new(t.outputs[1],b.inputs['Alpha'])
    if nm:
        q=N.new('ShaderNodeTexImage');q.image=bpy.data.images.load(os.path.abspath('tx/'+nm),check_existing=True);q.image.colorspace_settings.name='Non-Color';z=N.new('ShaderNodeNormalMap');z.inputs[0].default_value=s;l.new(q.outputs[0],z.inputs[1]);l.new(z.outputs[0],b.inputs['Normal'])
# ready-made moods: one slider each, mixed from the single face controls
from who import W as WHO;man=bpy.data.objects['Cassius'];man.name=WHO['name'];kb=man.data.shape_keys.key_blocks;both=lambda n,v:{k.name:v for k in kb if k.name.startswith('AK_') and n in k.name}
MOODS={'Face_Default':{**both('EyeBlink',.12),**both('BrowInnerUp',.15),**both('BrowOuterUp',.1)},
'Mood_Angry':{**both('BrowDown',1),**both('EyeSquint',.45),**both('NoseSneer',.5),**both('MouthPress',.5),**both('MouthFrown',.45)},
'Mood_Sad':{**both('BrowInnerUp',1),**both('MouthFrown',.8),**both('MouthShrugLower',.35),**both('EyeBlink',.22),**both('EyeLookDown',.25)},
'Mood_Scared':{**both('EyeWide',1.7),**both('BrowInnerUp',1.6),**both('BrowOuterUp',1),**both('MouthStretch',1),**both('MouthLowerDown',.35),**both('JawOpen',.3)},
'Mood_Happy':{**both('MouthSmile',1.5),**both('MouthDimple',.4),**both('CheekSquint',1.2),**both('EyeSquint',.45),**both('BrowOuterUp',.5),**both('BrowInnerUp',.3)}}
for k in list(kb)[1:]:k.slider_max=2
for n,mx in MOODS.items():
    for k in list(kb)[1:]:k.value=mx.get(k.name,0)
    q=man.shape_key_add(name=n,from_mix=True)
for k in list(kb)[1:]:k.value=0;k.slider_max=1
kb['Face_Default'].value=1 # his normal face: neutral, no smile, mouth closed
for im in list(bpy.data.images): # drop links to original textures that are not used
    if im.source=='FILE' and not os.path.exists(bpy.path.abspath(im.filepath)):bpy.data.images.remove(im)
arm.scale=[v*WHO['size'] for v in arm.scale] # taller or shorter
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(WHO['name']+'.blend'))
arm.animation_data.action=None
def out(f):
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(f),export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_vertex_color='NAME',export_vertex_color_name='AO',export_morph_normal=False,export_image_format='AUTO',export_force_sampling=False,export_optimize_animation_size=True,export_yup=True);print('##',f,round(os.path.getsize(f)/1e6,1),'MB')
out(WHO['name']+'.glb') # everything
LIGHT=('EyeBlink','JawOpen','BrowDown','BrowInnerUp','EyeSquint') # smaller one for the web scene
for k in list(kb)[1:]:
    if k.name.startswith('AK_') and not any(z in k.name for z in LIGHT):man.shape_key_remove(k)
out('cassius_raw.glb')
