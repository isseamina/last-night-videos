import bpy,os
from PIL import Image,ImageFilter
import numpy as np
def prep():
    if os.path.exists('tx/body.jpg'):return
    tan=np.array([.90,.80,.70])
    h=np.asarray(Image.open('rbx/m009_head_color.tga').convert('RGB')).astype(float)/255;b=np.asarray(Image.open('rbx/m021_body_color.tga').convert('RGB')).astype(float)/255;b2=np.asarray(Image.open('rbx/m021_head_color.tga').convert('RGB')).astype(float)/255
    H=np.median(h[int(h.shape[0]*.40):int(h.shape[0]*.6),int(h.shape[1]*.4):int(h.shape[1]*.6)].reshape(-1,3),0);sk=b[(b[...,0]>.45)&(b[...,0]>b[...,2]*1.15)];B=np.median(sk,0);print('tones',H,B)
    g=(H/B)**.5
    S=lambda a,n,s:Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).resize((s,s),3).save(n,quality=90)
    S(h*tan,'tx/head.jpg',2048);S(b*g*tan,'tx/body.jpg',1024);S(b2*g*tan,'tx/neck.jpg',1024)
    for n,o,s in(('m009_head','head_n',2048),('m021_body','body_n',1024),('m021_head','neck_n',1024)):Image.open(f'rbx/{n}_normal.tga').convert('RGB').resize((s,s),3).save(f'tx/{o}.jpg',quality=90)
    a=Image.open('rbx/m009_opacity_color.tga').convert('RGBA').resize((1024,1024),3);x_=np.asarray(a).copy();al=x_[...,3:4]/255.;dk=np.array([34,28,24]);x_[...,:3]=np.minimum(x_[...,:3]*.8,150)*np.clip(al*1.6,0,1)+dk*(1-np.clip(al*1.6,0,1));Image.fromarray(x_).save('tx/hair.png')
    def tint(src,out,col,con=.6):
        a=np.asarray(Image.open(src).convert('L').resize((1024,1024))).astype(float)/255;a=1+(a/a.mean()-1)*con;S(np.clip(a[...,None]*np.array(col),0,1),out,1024)
    tint('tx/rough_linen_diff.jpg','tx/c_linen.jpg',(.80,.72,.58),1.1);tint('tx/rough_linen_diff.jpg','tx/c_clavi.jpg',(.42,.10,.10),1.1);tint('tx/poly_wool_herringbone_diff.jpg','tx/c_wool.jpg',(.37,.055,.04),.9);tint('tx/rough_linen_diff.jpg','tx/c_scarf.jpg',(.50,.42,.29),1.1);tint('tx/brown_leather_albedo.jpg','tx/c_leather.jpg',(.30,.17,.095),1)
    for n in('rough_linen','poly_wool_herringbone','brown_leather'):Image.open(f'tx/{n}_nor_gl.jpg').resize((1024,1024)).save(f'tx/n_{n}.jpg',quality=85)
PLAIN={'wood':((.20,.10,.05,1),.45,0),'bone':((.62,.54,.42,1),.5,0),'clay':((.42,.17,.075,1),.62,0),'wick':((.03,.02,.015,1),.9,0),'flame':((1,.50,.12,1),.5,4)}
T={'armour':('c_armour.jpg','n_brown_leather.jpg',.42,.7),'hair_soft':('head.jpg','head_n.jpg',.88,.8),'border':('c_border.jpg','n_rough_linen.jpg',.8,1.2),'hairs':('hairs.png',None,.8,0),'m009_head':('head.jpg','head_n.jpg',.6,.9),'m021_body':('body.jpg','body_n.jpg',.55,.9),'m021_head':('neck.jpg','neck_n.jpg',.55,.9),'m009_opacity':('hair.png',None,.6,0),'linen':('c_linen.jpg','n_rough_linen.jpg',.92,1.1),'clavi':('c_clavi.jpg','n_rough_linen.jpg',.92,1.1),'wool':('c_wool.jpg','n_poly_wool_herringbone.jpg',.95,1.2),'scarf':('c_scarf.jpg','n_rough_linen.jpg',.93,1.4),'leather':('c_leather.jpg','n_brown_leather.jpg',.5,1.0)}
def apply():
    prep()
    for m in bpy.data.materials:
        k=m.name.split('.')[0]
        if k not in T and k not in('bronze','glass') and k not in PLAIN:continue
        if k in T and not os.path.exists('tx/'+T[k][0]):continue # this person does not wear it
        m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();b=n.new('ShaderNodeBsdfPrincipled');o=n.new('ShaderNodeOutputMaterial');l.new(b.outputs[0],o.inputs[0]);m.use_backface_culling=k in('m009_head','m021_body','m021_head')
        if k in PLAIN:b.inputs['Base Color'].default_value=PLAIN[k][0];b.inputs['Roughness'].default_value=PLAIN[k][1];b.inputs['Emission Color'].default_value=PLAIN[k][0];b.inputs['Emission Strength'].default_value=PLAIN[k][2];continue
        if k=='glass':b.inputs['Base Color'].default_value=(.02,.10,.13,1);b.inputs['Roughness'].default_value=.12;continue
        if k=='bronze':b.inputs['Base Color'].default_value=(.62,.36,.13,1);b.inputs['Metallic'].default_value=1;b.inputs['Roughness'].default_value=.36;continue
        c,nm,r,s=T[k];t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(os.path.abspath('tx/'+c),check_existing=True);x=n.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;v=n.new('ShaderNodeVertexColor');v.layer_name='AO';l.new(t.outputs[0],x.inputs[6]);l.new(v.outputs[0],x.inputs[7]);l.new(x.outputs[2],b.inputs['Base Color']);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=0
        if k in('hairs','hair_soft','m009_opacity'):b.inputs['Specular IOR Level'].default_value=.22
        if k=='hairs':b.inputs['Specular IOR Level'].default_value=.25;l.new(t.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.0 # light passes through thin hair
        if k=='m009_head' and os.path.exists('tx/head_r.png'): # skin has a soft shine, hair does not
            rr=(n).new('ShaderNodeTexImage');rr.image=bpy.data.images.load(os.path.abspath('tx/head_r.png'),check_existing=True);rr.image.colorspace_settings.name='Non-Color';sc_=(n).new('ShaderNodeSeparateColor');l.new(rr.outputs[0],sc_.inputs[0]);l.new(sc_.outputs[1],b.inputs['Roughness'])
        if k=='m009_opacity':l.new(t.outputs[1],b.inputs['Alpha'])
        if nm:
            q=n.new('ShaderNodeTexImage');q.image=bpy.data.images.load(os.path.abspath('tx/'+nm),check_existing=True);q.image.colorspace_settings.name='Non-Color';z=n.new('ShaderNodeNormalMap');z.inputs[0].default_value=s;l.new(q.outputs[0],z.inputs[1]);l.new(z.outputs[0],b.inputs['Normal'])
