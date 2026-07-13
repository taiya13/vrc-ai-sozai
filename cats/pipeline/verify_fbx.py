import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import catlib

SP = "/tmp/claude-0/-home-user/332065f6-7523-50ac-9dfd-a640708c8da8/scratchpad"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SP + "/out/Cat_12221.fbx")

arms = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
print("armatures:", [a.name for a in arms])
print("meshes:", [(m.name, len(m.data.vertices)) for m in meshes])
arm = arms[0]
print("bones:", len(arm.data.bones))
acts = sorted(a.name for a in bpy.data.actions)
print("actions (%d):" % len(acts), acts)

# check strips/take names + scale
print("arm scale:", arm.scale, "mesh scale:", meshes[0].scale)

# sample walk mid-frame and confirm deformation happens
walk = [a for a in bpy.data.actions if "Walk" in a.name][0]
arm.animation_data_create()
arm.animation_data.action = walk
try:
    arm.animation_data.action_slot = walk.slots[0]
except Exception:
    pass
bpy.context.scene.frame_set(12)
bpy.context.view_layer.update()
# paw world pos at two frames to confirm animation evaluates
pb = arm.pose.bones
for f in (0, 6, 12, 18):
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()
    p = arm.matrix_world @ pb[[b.name for b in arm.data.bones if "FrontPaw" in b.name and "_L" in b.name][0]].tail
    print("frame %d frontpaw_L tail: (%.3f %.3f %.3f)" % (f, p.x, p.y, p.z))
catlib.render_views(SP + "/renders/fbxcheck", views={"persp": ((0.6, -0.6, 0.45), (0, 0.02, 0.16))})
print("OK")
