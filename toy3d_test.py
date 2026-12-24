"""Style test: one 3D scene with Blender (pip install bpy). python toy3d_test.py clay|plush out.png SAMPLES WIDTH"""
import bpy, math, sys, random, os
from mathutils import Vector
STYLE, OUT = sys.argv[1], sys.argv[2]
FL = '/home/user/color-race/assets/flags/'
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
PLUSH=STYLE=='plush'
black,_,_,_=mat('black','0b0a10',.12,coat=1); white,_,_,_=mat('white','f7f5f0',.18,coat=1,sss=.1)
mouthm,_,_,_=mat('mouth','3a0f18',.5); tong,_,_,_=mat('tongue','e0566a',.4,sss=.3); brow,_,_,_=mat('brow','1a1214',.7)
tear,tb,_,_=mat('tear','6cc8ff',.05,coat=1,emit=.25)
def flagmat(cc):
    m,b,n,l=mat('f'+cc,None,.55 if not PLUSH else .9,sss=.12 if not PLUSH else 0,coat=.12 if not PLUSH else 0,sheen=0 if not PLUSH else .6,bump=.5 if not PLUSH else 0,scale=3.2)
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); im=n.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(FL+cc+'.png'); im.extension='EXTEND'
    sx=n.new('ShaderNodeSeparateXYZ'); cx=n.new('ShaderNodeCombineXYZ'); l.new(tc.outputs['Object'],sx.inputs[0]); l.new(sx.outputs['X'],cx.inputs['X']); l.new(sx.outputs['Z'],cx.inputs['Y'])
    mp.inputs['Location'].default_value=(.5,.5,0); mp.inputs['Scale'].default_value=(.47,.47,1)
    l.new(cx.outputs[0],mp.inputs[0]); l.new(mp.outputs[0],im.inputs[0]); l.new(im.outputs[0],b.inputs['Base Color']); return m
def ball(cc,x,y,r=1,look=(0,0),mood='sad',turn=0,hat=False):
    e=bpy.data.objects.new('e',None); sc.collection.objects.link(e); kids=[]
    b=sphere((0,0,0),1,flagmat(cc),96); kids.append(b)
    if PLUSH:                                   # no fur under the eyes and the mouth
        g=b.data.vertex_groups if hasattr(b.data,'vertex_groups') else b.vertex_groups; g=b.vertex_groups.new(name='d')
        for v in b.data.vertices:
            p=v.co; d=1
            if p.y<0:
                for ex,ez,rx,rz in ((-.33,.16,.40,.44),(.33,.16,.40,.44),(0,-.42,.27,.21)):
                    if ((p.x-ex)/rx)**2+((p.z-ez)/rz)**2<1: d=0
            g.add([v.index],d,'REPLACE')
        fur(b,.075,6500); b.particle_systems[0].vertex_group_density='d'; b.particle_systems[0].vertex_group_length='d'
    es=.33 if mood!='happy' else .30
    for s in (-1,1):
        ex=s*.33; ez=.16; ey=-math.sqrt(1-ex*ex-ez*ez)+(.02 if PLUSH else .08)
        kids.append(sphere((ex,ey,ez),(es,.17,es*1.12),white))
        px,pz=ex+look[0]*.11,ez+look[1]*.13
        kids.append(sphere((px,ey-.125,pz),(.165,.07,.175),black)); kids.append(sphere((px-.055,ey-.19,pz+.065),.042,mat('hi','ffffff',.1,emit=1.5)[0],24))
        if mood=='sad': a,bv=(ez+.50,ez+.36)
        elif mood=='angry': a,bv=(ez+.32,ez+.46)
        else: a,bv=(ez+.47,ez+.46)
        q=[(s*.14,-.93,a),(s*.33,-.90,(a+bv)/2+.05),(s*.54,-.78,bv)]
        kids.append(tube([q[0],q[0],q[1],q[2],q[2]],.052,brow,[.7,1,1.15,.9,.5]))
        if mood=='sad': kids.append(sphere((s*.44,-.95,-.20),(.075,.05,.12),tear,32))
    if mood=='sad':
        kids.append(sphere((0,-.90,-.42),(.17,.09,.13),mouthm,48)); kids.append(sphere((0,-.945,-.485),(.10,.05,.05),tong,32))
    else:
        kids.append(sphere((0,-.89,-.36),(.25,.09,.17),mouthm,48)); kids.append(sphere((0,-.945,-.45),(.15,.05,.07),tong,32))
    for k in kids: k.parent=e
    e.location=(x,y,r); e.scale=(r,r,r); e.rotation_euler=(0,0,turn); return e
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
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=1.75-.30*k,radius2=.18,depth=1.7,location=(2.35,3.7,1.3+.95*k)); o=put(bpy.context.object,tr); o.modifiers.new('b','BEVEL').width=.12
cols=['ff4040','ffc83a','4ab4ff','ff7ad0']
for k in range(34):
    z=.7+4.4*k/34; a=k*2.4; rr=1.62-.30*z
    if math.sin(a)<.5: sphere((2.35+rr*math.cos(a),3.7+rr*math.sin(a),z),.10,mat('b%d'%k,cols[k%4],.3,emit=9)[0],20)
# fairy lights on the wall
pts=[(-6+i*.6,4.7,8.1-.55*math.sin(math.pi*((i%5)/5))) for i in range(21)]
tube(pts,.02,black)
for i,p in enumerate(pts): sphere((p[0],p[1],p[2]-.12),.10,mat('l%d'%i,'ffcf7a',.3,emit=14)[0],16)
# ---- the box
paper=mat('paper','d92535',.34,coat=.5)[0]; gold=mat('gold','ffc93a',.3,coat=.6,sheen=.3)[0]; inside=mat('in','7a1420',.8)[0]
bx,by,s=-1.12,.45,1.55; t=.07
for dx,dy,sx,sy in ((0,-s/2,s,t),(0,s/2,s,t),(-s/2,0,t,s),(s/2,0,t,s)): cube((bx+dx,by+dy,.78+.1),(sx+t,sy+t if sy==t else sy,1.5),paper,.025)
cube((bx,by,.2),(s,s,.08),inside,.01)
cube((bx,by-s/2-.045,.88),(.34,.05,1.52),gold,.015); cube((bx+s/2+.045,by,.88),(.05,.34,1.52),gold,.015)
lid=[cube((0,0,0),(s+.24,s+.24,.34),paper,.04),cube((0,0,0),(.36,s+.29,.37),gold,.02),cube((0,0,0),(s+.29,.36,.37),gold,.02)]
for sg in (-1,1): lid.append(tube([(0,0,.18),(sg*.25,0,.62),(sg*.72,0,.72),(sg*.78,0,.36),(sg*.3,0,.2),(0,0,.18)],.085,gold))
lid.append(sphere((0,0,.24),(.17,.15,.13),gold,32))
e=bpy.data.objects.new('lid',None); sc.collection.objects.link(e)
for o in lid: o.parent=e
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
e.location=(bx-.1,by-.15,z0); e.rotation_euler=(0,.18,-.25)
# ---- the characters
ball('de',1.16,-.1,1.08,look=(-.75,.55),mood='sad',turn=-.22)
ball('us',2.45,2.3,.66,look=(-.9,.2),mood='happy',turn=-.35); ball('jp',.02,2.3,.86,look=(-.5,.5),mood='happy')
# ---- light
def area(loc,target,size,power,col):
    d=bpy.data.lights.new('a','AREA'); d.size=size; d.energy=power; d.color=rgb(col)[:3]; o=bpy.data.objects.new('a',d); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((3.8,-4.6,7.2),(0,0,1),2.6,620,'ffd2a0'); area((-5.5,-3.5,3.6),(0,0,1.2),4,150,'8fb8ff'); area((-3,3.8,7),(1,0,1),1.6,330,'9fc0ff'); area((3.5,3.2,3),(1,0,1.6),1.2,130,'ffb060')
d=bpy.data.lights.new('p','POINT'); d.energy=70; d.color=(1,.72,.3); d.shadow_soft_size=.3; o=bpy.data.objects.new('p',d); sc.collection.objects.link(o); o.location=(bx,by,1.2)
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; bg=next(x for x in wd.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[0].default_value=(.10,.12,.2,1); bg.inputs[1].default_value=.5
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=(.1,-13.2,3.7); co.rotation_euler=(Vector((0.02,.3,2.75))-Vector(co.location)).to_track_quat('-Z','Y').to_euler()
cam.lens=52; cam.sensor_fit='VERTICAL'; cam.sensor_height=36; cam.dof.use_dof=True; cam.dof.focus_distance=13.0; cam.dof.aperture_fstop=.75; sc.camera=co
sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=int(sys.argv[3]); cy.use_denoising=True; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.03; cy.max_bounces=5; cy.caustics_reflective=False; cy.caustics_refractive=False
sc.render.resolution_x,sc.render.resolution_y=int(sys.argv[4]),int(sys.argv[4])*16//9; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.35
sc.render.filepath=OUT; sc.render.image_settings.file_format='PNG'
import time; q=time.time(); bpy.ops.render.render(write_still=True); print('RENDER',round(time.time()-q,1))
