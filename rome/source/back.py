import bpy,sys,os
from mathutils import Vector
src,out,spp=sys.argv[1],sys.argv[2],int(sys.argv[3]);views=sys.argv[4]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src));sc=bpy.context.scene
sc.frame_set(60)
sys.path.insert(0,'.');import mats;mats.apply()
ar=bpy.data.objects['Rig'];A_=os.environ.get('ACT','idle');ar.animation_data.action=bpy.data.actions[A_];ar.animation_data.action_slot=bpy.data.actions[A_].slots[0];sc.frame_set(int(os.environ.get('FR','60')))
if os.environ.get('MOOD'):
    kb=[o for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys][0].data.shape_keys.key_blocks;kb['Face_Default'].value=0;kb['Mood_'+os.environ['MOOD']].value=1
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.42,.55,1);w.node_tree.nodes['Background'].inputs[1].default_value=.6
def area(loc,e,s,c):
    d=bpy.data.lights.new('a','AREA');d.energy=e;d.size=s;d.color=c;o=bpy.data.objects.new('a',d);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,1.2))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((2,-2.4,2.6),170,1,(1,.85,.68));area((-2.4,1.6,2.2),130,.8,(.7,.82,1))
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co
sc.render.engine='CYCLES';sc.cycles.samples=spp;sc.cycles.use_denoising=True;sc.cycles.transparent_max_bounces=24;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
area((1.6,2.6,2.6),120,1.2,(1,.9,.78))
V={'k':((0,1.6,1.70),(0,0,1.66),170,640,640),'p':((1.6,.02,1.70),(0,-.01,1.66),170,640,640),'q':((1.15,1.15,1.80),(0,0,1.66),170,640,640),'f':((.5,-4.6,1.1),(0,0,.93),75,480,800),'b':((-1.6,4.4,1.3),(0,0,.93),75,480,800),'s':((4.6,-.8,1.1),(0,0,.93),75,480,800),'h':((.5,-1.7,1.62),(0,0,1.5),85,700,800),'l':((.9,-2.2,.6),(0,-.05,.16),80,700,600),'w':((-.5,-2.2,1.25),(-.02,0,1.1),75,600,800)}
for v in views:
    a,t,l_,x,y=V[v];co.location=a;co.rotation_euler=(Vector(t)-Vector(a)).to_track_quat('-Z','Y').to_euler();c.lens=l_;sc.render.resolution_x=x;sc.render.resolution_y=y;co.location.z+=float(__import__('os').environ.get('DZ',0));sc.render.filepath=os.path.abspath(f'{out}_{v}.png');bpy.ops.render.render(write_still=True)
