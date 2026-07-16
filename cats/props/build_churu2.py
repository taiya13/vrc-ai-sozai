"""Flat stick-pouch Churu with the label texture UV-mapped on top. Unity-ready FBX."""
import bpy, bmesh, math, os, sys
from mathutils import Vector

OUT = "/tmp/claude-0/-home-user/332065f6-7523-50ac-9dfd-a640708c8da8/scratchpad/out"
SP = "/tmp/claude-0/-home-user/332065f6-7523-50ac-9dfd-a640708c8da8/scratchpad"
TEX = os.path.join(OUT, "Prop_Churu_Albedo.png")

# stick pouch dims (meters): ~13cm long, 3cm wide, ~1.1cm thick
LEN = 0.132   # along Y
WID = 0.030   # along X
THK = 0.011   # along Z (puffed)
NX, NY = 10, 40

bpy.ops.wm.read_factory_settings(use_empty=True)

# ---- build puffed top sheet as a grid ----
mesh = bpy.data.meshes.new("Prop_Churu")
obj = bpy.data.objects.new("Prop_Churu", mesh)
bpy.context.scene.collection.objects.link(obj)
bm = bmesh.new()

verts = [[None] * (NY + 1) for _ in range(NX + 1)]
uvlayer = bm.loops.layers.uv.new("UVMap")

def puff(u, v):
    # u,v in 0..1 ; dome that is fuller in the middle, flat toward crimped ends
    ex = math.sin(math.pi * u)          # 0 at side edges, 1 center
    ey = math.sin(math.pi * min(max(v, 0), 1)) ** 0.6
    return ex * ey

for i in range(NX + 1):
    for j in range(NY + 1):
        u = i / NX
        v = j / NY
        x = (u - 0.5) * WID
        y = (v - 0.5) * LEN
        z = THK * 0.5 * puff(u, v)
        verts[i][j] = bm.verts.new((x, y, z + THK * 0.5))
bm.verts.ensure_lookup_table()

faces = []
for i in range(NX):
    for j in range(NY):
        vs = [verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]]
        f = bm.faces.new(vs)
        faces.append((f, i, j))

# UV: map label so its long axis runs along the pouch length (Y).
# Texture is 1400x340 (wide). Put texture-x along pouch-Y, texture-y along pouch-X.
for f, i, j in faces:
    for lp in f.loops:
        vco = lp.vert.co
        vv = (vco.y / LEN) + 0.5     # 0..1 along length
        uu = 0.5 - (vco.x / WID)     # 0..1 across width (flip this axis: un-mirror & upright)
        lp[uvlayer].uv = (vv, uu)

bm.normal_update()
bm.to_mesh(mesh)
bm.free()

# solidify for thickness (bottom shell)
solid = obj.modifiers.new("Solid", 'SOLIDIFY')
solid.thickness = THK * 0.85
solid.offset = 1.0
bpy.context.view_layer.objects.active = obj
bpy.ops.object.modifier_apply(modifier="Solid")
# gentle bevel on long side edges for a soft pouch look
bev = obj.modifiers.new("Bevel", 'BEVEL')
bev.width = 0.0022
bev.segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
bpy.ops.object.shade_smooth()

# ---- textured material on the body ----
img = bpy.data.images.load(TEX)
mat = bpy.data.materials.new("Churu_Label")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes.get("Principled BSDF")
bsdf.inputs["Roughness"].default_value = 0.4
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
mat.diffuse_color = (0.8, 0.13, 0.13, 1)
obj.data.materials.append(mat)

# ---- crimped seal fins at both Y ends (plain red) ----
matred = bpy.data.materials.new("Churu_Seal")
matred.use_nodes = True
matred.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.66, 0.11, 0.12, 1)
matred.diffuse_color = (0.66, 0.11, 0.12, 1)

def crimp(y, name):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, y, THK * 0.5))
    fin = bpy.context.active_object
    fin.scale = (WID * 1.05, 0.010, THK * 0.55)
    bpy.ops.object.transform_apply(scale=True)
    # notch the outer edge for a "crimped/torn" fringe
    bm2 = bmesh.new(); bm2.from_mesh(fin.data)
    bmesh.ops.bevel(bm2, geom=bm2.edges[:], offset=0.0012, segments=1,
                    affect='EDGES', profile=0.5, clamp_overlap=True)
    bm2.to_mesh(fin.data); bm2.free()
    fin.data.materials.append(matred)
    fin.name = name
    return fin

f1 = crimp(LEN * 0.5 + 0.004, "Seal_A")
f2 = crimp(-LEN * 0.5 - 0.004, "Seal_B")

# join all
for o in bpy.context.scene.objects:
    o.select_set(o in (obj, f1, f2))
bpy.context.view_layer.objects.active = obj
bpy.ops.object.join()
obj = bpy.context.active_object
obj.name = "Prop_Churu"
obj.data.name = "Prop_Churu"

# drop so lowest z = 0, origin to bottom-center
mn = min((obj.matrix_world @ v.co).z for v in obj.data.vertices)
obj.location.z -= mn
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.context.scene.cursor.location = (0, 0, 0)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

# save texture into blend dir & export FBX with embedded texture
img.filepath_raw = TEX
fbx = os.path.join(OUT, "Prop_Churu.fbx")
for o in bpy.context.scene.objects:
    o.select_set(o == obj)
bpy.ops.export_scene.fbx(
    filepath=fbx, use_selection=True, object_types={'MESH'},
    apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
    use_mesh_modifiers=True, bake_anim=False, path_mode='COPY',
    embed_textures=True)
print("exported", fbx, os.path.getsize(fbx))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Prop_Churu.blend"))

# render check
sys.path.insert(0, SP)
import catlib
from importlib import reload
reload(catlib)
views = {
    "persp": ((0.16, -0.14, 0.11), (0, 0, 0.01)),
    "top": ((0.001, 0.0, 0.26), (0, 0, 0.0)),
    "persp2": ((-0.13, -0.15, 0.09), (0, 0, 0.01)),
}
catlib.render_views(SP + "/renders/churu2", views=views)
print("DONE")
