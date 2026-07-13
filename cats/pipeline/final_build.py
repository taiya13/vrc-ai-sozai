"""Full pipeline per cat: import OBJ -> rig -> skin -> 13 clips -> save blend -> export FBX."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import catlib, animlib, cat_clips
from importlib import reload
reload(catlib); reload(animlib); reload(cat_clips)

OBJ = sys.argv[sys.argv.index("--obj") + 1]
NAME = sys.argv[sys.argv.index("--name") + 1]
OUTDIR = sys.argv[sys.argv.index("--outdir") + 1]

ob = catlib.import_and_normalize(OBJ, NAME)
L = catlib.landmarks(ob)
print("landmarks: yF=%.3f yH=%.3f back_hip=%.3f back_chest=%.3f belly=%.3f nose=%s" %
      (L['yF'], L['yH'], L['back_hip'], L['back_chest'], L['belly'], tuple(round(v, 3) for v in L['nose'])))
arm = catlib.build_armature(L, NAME + "_Rig")
catlib.skin(ob, arm)

# material with expected texture filename (Unity can auto-remap on import)
for slot_mat in list(ob.data.materials):
    pass
mat = bpy.data.materials.new(NAME + "_Mat")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
img = bpy.data.images.new(NAME + "_diffuse", 4, 4)
img.filepath = "//" + NAME + "_diffuse.jpg"
img.source = 'FILE'
tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = img
mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
ob.data.materials.clear()
ob.data.materials.append(mat)

bpy.context.scene.render.fps = 30

cats = cat_clips.Cats(arm)
cats.build_all()

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTDIR, NAME + ".blend"))

# ---- FBX export (Unity Generic) ----
# unmute all NLA tracks: the exporter skips muted strips
for tr in arm.animation_data.nla_tracks:
    tr.mute = False
for o in bpy.context.scene.objects:
    o.select_set(o.type in ('MESH', 'ARMATURE'))
fbx_path = os.path.join(OUTDIR, NAME + ".fbx")
bpy.ops.export_scene.fbx(
    filepath=fbx_path,
    use_selection=True,
    object_types={'ARMATURE', 'MESH'},
    apply_unit_scale=True,
    apply_scale_options='FBX_SCALE_ALL',
    use_mesh_modifiers=True,
    add_leaf_bones=False,
    primary_bone_axis='Y',
    secondary_bone_axis='X',
    armature_nodetype='NULL',
    bake_anim=True,
    bake_anim_use_all_bones=True,
    bake_anim_use_nla_strips=True,
    bake_anim_use_all_actions=False,
    bake_anim_force_startend_keying=True,
    bake_anim_step=1.0,
    bake_anim_simplify_factor=0.0,
    path_mode='AUTO',
    embed_textures=False,
)
print("exported", fbx_path, os.path.getsize(fbx_path), "bytes")
