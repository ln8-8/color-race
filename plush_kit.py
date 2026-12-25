"""Plush 3D countryballs with Blender (pip install bpy, Python 3.13): materials, the furry Ball, the Christmas room, light, camera."""
import math
import os
import random

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
FL = os.path.join(HERE, "assets", "flags", "")
PLUSH = True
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
bpy.ops.mesh.primitive_plane_add(size=40,location=(0,5.2,0),rotation=(math.pi/2,0,0)); put(bpy.context.object,mat('wall','3f9a90',.85,bump=.15,scale=14)[0])
cube((0,5.1,.35),(40,.2,.7),mat('skirt','f0e2c8',.5)[0],.04)
# rug
bpy.ops.mesh.primitive_cylinder_add(radius=3.3,depth=.10,location=(0,.4,.05),vertices=128); rug=put(bpy.context.object,mat('rug','d23f38',.95,sheen=.5,bump=1,scale=26)[0]); rug.modifiers.new('b','BEVEL').width=.04
bpy.ops.mesh.primitive_torus_add(major_radius=2.75,minor_radius=.05,location=(0,.4,.10),major_segments=128); put(bpy.context.object,mat('rugl','ffd98a',.95,sheen=.6)[0])
# window: night, snow on the sill, falling snow
WX,WZ=-2.35,3.55
cube((WX,5.05,WZ),(2.3,.12,2.3),mat('sky','2a4aa8',.4,emit=.7)[0],.02)
fr=mat('frame','fff4e0',.5)[0]
for x in (-1.15,0,1.15): cube((WX+x,4.95,WZ),(.14,.2,2.4),fr,.03)
for z in (-1.15,0,1.15): cube((WX,4.94,WZ+z),(2.45,.2,.14),fr,.03)
snowm=mat('snow','ffffff',.8,sss=.2,emit=.35)[0]
for x,w in ((-.85,.42),(-.2,.55),(.55,.6)): sphere((WX+x,4.9,WZ-1.03),(w,.12,.20),snowm,32)
flakes=[sphere((0,0,0),.045,snowm,12) for _ in range(16)]
def snowfall(t):
    for k,o in enumerate(flakes): o.location=(WX-1.0+2.0*((k*.381)%1)+.07*math.sin(t*2+k),4.93,WZ+1.05-2.1*((k*.277+t*.22)%1))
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
sphere((2.95,3.7,6.1),.24,mat('star','ffd23a',.3,emit=5)[0],24)
for x,y,q,c in ((1.75,3.1,.62,'2f7bff'),(2.45,2.55,.78,'ffb52e'),(3.1,2.2,.6,'e84aa8')):     # gifts under the tree
    cube((x,y,q/2),(q,q,q),mat('g'+c,c,.4,coat=.4)[0],.03); cube((x,y,q/2),(q*.2,q*1.03,q*1.03),mat('gw'+c,'fff4e0',.4)[0],.01)
# ---- light
def area(loc,target,size,power,col):
    d=bpy.data.lights.new('a','AREA'); d.size=size; d.energy=power; d.color=rgb(col)[:3]; o=bpy.data.objects.new('a',d); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((3.8,-4.6,7.2),(0,0,1),2.8,820,'ffd2a0'); area((-5.5,-3.5,3.6),(0,0,1.2),4,330,'c8dcff'); area((-3,3.8,7),(1,0,1),1.6,330,'9fc0ff'); area((3.5,3.2,3),(1,0,1.6),1.2,130,'ffb060')
d=bpy.data.lights.new('p','POINT'); d.energy=70; d.color=(1,.72,.3); d.shadow_soft_size=.3; o=bpy.data.objects.new('p',d); sc.collection.objects.link(o); o.location=(-1.1,.45,1.2); glowlamp=o
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; bg=next(x for x in wd.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=(.10,.12,.2,1); bg.inputs[1].default_value=1.5
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); cam.lens=52; cam.sensor_fit='VERTICAL'; cam.sensor_height=36; cam.dof.use_dof=True; cam.dof.aperture_fstop=.9; sc.camera=co


def aim(pos, at, focus=0.0):
    """The camera: where it stands and what it looks at."""
    co.location = pos
    co.rotation_euler = (Vector(at) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam.dof.focus_distance = focus or abs(pos[1])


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


FONT = bpy.data.fonts.load(os.path.join(HERE, "assets", "font.otf"))
PI = math.pi


def words(s, size, m, depth=.03):
    cu = bpy.data.curves.new("w", "FONT")
    cu.body, cu.font, cu.size, cu.extrude, cu.bevel_depth, cu.bevel_resolution = s, FONT, size, depth, .012, 3
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.materials.append(m)
    o = bpy.data.objects.new("w", cu)
    sc.collection.objects.link(o)
    o.rotation_euler = PI / 2, 0, 0
    return o


def cyl(loc, r, h, m, rot=(0, 0, 0), bev=.02):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=64)
    o = bpy.context.object
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = bev, 4
    return put(o, m)


def group(*parts):
    e = empty()
    for p in parts:
        p.parent = e
    return e


def show(root, on):
    for o in (root, *root.children_recursive):
        o.hide_render = not on


def profile(pts, half, bevel, m):
    cu = bpy.data.curves.new("p", "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.bevel_resolution = "2D", "BOTH", half, bevel, 6
    s = cu.splines.new("BEZIER")
    s.bezier_points.add(len(pts) - 1)
    s.use_cyclic_u = True
    for p, (x, y) in zip(s.bezier_points, pts):
        p.co, p.handle_left_type, p.handle_right_type = (x, y, 0), "AUTO", "AUTO"
    s.resolution_u = 12
    cu.materials.append(m)
    o = bpy.data.objects.new("p", cu)
    sc.collection.objects.link(o)
    o.rotation_euler = PI / 2, 0, 0
    return o
