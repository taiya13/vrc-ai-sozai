"""Cat props: Churu-style treat + nekojarashi (cat teaser) — procedural, Unity-ready FBX.
Scale: meters. Cat is ~0.28m tall; props much smaller. Both props lie on the ground (z=0),
origin at ground center.
"""
import bpy, math, random, sys, os
from mathutils import Vector, Euler

OUT = "/tmp/claude-0/-home-user/332065f6-7523-50ac-9dfd-a640708c8da8/scratchpad/out"
SP = "/tmp/claude-0/-home-user/332065f6-7523-50ac-9dfd-a640708c8da8/scratchpad"

random.seed(7)


def new_mat(name, rgb, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (rgb[0], rgb[1], rgb[2], 1.0)  # viewport/exporter fallback
    return m


def add_cyl(r, depth, loc, rot=(0, 0, 0), scale=(1, 1, 1), verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth,
                                        location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.scale = scale
    return ob


def add_sphere(r, loc, scale=(1, 1, 1), rot=(0, 0, 0), seg=20, ring=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r,
                                         location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.scale = scale
    return ob


def add_cube(loc, scale, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.scale = scale
    return ob


def assign(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)


def join_as(objs, name):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    return ob


def export_fbx(ob, path):
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={'MESH'},
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
        use_mesh_modifiers=True, bake_anim=False, path_mode='AUTO',
        embed_textures=False)
    print("exported", path, os.path.getsize(path))


# ================================================================ Churu
def build_churu():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat_body = new_mat("Churu_Body", (0.95, 0.92, 0.86), rough=0.45)
    mat_accent = new_mat("Churu_Accent", (0.90, 0.45, 0.15), rough=0.5)
    mat_paste = new_mat("Churu_Paste", (0.94, 0.85, 0.63), rough=0.9)

    parts = []
    ry = math.radians(90)
    # tube body (lying along Y, slightly flattened)
    tube = add_cyl(0.014, 0.085, (0, 0, 0.012), rot=(ry, 0, 0), scale=(1, 0.85, 1))
    assign(tube, mat_body); parts.append(tube)
    # rounded rear cap + accent ring near rear
    cap = add_sphere(0.014, (0, 0.0425, 0.012), scale=(1, 0.55, 0.85))
    assign(cap, mat_body); parts.append(cap)
    ring = add_cyl(0.0145, 0.012, (0, 0.030, 0.012), rot=(ry, 0, 0), scale=(1, 0.85, 1))
    assign(ring, mat_accent); parts.append(ring)
    # crimped seal fin at rear
    fin = add_cube((0, 0.055, 0.012), (0.024, 0.011, 0.0028))
    assign(fin, mat_accent); parts.append(fin)
    # torn front tip: small accent collar + paste blob squeezing out
    collar = add_cyl(0.0135, 0.010, (0, -0.044, 0.012), rot=(ry, 0, 0), scale=(1, 0.85, 1))
    assign(collar, mat_accent); parts.append(collar)
    blob = add_sphere(0.0095, (0, -0.056, 0.0135), scale=(0.9, 1.25, 0.8))
    assign(blob, mat_paste); parts.append(blob)
    drip = add_sphere(0.005, (0, -0.066, 0.006), scale=(0.9, 1.3, 0.7))
    assign(drip, mat_paste); parts.append(drip)

    ob = join_as(parts, "Prop_Churu")
    export_fbx(ob, os.path.join(OUT, "Prop_Churu.fbx"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Prop_Churu.blend"))
    return ob


# ================================================================ Nekojarashi
def build_jarashi():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat_rod = new_mat("Jarashi_Rod", (0.55, 0.34, 0.18), rough=0.55)
    mat_grip = new_mat("Jarashi_Grip", (0.85, 0.30, 0.35), rough=0.7)
    mat_fluff = new_mat("Jarashi_Fluff", (0.92, 0.38, 0.55), rough=0.95)
    mat_fluff2 = new_mat("Jarashi_Fluff_White", (0.96, 0.94, 0.92), rough=0.95)
    mat_bell = new_mat("Jarashi_Bell", (0.88, 0.70, 0.25), rough=0.25, metal=0.9)

    parts = []
    ry = math.radians(90)
    # rod lying along Y: grip at +Y, tip at -Y
    rod = add_cyl(0.0035, 0.19, (0, 0.01, 0.0038), rot=(ry, 0, 0), verts=16)
    assign(rod, mat_rod); parts.append(rod)
    grip = add_cyl(0.006, 0.055, (0, 0.085, 0.006), rot=(ry, 0, 0), verts=16)
    assign(grip, mat_grip); parts.append(grip)
    # bell at rod tip
    bell = add_sphere(0.0075, (0, -0.092, 0.0075), seg=16, ring=10)
    assign(bell, mat_bell); parts.append(bell)
    # fluffy tuft: big core + petal ellipsoids fanned out toward -Y
    core_c = Vector((0, -0.122, 0.017))
    core = add_sphere(0.019, core_c, scale=(0.95, 1.45, 0.95))
    assign(core, mat_fluff); parts.append(core)
    n = 10
    for i in range(n):
        ang = (i / n) * math.tau
        rr = 0.011
        off = Vector((math.cos(ang) * rr, -0.010 - random.uniform(0, 0.012),
                      math.sin(ang) * rr * 0.85))
        c = core_c + off
        if c.z < 0.006:
            c.z = 0.006
        tilt_x = math.sin(ang) * 0.55 + random.uniform(-0.15, 0.15)
        tilt_z = -math.cos(ang) * 0.55 + random.uniform(-0.15, 0.15)
        s = add_sphere(0.0105, c, scale=(0.55, 1.7, 0.55),
                       rot=(tilt_x, 0, tilt_z), seg=14, ring=8)
        assign(s, mat_fluff2 if i % 3 == 0 else mat_fluff)
        parts.append(s)
    # a few wispy tips poking further out
    for i in range(4):
        ang = (i / 4.0) * math.tau + 0.4
        c = core_c + Vector((math.cos(ang) * 0.008, -0.028, math.sin(ang) * 0.007 + 0.002))
        if c.z < 0.005:
            c.z = 0.005
        s = add_sphere(0.006, c, scale=(0.45, 1.9, 0.45),
                       rot=(math.sin(ang) * 0.4, 0, -math.cos(ang) * 0.4), seg=12, ring=8)
        assign(s, mat_fluff2 if i % 2 == 0 else mat_fluff)
        parts.append(s)

    ob = join_as(parts, "Prop_NekoJarashi")
    export_fbx(ob, os.path.join(OUT, "Prop_NekoJarashi.fbx"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Prop_NekoJarashi.blend"))
    return ob


# ================================================================ render check
def render_prop(blend, name, dist=0.28):
    sys.path.insert(0, SP)
    import catlib
    from importlib import reload
    reload(catlib)
    bpy.ops.wm.open_mainfile(filepath=blend)
    views = {
        "persp": ((dist * 0.8, -dist * 0.8, dist * 0.55), (0, -0.02, 0.02)),
        "top": ((0.001, -0.02, dist * 1.2), (0, -0.02, 0.0)),
    }
    catlib.render_views(SP + "/renders/prop_" + name, views=views)


which = sys.argv[-1]
if which == "churu":
    build_churu()
    render_prop(os.path.join(OUT, "Prop_Churu.blend"), "churu", dist=0.22)
elif which == "jarashi":
    build_jarashi()
    render_prop(os.path.join(OUT, "Prop_NekoJarashi.blend"), "jarashi", dist=0.32)
print("DONE", which)
