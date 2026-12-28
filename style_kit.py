"""Building parts for the 3D styles (glass, bricks, clay, paper, neon, balloons) with Blender: pip install bpy, Python 3.13."""
import math
import os
import random

import bpy
from mathutils import Vector
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; random.seed(4); PI = math.pi
def rgb(h):
    v = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in v)+(1,)
def mat(col=None, rough=.5, coat=0, metal=0, sss=0, emit=0, trans=0, bump=0, scale=8, flag=None, fs=.47, dist=.05):
    m = bpy.data.materials.new("m"); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED"); I = b.inputs
    if col: I["Base Color"].default_value = rgb(col)
    I["Roughness"].default_value = rough; I["Coat Weight"].default_value = coat; I["Metallic"].default_value = metal
    I["Subsurface Weight"].default_value = sss; I["Subsurface Radius"].default_value = (.15, .08, .05); I["Transmission Weight"].default_value = trans
    if emit: I["Emission Color"].default_value = rgb(col or "ffffff"); I["Emission Strength"].default_value = emit
    tc = n.new("ShaderNodeTexCoord")
    if bump:
        t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = 5
        u = n.new("ShaderNodeBump"); u.inputs["Strength"].default_value = bump; u.inputs["Distance"].default_value = dist
        l.new(tc.outputs["Object"], t.inputs["Vector"]); l.new(t.outputs["Fac"], u.inputs["Height"]); l.new(u.outputs["Normal"], I["Normal"])
    if flag:
        im = n.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(A+"flags/"+flag+".png", check_existing=True); im.extension = "EXTEND"
        s = n.new("ShaderNodeSeparateXYZ"); c = n.new("ShaderNodeCombineXYZ"); mp = n.new("ShaderNodeMapping")
        l.new(tc.outputs["Object"], s.inputs[0]); l.new(s.outputs["X"], c.inputs["X"]); l.new(s.outputs["Z"], c.inputs["Y"])
        mp.inputs["Location"].default_value = (.5, .5, 0); mp.inputs["Scale"].default_value = (fs, fs, 1)
        l.new(c.outputs[0], mp.inputs[0]); l.new(mp.outputs[0], im.inputs[0]); l.new(im.outputs[0], I["Base Color"])
        if emit: l.new(im.outputs[0], I["Emission Color"])
    return m
def woodmat(c1, c2, rough=.35, sc_=(1, 7, 7), coat=.3, uv=False):
    m = mat(c1, rough, coat); n = m.node_tree.nodes; l = m.node_tree.links; b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = sc_
    t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 1.6; t.inputs["Detail"].default_value = 9; t.inputs["Distortion"].default_value = .6
    r = n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = rgb(c2); r.color_ramp.elements[1].color = rgb(c1); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .68
    l.new(tc.outputs["UV" if uv else "Object"], mp.inputs[0]); l.new(mp.outputs[0], t.inputs[0]); l.new(t.outputs["Fac"], r.inputs[0]); l.new(r.outputs[0], b.inputs["Base Color"]); return m
def put(o, m, smooth=True):
    o.data.materials.append(m)
    if smooth and o.type == "MESH":
        for p in o.data.polygons: p.use_smooth = True
    return o
def sphere(loc, s, m, seg=64, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg//2, location=loc, rotation=rot); o = bpy.context.object
    o.scale = s if isinstance(s, tuple) else (s,)*3; return put(o, m)
def cube(loc, s, m, bev=.04, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = s
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 4
    return put(o, m, False)
def cyl(loc, r, h, m, rot=(0, 0, 0), bev=.02, v=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=v); o = bpy.context.object
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 4
    put(o, m); 
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o
def tube(pts, r, m, cyc=False, prof=None):
    cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"; cu.use_fill_caps = True
    if prof: cu.bevel_mode = "OBJECT"; cu.bevel_object = prof
    else: cu.bevel_depth = r; cu.bevel_resolution = 6
    s = cu.splines.new("NURBS"); s.points.add(len(pts)-1); s.use_endpoint_u = not cyc; s.use_cyclic_u = cyc; s.order_u = 4; s.resolution_u = 24
    for i, p in enumerate(pts): s.points[i].co = (*p, 1)
    o = bpy.data.objects.new("t", cu); sc.collection.objects.link(o); cu.materials.append(m); return o
def poly(pts, half, m, loc, rot=(PI/2, 0, 0), bev=0):
    cu = bpy.data.curves.new("p", "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = half; cu.bevel_depth = bev
    s = cu.splines.new("POLY"); s.points.add(len(pts)-1); s.use_cyclic_u = True
    for q, (x, y) in zip(s.points, pts): q.co = (x, y, 0, 1)
    o = bpy.data.objects.new("p", cu); sc.collection.objects.link(o); cu.materials.append(m); o.location = loc; o.rotation_euler = rot; return o
FONT = bpy.data.fonts.load(A+"font.otf")
def words(s, size, m, loc, depth=.06, bev=.012, rot=(PI/2, 0, 0), res=4):
    cu = bpy.data.curves.new("w", "FONT"); cu.body = s; cu.font = FONT; cu.size = size; cu.extrude = depth; cu.bevel_depth = bev; cu.bevel_resolution = res
    cu.align_x = cu.align_y = "CENTER"; cu.materials.append(m); o = bpy.data.objects.new("w", cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
def area(loc, target, size, power, col="ffffff"):
    d = bpy.data.lights.new("a", "AREA"); d.size = size; d.energy = power; d.color = rgb(col)[:3]; o = bpy.data.objects.new("a", d); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
def world(col, s):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; b = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND"); b.inputs[0].default_value = rgb(col); b.inputs[1].default_value = s
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
def aim(pos, at, lens=50, f=2.0, focus=None):
    co.location = pos; co.rotation_euler = (Vector(at)-Vector(pos)).to_track_quat("-Z", "Y").to_euler(); cam.lens = lens
    cam.dof.use_dof = True; cam.dof.aperture_fstop = f; cam.dof.focus_distance = (Vector(focus or at)-Vector(pos)).length
black = mat("08070c", .1, 1); white = mat("f8f6f2", .15, 1)
def eyes(c, r, look=(0, 0), k=.3, blk=black, wht=white, mouth=True, y=-.86):
    x, yy, z = c
    for s in (-1, 1):
        sphere((x+s*.3*r, yy+y*r, z+.2*r), (k*r, k*.55*r, k*1.15*r), wht, 40)
        sphere((x+(s*.27+look[0]*.12)*r, yy+(y-.13)*r, z+(.2+look[1]*.12)*r), (.15*r, .08*r, .17*r), blk, 24)
        sphere((x+(s*.27+look[0]*.12+.05)*r, yy+(y-.2)*r, z+(.27+look[1]*.12)*r), .04*r, wht, 12)
    if mouth: sphere((x, yy+(y-.02)*r, z-.32*r), (.2*r, .12*r, .13*r), mat("4a0f1a", .4), 24)
def plane(z, m, size=80): bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); return put(bpy.context.object, m)


def render(out, width, samples, fps=30, thr=.03, bounces=5, exposure=.25, ratio=(9, 16)):
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device, cy.samples, cy.use_denoising, cy.use_adaptive_sampling, cy.adaptive_threshold, cy.max_bounces = "CPU", samples, True, True, thr, bounces
    cy.caustics_reflective = cy.caustics_refractive = False
    sc.render.use_persistent_data = True
    sc.render.fps = fps
    sc.render.resolution_x, sc.render.resolution_y = width, width * ratio[1] // ratio[0]
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", exposure
    sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 96
    os.makedirs(out, exist_ok=True)


def frames(which, total):
    """"3/36" = every 36th frame from 3; "5,90" = these."""
    if "/" in which:
        a, n = map(int, which.split("/"))
        return list(range(a, total, n))
    return [int(q) for q in which.split(",")]


def shoot(out, name):
    import time
    q = time.time()
    sc.render.filepath = os.path.join(out, name)
    bpy.ops.render.render(write_still=True)
    print("FRAME", name, round(time.time() - q, 1), flush=True)


def solid():
    """Curves become meshes: Blender sometimes drew a curve (an arm, a brow) as a giant ball in the first picture of a scene."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in [o for o in bpy.data.objects if o.type in ("CURVE", "FONT")]:
        n = bpy.data.objects.new(o.name, bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg))
        sc.collection.objects.link(n)
        n.parent, n.location, n.scale = o.parent, o.location, o.scale
        n.rotation_mode, n.rotation_euler = o.rotation_mode, o.rotation_euler
        n.data.polygons.foreach_set("use_smooth", [o.type == "CURVE"] * len(n.data.polygons))
        bpy.data.objects.remove(o)
