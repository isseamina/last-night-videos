import bpy,sys,os
sys.path.insert(0,'.')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('s2.blend'))
from bpy_extras import anim_utils
import mats
T=mats.T;arm=bpy.data.objects['Rig'];cb=lambda a:anim_utils.action_get_channelbag_for_slot(a,a.slots[0]);I=bpy.data.actions['idle']
base={(f.data_path,f.array_index):f.evaluate(60) for f in cb(I).fcurves}
for n in('talk','talk2','listen'):
    for f in cb(bpy.data.actions[n]).fcurves:
        if any(k in f.data_path for k in('L Clavicle','L UpperArm','L Forearm','L Hand','L Finger')):
            for k in f.keyframe_points:k.co.y=base[(f.data_path,f.array_index)]
            f.update()
for m in bpy.data.materials:
    k=m.name.split('.')[0]
    if k not in T and k!='bronze':continue
    m.use_nodes=True;N=m.node_tree.nodes;l=m.node_tree.links;N.clear();b=N.new('ShaderNodeBsdfPrincipled');o=N.new('ShaderNodeOutputMaterial');l.new(b.outputs[0],o.inputs[0])
    if k=='bronze':b.inputs['Base Color'].default_value=(.62,.36,.13,1);b.inputs['Metallic'].default_value=1;b.inputs['Roughness'].default_value=.36;continue
    c,nm,r,s=T[k];t=N.new('ShaderNodeTexImage');t.image=bpy.data.images.load(os.path.abspath('tx/'+c),check_existing=True);l.new(t.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=0
    if k=='m009_opacity':l.new(t.outputs[1],b.inputs['Alpha'])
    if nm:
        q=N.new('ShaderNodeTexImage');q.image=bpy.data.images.load(os.path.abspath('tx/'+nm),check_existing=True);q.image.colorspace_settings.name='Non-Color';z=N.new('ShaderNodeNormalMap');z.inputs[0].default_value=s;l.new(q.outputs[0],z.inputs[1]);l.new(z.outputs[0],b.inputs['Normal'])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('s3.blend'))
arm.animation_data.action=None
bpy.ops.export_scene.gltf(filepath=os.path.abspath('cassius_raw.glb'),export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_vertex_color='ACTIVE' if 0 else 'NAME',export_vertex_color_name='AO',export_morph_normal=False,export_image_format='AUTO',export_force_sampling=False,export_optimize_animation_size=True,export_yup=True)
print('## glb',os.path.getsize('cassius_raw.glb')/1e6)
