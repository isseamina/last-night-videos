# Still poses for a person. The whole-body pose is set once, then breathing and small head movements from the idle clip are laid over it.
import bpy,numpy as np
from mathutils import Vector,Matrix,Quaternion
UP=lambda s,*n:[f'Bip01 {s} {k}' for k in n]
def poser(arm):
    mw=arm.matrix_world.copy();B=arm.pose.bones;upd=bpy.context.view_layer.update
    pos=lambda n:(mw@B[n].matrix).translation.copy()
    def rot(n,q):
        b=B[n];h=pos(n);b.matrix=mw.inverted()@Matrix.Translation(h)@q.to_matrix().to_4x4()@Matrix.Translation(-h)@(mw@b.matrix);upd()
    def aim(n,child,d):rot(n,(pos(child)-pos(n)).rotation_difference(Vector(d).normalized()))
    return pos,rot,aim
def palm(pos,s):
    """hand direction, side axis (index to little finger), direction the palm faces"""
    h=pos(f'Bip01 {s} Hand');k=[pos(f'Bip01 {s} Finger{i}') for i in(1,2,3,4)];d=((k[0]+k[1]+k[2]+k[3])/4-h).normalized();a=(k[3]-k[0]).normalized();n=d.cross(a).normalized()
    if s=='L':n=-n
    return h,k,d,a,n
def right_arm(arm,up,fore,face,curl,spread=None):
    pos,rot,aim=poser(arm);s='R';U,F,H=UP(s,'UpperArm','Forearm','Hand')
    aim(U,F,up);aim(F,H,fore)
    def twist(n,f):
        _,_,d,a,p=palm(pos,s);ax=(pos(H)-pos(F)).normalized();w=Vector(face);w=(w-ax*w.dot(ax)).normalized();q=(p-ax*p.dot(ax)).normalized();an=q.angle(w)*(1 if q.cross(w).dot(ax)>0 else -1);rot(n,Quaternion(ax,an*f));return an
    a0=twist(F,.6);twist(H,1.)
    h,k,d,a,p=palm(pos,s);rot(H,d.rotation_difference((pos(H)-pos(F)).normalized()))
    h,k,d,a,p=palm(pos,s);ax=d.cross(p).normalized() # turning around this axis closes the fingers toward the palm
    for i,cs in curl.items():
        names=[f'Bip01 R Finger{i}']+[f'Bip01 R Finger{i}{j}' for j in(1,2)]
        if i: # straighten first, then bend by the asked angles
            for n,c in zip(names[:-1],names[1:]):aim(n,c,d+a*(.05*(i-2)))
        for n,c in zip(names,cs):rot(n,Quaternion(ax,np.radians(c)))
    print('## palm faces',[round(v,2) for v in palm(pos,s)[4]],'twist',round(np.degrees(a0)))
def head(arm,yaw=0,pitch=0):
    pos,rot,aim=poser(arm)
    for n,f in(('Bip01 Neck',.4),('Bip01 Head',.6)):rot(n,Quaternion((0,0,1),np.radians(yaw*f)));rot(n,Quaternion((1,0,0),np.radians(pitch*f)))
def apply(name,arm):
    if name=='point':
        right_arm(arm,(-.66,-.70,-.24),(-.55,-.83,.03),(.45,0,-.9),{0:(18,25,20),1:(0,3,3),2:(62,80,45),3:(68,82,45),4:(72,82,45)})
    if name=='lamp':
        right_arm(arm,(-.24,-.36,-.90),(-.10,-.98,.16),(.05,.02,1),{0:(-4,4,6),1:(-2,10,12),2:(0,11,12),3:(2,12,12),4:(5,14,14)})
