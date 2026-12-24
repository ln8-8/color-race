"""Plush 3D countryballs with Blender (pip install bpy, Python 3.13).
  python plush3d.py OUT_DIR WIDTH SAMPLES FRAMES      FRAMES = "all", "3,40,70" or "SHARD/SHARDS" (e.g. 0/20)"""
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
FL = os.path.join(HERE, "assets", "flags", "")
OUT, WIDTH, SAMPLES, WHICH = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
FPS, SECS, PLUSH = 24, 4.0, True
OPEN, SAD = .95, 1.95                                                # the box opens; Germany understands
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
random.seed(3)
def rgb(h): 
    v=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v)+(1,)
def mat(name, col, rough=.5, sss=0, coat=0, sheen=0, bump=0, scale=8, emit=0, trans=0, metal=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    b=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    if col: b.inputs['Base Color'].default_value=rgb(col)
    b.inputs['Roughness'].default_value=rough
    for k,v in (('Subsurface Weight',sss),('Coat Weight',coat),('Sheen Weight',sheen),('Transmission Weight',trans),('Metallic',metal)): b.inputs[k].default_value=v
    if sss: b.inputs['Subsurface Radius'].default_value=(.12,.06,.04)
    if emit: b.inputs['Emission Color'].default_value=rgb(col); b.inputs['Emission Strength'].default_value=emit
    if bump:
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=6
        c=n.new('ShaderNodeTexCoord'); l.new(c.outputs['Object'],t.inputs['Vector'])
        u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=bump; u.inputs['Distance'].default_value=.05
        l.new(t.outputs['Fac'],u.inputs['Height']); l.new(u.outputs['Normal'],b.inputs['Normal'])
    return m,b,n,l
def put(o,m,smooth=True):
    o.data.materials.append(m)
    if smooth and o.type=='MESH':
        for p in o.data.polygons: p.use_smooth=True
    return o
def sphere(loc,s,m,seg=64):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,location=loc); o=bpy.context.object; o.scale=s if isinstance(s,tuple) else (s,s,s); return put(o,m)
def cube(loc,s,m,bev=.05,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=rot); o=bpy.context.object; o.scale=s; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=5; b.harden_normals=False; return put(o,m,False)
def tube(pts,r,m,radii=None,cyc=False):
    cu=bpy.data.curves.new('c','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=8; cu.use_fill_caps=True
    s=cu.splines.new('NURBS'); s.points.add(len(pts)-1); s.use_endpoint_u=not cyc; s.use_cyclic_u=cyc; s.order_u=4; s.resolution_u=16
    for i,p in enumerate(pts): s.points[i].co=(*p,1); s.points[i].radius=radii[i] if radii else 1
    o=bpy.data.objects.new('t',cu); sc.collection.objects.link(o); cu.materials.append(m); return o
def fur(o,length,count,m=None):
    bpy.context.view_layer.objects.active=o
    md=o.modifiers.new('fur','PARTICLE_SYSTEM'); st=md.particle_system.settings; st.type='HAIR'; st.count=count; st.hair_length=length; st.root_radius=.6; st.tip_radius=.1; st.radius_scale=.012
    st.use_advanced_hair=True; st.brownian_factor=.03; st.child_type='INTERPOLATED'; st.rendered_child_count=12; st.clump_factor=.25; st.roughness_1=.02; st.roughness_endpoint=.03
black,_,_,_=mat('black','0b0a10',.12,coat=1); white,_,_,_=mat('white','f7f5f0',.18,coat=1,sss=.1)
mouthm,_,_,_=mat('mouth','3a0f18',.5); tong,_,_,_=mat('tongue','e0566a',.4,sss=.3); brow,_,_,_=mat('brow','4a2a1c',.6)
tear,tb,_,_=mat('tear','6cc8ff',.05,coat=1,emit=.25)
def flagmat(cc):
    m,b,n,l=mat('f'+cc,None,.55 if not PLUSH else .9,sss=.12 if not PLUSH else 0,coat=.12 if not PLUSH else 0,sheen=0 if not PLUSH else .6,bump=.5 if not PLUSH else 0,scale=3.2)
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); im=n.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(FL + cc+'.png'); im.extension='EXTEND'
    sx=n.new('ShaderNodeSeparateXYZ'); cx=n.new('ShaderNodeCombineXYZ'); l.new(tc.outputs['Object'],sx.inputs[0]); l.new(sx.outputs['X'],cx.inputs['X']); l.new(sx.outputs['Z'],cx.inputs['Y'])
    mp.inputs['Location'].default_value=(.5,.5,0); mp.inputs['Scale'].default_value=(.47,.47,1)
    l.new(cx.outputs[0],mp.inputs[0]); l.new(mp.outputs[0],im.inputs[0]); l.new(im.outputs[0],b.inputs['Base Color']); return m
def empty(parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new("e", None)
    sc.collection.objects.link(e)
    e.parent, e.location = parent, loc
    return e


class Ball:
    """A furry ball with a face that can move."""

    def __init__(self, cc, x, y, z, r, turn=0.0):
        self.x, self.y, self.z, self.r, self.turn = x, y, z, r, turn
        self.root = empty()
        b = sphere((0, 0, 0), 1, flagmat(cc), 96)
        g = b.vertex_groups.new(name="d")
        for v in b.data.vertices:                                   # no fur under the eyes and the mouth
            p, d = v.co, 1
            if p.y < 0:
                for ex, ez, rx, rz in ((-.33, .16, .40, .44), (.33, .16, .40, .44), (0, -.42, .27, .21)):
                    if ((p.x - ex) / rx) ** 2 + ((p.z - ez) / rz) ** 2 < 1:
                        d = 0
            g.add([v.index], d, "REPLACE")
        fur(b, .075, 6500 if r > .8 else 3500)
        b.particle_systems[0].vertex_group_density = b.particle_systems[0].vertex_group_length = "d"
        b.parent = self.root
        self.eye, self.pupil, self.brow, self.tear = [], [], [], []
        shine = mat("hi", "ffffff", .1, emit=1.5)[0]
        for s in (-1, 1):
            ey = -math.sqrt(1 - .33 ** 2 - .16 ** 2) + .02
            e = empty(self.root, (s * .33, ey, .16))
            sphere((0, 0, 0), (.32, .17, .36), white).parent = e
            p = empty(e, (0, -.125, 0))
            sphere((0, 0, 0), (.165, .07, .175), black).parent = p
            sphere((-.055, -.065, .065), .042, shine, 24).parent = p
            self.eye.append(e)
            self.pupil.append(p)
            w = empty(self.root, (s * .34, -.93, .62))
            tube([(-.21, .02, -.02), (-.21, .02, -.02), (0, -.03, .05), (.21, .02, -.02), (.21, .02, -.02)], .052, brow, [.6, .9, 1.15, .9, .6]).parent = w
            self.brow.append(w)
            t = sphere((0, 0, 0), (.075, .05, .12), tear, 32)
            t.parent = self.root
            self.tear.append(t)
        self.smile, self.cry = empty(self.root, (0, -.89, -.38)), empty(self.root, (0, -.90, -.43))
        for m, a, b2 in ((self.smile, (.25, .09, .15), (.15, .05, .07)), (self.cry, (.17, .09, .13), (.10, .05, .05))):
            sphere((0, 0, 0), a, mouthm, 48).parent = m
            sphere((0, -.05, -a[2] * .5), b2, tong, 32).parent = m
        self.moving = [self.root, *self.eye, *self.pupil, *self.brow, *self.tear, self.smile, self.cry]

    def pose(self, hop=0.0, squash=0.0, look=(0, 0), sad=0.0, wide=0.0, blink=0.0, talk=0.0, tears=None, lean=0.0, dx=0.0):
        r = self.r
        self.root.location = self.x + dx, self.y, self.z + hop + r * (1 - squash)
        self.root.scale = r * (1 + squash * .55), r * (1 + squash * .55), r * (1 - squash)
        self.root.rotation_euler = 0, lean, self.turn
        for k, s in enumerate((-1, 1)):
            q = 1 + .16 * wide
            self.eye[k].scale = q, 1, q * (1 - .93 * blink)
            self.pupil[k].location = look[0] * .12, -.125, look[1] * .14
            self.pupil[k].scale = (1 - .18 * wide,) * 3
            self.brow[k].location = s * .34, -.93, .60 + .05 * wide + .05 * (1 - sad) * (1 - blink)
            self.brow[k].rotation_euler = 0, s * (.05 + .42 * sad), s * .22
            u = -1 if tears is None else (tears + .43 * k) % 1
            z = -.16 - .52 * max(0, u) ** 1.6
            x = s * (.42 + .03 * math.sin(u * 9))
            self.tear[k].location = x, -math.sqrt(max(.05, 1 - x * x - z * z)) - .05, z
            self.tear[k].scale = [max(.001, a * min(1, max(0, u) * 7) * min(1, (1 - u) * 6)) for a in (.075, .05, .12)] if u >= 0 else (.001,) * 3
        a = max(.001, 1 - min(1, sad * 2.5))
        b = max(.001, min(1, sad * 2.5 - 1.2))
        self.smile.scale = a, a, a * (.75 + .5 * talk)
        self.cry.scale = b, b, b * (1 + .55 * talk)


# ---- the room
wood,b,n,l=mat('wood',None,.38,coat=.25)
tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,math.pi/2)
br=n.new('ShaderNodeTexBrick'); br.inputs['Color1'].default_value=rgb('a8693a'); br.inputs['Color2'].default_value=rgb('8a5028'); br.inputs['Mortar'].default_value=rgb('2e170b')
br.inputs['Scale'].default_value=1; br.inputs['Mortar Size'].default_value=.012; br.inputs['Brick Width'].default_value=5; br.inputs['Row Height'].default_value=.62
no=n.new('ShaderNodeTexNoise'); nm=n.new('ShaderNodeMapping'); nm.inputs['Scale'].default_value=(9,.6,1); no.inputs['Scale'].default_value=2.4; no.inputs['Detail'].default_value=8
mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=.75
l.new(tc.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],br.inputs[0]); l.new(tc.outputs['Object'],nm.inputs[0]); l.new(nm.outputs[0],no.inputs[0])
cr=n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(.35,.3,.28,1); cr.color_ramp.elements[1].color=(1.2,1.15,1.1,1); l.new(no.outputs['Fac'],cr.inputs[0])
l.new(br.outputs['Color'],mx.inputs[6]); l.new(cr.outputs[0],mx.inputs[7]); l.new(mx.outputs[2],b.inputs['Base Color'])
bpy.ops.mesh.primitive_plane_add(size=40); put(bpy.context.object,wood)
bpy.ops.mesh.primitive_plane_add(size=40,location=(0,5.2,0),rotation=(math.pi/2,0,0)); put(bpy.context.object,mat('wall','2f7a78',.85,bump=.15,scale=14)[0])
cube((0,5.1,.35),(40,.2,.7),mat('skirt','f0e2c8',.5)[0],.04)
# rug
bpy.ops.mesh.primitive_cylinder_add(radius=3.3,depth=.10,location=(0,.4,.05),vertices=128); rug=put(bpy.context.object,mat('rug','d8503f',.95,sheen=.8,bump=.9,scale=30)[0]); rug.modifiers.new('b','BEVEL').width=.04
bpy.ops.mesh.primitive_torus_add(major_radius=2.75,minor_radius=.05,location=(0,.4,.10),major_segments=128); put(bpy.context.object,mat('rugl','ffd98a',.95,sheen=.6)[0])
if PLUSH: fur(rug,.12,9000)
# window with cold evening light
cube((-2.55,5.05,5.1),(2.5,.12,3.1),mat('sky','1b2f78',.4,emit=.55)[0],.02)
fr=mat('frame','f3e6cf',.5)[0]
for x in (-3.85,-2.55,-1.25): cube((x,4.95,5.1),(.14,.2,3.3),fr,.03)
for z in (3.5,5.1,6.7): cube((-2.55,4.94,z),(2.75,.2,.14),fr,.03)
sphere((-1.95,4.96,6.0),(.32,.03,.32),mat('moon','fff3c8',.5,emit=2.2)[0])
# tree: soft cones and glowing balls
tr=mat('tree','1d7a45',.9,sheen=.4,bump=1,scale=7)[0]
for k in range(5):
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=1.75-.30*k,radius2=.18,depth=1.7,location=(2.95,3.7,1.3+.95*k)); o=put(bpy.context.object,tr); o.modifiers.new('b','BEVEL').width=.12
cols=['ff4040','ffc83a','4ab4ff','ff7ad0']
for k in range(34):
    z=.7+4.4*k/34; a=k*2.4; rr=1.62-.30*z
    if math.sin(a)<.5: sphere((2.95+rr*math.cos(a),3.7+rr*math.sin(a),z),.10,mat('b%d'%k,cols[k%4],.3,emit=9)[0],20)
# fairy lights on the wall
pts=[(-6+i*.6,4.7,8.1-.55*math.sin(math.pi*((i%5)/5))) for i in range(21)]
tube(pts,.02,black)
for i,p in enumerate(pts): sphere((p[0],p[1],p[2]-.12),.10,mat('l%d'%i,'ffcf7a',.3,emit=14)[0],16)
# ---- the box
paper=mat('paper','d92535',.34,coat=.5)[0]; gold=mat('gold','ffc93a',.3,coat=.6,sheen=.3)[0]; inside=mat('in','7a1420',.8)[0]
boxparts=[]
bx,by,s=-1.12,.45,1.55; t=.07
for dx,dy,sx,sy in ((0,-s/2,s,t),(0,s/2,s,t),(-s/2,0,t,s),(s/2,0,t,s)): boxparts.append(cube((bx+dx,by+dy,.78+.1),(sx+t,sy+t if sy==t else sy,1.5),paper,.025))
boxparts.append(cube((bx,by,.2),(s,s,.08),inside,.01))
boxparts+=[cube((bx,by-s/2-.045,.88),(.34,.05,1.52),gold,.015),cube((bx+s/2+.045,by,.88),(.05,.34,1.52),gold,.015)]
lidparts=[cube((0,0,0),(s+.24,s+.24,.34),paper,.04),cube((0,0,0),(.36,s+.29,.37),gold,.02),cube((0,0,0),(s+.29,.36,.37),gold,.02)]
for sg in (-1,1): lidparts.append(tube([(0,0,.18),(sg*.25,0,.62),(sg*.72,0,.72),(sg*.78,0,.36),(sg*.3,0,.2),(0,0,.18)],.085,gold))
lidparts.append(sphere((0,0,.24),(.17,.15,.13),gold,32))
e=bpy.data.objects.new('lid',None); sc.collection.objects.link(e)
for o in lidparts: o.parent=e
lid=e
e.location=(bx-.62,by+1.25,1.15); e.rotation_euler=(.95,-.18,.12)
# ---- the sock: knitted, with stripes
sm,b,n,l=mat('sock',None,.95,sheen=.7)
tc=n.new('ShaderNodeTexCoord'); w=n.new('ShaderNodeTexWave'); w.bands_direction='Z'; w.inputs['Scale'].default_value=.62; w.inputs['Phase Offset'].default_value=1.2
r=n.new('ShaderNodeValToRGB'); r.color_ramp.interpolation='CONSTANT'; r.color_ramp.elements[0].color=rgb('f6efe0'); r.color_ramp.elements[1].position=.55; r.color_ramp.elements[1].color=rgb('2f6fe0')
l.new(tc.outputs['Object'],w.inputs[0]); l.new(w.outputs['Fac'],r.inputs[0]); l.new(r.outputs[0],b.inputs['Base Color'])
kn=n.new('ShaderNodeTexWave'); kn.bands_direction='Z'; kn.inputs['Scale'].default_value=9; kn.inputs['Distortion'].default_value=2; kn.inputs['Detail Scale'].default_value=6; u=n.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.6; u.inputs['Distance'].default_value=.04; l.new(tc.outputs['Object'],kn.inputs[0]); l.new(kn.outputs['Fac'],u.inputs['Height']); l.new(u.outputs['Normal'],b.inputs['Normal'])
z0=2.75
so=[tube([(0,0,1.25),(0,0,1.2),(0,0,.75),(.0,0,.3),(.02,0,-.08),(.2,0,-.34),(.52,0,-.42),(.84,0,-.42),(.92,0,-.42)],.34,sm,[1,1,.94,.9,.98,1.05,1,.86,.45])]
so.append(tube([(0,0,1.18),(0,0,1.2),(0,0,1.42),(0,0,1.44)],.39,mat('cuff','f6efe0',.95,sheen=.7,bump=.8,scale=20)[0])); so.append(sphere((.86,0,-.42),(.33,.32,.32),mat('toe','2f6fe0',.95,sheen=.7,bump=.8,scale=20)[0],48))
so.append(sphere((.02,-.335,.02),(.1,.03,.1),mat('hole','f0b48c',.6,sss=.3)[0],24))
e=bpy.data.objects.new('sock',None); sc.collection.objects.link(e)
for o in so: o.parent=e
sock=e
e.location=(bx-.1,by-.15,z0); e.rotation_euler=(0,.18,-.25)
# ---- light
def area(loc,target,size,power,col):
    d=bpy.data.lights.new('a','AREA'); d.size=size; d.energy=power; d.color=rgb(col)[:3]; o=bpy.data.objects.new('a',d); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((3.8,-4.6,7.2),(0,0,1),2.6,620,'ffd2a0'); area((-5.5,-3.5,3.6),(0,0,1.2),4,150,'8fb8ff'); area((-3,3.8,7),(1,0,1),1.6,330,'9fc0ff'); area((3.5,3.2,3),(1,0,1.6),1.2,130,'ffb060')
d=bpy.data.lights.new('p','POINT'); d.energy=70; d.color=(1,.72,.3); d.shadow_soft_size=.3; o=bpy.data.objects.new('p',d); sc.collection.objects.link(o); o.location=(bx,by,1.2); glowlamp=o
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; bg=next(x for x in wd.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=(.10,.12,.2,1); bg.inputs[1].default_value=.5
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=(.26,-13.6,3.7); co.rotation_euler=(Vector((0.2,.3,2.75))-Vector(co.location)).to_track_quat('-Z','Y').to_euler()
cam.lens=52; cam.sensor_fit='VERTICAL'; cam.sensor_height=36; cam.dof.use_dof=True; cam.dof.focus_distance=13.2; cam.dof.aperture_fstop=.75; sc.camera=co
# ---- the characters
bpy.ops.mesh.primitive_cube_add(size=1)
bpy.data.objects.remove(bpy.context.object)
cube((.72, 4.55, 1.95), (2.5, 1.1, .16), mat("shelf", "b9773f", .45, coat=.3, bump=.3, scale=5)[0], .04)
for x in (-.2, 1.64):
    cube((x, 4.75, 1.62), (.12, .7, .5), mat("sh2", "8a5028", .5)[0], .03)
de = Ball("de", 1.16, -.1, .1, 1.08, -.22)
us, jp = Ball("us", 1.36, 4.35, 2.03, .52, -.1), Ball("jp", .12, 4.35, 2.03, .52, .1)
paperbox = empty(None, (bx, by, .1))
for o in boxparts:
    o.location = o.location - Vector((bx, by, .1))
    o.parent = paperbox


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def back(u):
    u = min(1, max(0, u)) - 1
    return 1 + 2.7 * u ** 3 + 1.7 * u * u


def hopping(t, speed, high):
    """Height and squash: flat on the floor, long in the air."""
    q = abs(math.sin(t * speed))
    return high * q, .11 * max(0, 1 - q * 4) - .05 * q


def pose(t):
    o, v = t - OPEN, t - SAD
    near = ease(t / OPEN) if o < 0 else 0
    shake = near * math.sin(t * 46)
    jump = .16 * near * abs(math.sin(t * 23))
    puff = .16 * math.exp(-max(0, o) * 7) * math.cos(max(0, o) * 20) if o > 0 else 0
    paperbox.location = bx + .03 * shake, by, .1 + jump
    paperbox.rotation_euler = 0, .07 * shake, .03 * shake
    paperbox.scale = 1 + puff * .5, 1 + puff * .5, 1 - puff
    if o < 0:
        lid.location = bx + .03 * shake + .05 * shake, by, 1.74 + jump + .06 * near * abs(math.sin(t * 23 + .5))
        lid.rotation_euler = .03 * shake, .10 * shake, .03 * shake
    else:                                                           # flies up and behind the box
        u = min(1, o / .62)
        lid.location = bx - .62 * ease(u), by + 1.35 * ease(u), 1.74 + 4.6 * u * (1 - u) + (1.15 - 1.74) * u + .10 * math.exp(-max(0, o - .62) * 9) * abs(math.sin(max(0, o - .62) * 16))
        lid.rotation_euler = .95 * u + 6.283 * ease(u) - 6.283 * (u >= 1), -.18 * u, .12 * u
    z = back(o / .45) if o > 0 else 0
    sock.location = bx - .1, by - .15, .9 + 1.95 * z + .05 * math.sin(t * 3.4) * (o > .5)
    sock.scale = (max(.001, .35 + .65 * z),) * 3 if o > 0 else (.001,) * 3
    sock.rotation_euler = 0, .18 + .5 * math.exp(-max(0, o) * 3) * math.sin(max(0, o) * 13), -.25 + .12 * math.sin(t * 2.1)
    blink = max(0, 1 - abs(t - .35) / .07, 1 - abs(v + .06) / .08)
    if o < 0:                                                       # waits, cannot stand still
        h, q = hopping(t, 7.2, .20)
        de.pose(h, q, (-.75, -.1), blink=blink, talk=.3, lean=-.05 + .04 * math.sin(t * 7.2))
    elif v < 0:                                                     # jumps back, then looks up at the sock
        h = 1.0 * 4 * min(1, o / .5) * (1 - min(1, o / .5)) * .55
        q = -.10 * math.sin(math.pi * min(1, o / .5)) + .20 * math.exp(-max(0, o - .5) * 9) * math.cos(max(0, o - .5) * 24) * (o > .5)
        de.pose(h, q, (-.8 * ease(o / .2), .85 * ease(o / .25)), wide=ease(o / .15) * (1 - .4 * ease(o - .5)), blink=blink, talk=1, lean=-.10 * ease(o / .3))
    else:                                                           # one sock. Only one sock.
        s = ease(v / .45)
        sob = abs(math.sin(v * 8.5)) * s
        de.pose(0, .13 * s + .05 * sob, (-.75 + .75 * ease((v - .9) / .25), .8 - .9 * ease((v - .9) / .25)), sad=s, wide=.5 * s, blink=blink, talk=.5 * sob, tears=max(0, v - .25) * .95 if v > .25 else None,
                lean=-.10 + .10 * s, dx=.012 * math.sin(v * 50) * s)
    for b, p in ((us, .0), (jp, .9)):                               # the others watch, then laugh
        h, q = hopping(t + p, 5.2 if v < .4 else 11, .06 if v < .4 else .13)
        b.pose(h, q, (-.55, -.55) if v < .4 else ((.3 if b is jp else -.1), -.7), blink=max(0, 1 - abs((t + p) % 1.7 - .8) / .07), talk=.3 if v < .4 else abs(math.sin(t * 13 + p)))
    co.location = CAM + Vector((-.12 + .2 * ease(t / SECS), 1.1 * ease(t / SECS), -.25 * ease(t / SECS)))    # slow push in
    k = .05 * math.exp(-max(0, o) * 8) * (o > 0)
    co.location += Vector((k * math.sin(o * 70), 0, k * math.cos(o * 60)))
    glowlamp.data.energy = 40 + 260 * math.exp(-max(0, o) * 2.5) * (o > 0) + (30 * near if o < 0 else 60)


CAM = co.location.copy()
total = int(FPS * SECS)
moving = [paperbox, lid, sock, co] + [m for b in (de, us, jp) for m in b.moving]
for f in range(-1, total + 1):                                      # real keyframes, so that Blender can blur fast moves
    pose(max(0, f) / FPS)
    for m in moving:
        for ch in ("location", "rotation_euler", "scale"):
            m.keyframe_insert(ch, frame=f)
    glowlamp.data.keyframe_insert("energy", frame=f)
sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, .35
sc.render.engine = "CYCLES"
cy = sc.cycles
cy.device, cy.samples, cy.use_denoising, cy.use_adaptive_sampling, cy.adaptive_threshold, cy.max_bounces = "CPU", SAMPLES, True, True, .03, 5
cy.caustics_reflective = cy.caustics_refractive = False
sc.render.use_persistent_data = True
sc.render.fps = FPS
sc.render.resolution_x, sc.render.resolution_y = WIDTH, WIDTH * 16 // 9
sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .6
sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 96
if WHICH == "all":
    todo = range(total)
elif "/" in WHICH:
    a, n = map(int, WHICH.split("/"))
    todo = range(a, total, n)
else:
    todo = [int(q) for q in WHICH.split(",")]
os.makedirs(OUT, exist_ok=True)
for f in todo:
    q = time.time()
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT, f"{f:05d}.jpg")
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(time.time() - q, 1), flush=True)
