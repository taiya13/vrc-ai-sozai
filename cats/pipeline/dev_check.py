import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import catlib, animlib, cat_clips
from importlib import reload
reload(catlib); reload(animlib); reload(cat_clips)

SP = "/tmp/claude-0/-home-user/332065f6-7523-50ac-9dfd-a640708c8da8/scratchpad"
bpy.ops.wm.open_mainfile(filepath=SP + "/Cat_12221_rigged.blend")
arm = bpy.data.objects["Cat_12221_Rig"]
bpy.context.scene.render.fps = 30

cats = cat_clips.Cats(arm)
print("k_scap =", cats.k_scap, "C0F =", cats.C0F, "C0H =", cats.C0H)

# which clips + frames to check: "name:frame,frame,..."
specs = sys.argv[sys.argv.index("--check") + 1].split(";")
views = sys.argv[sys.argv.index("--views") + 1].split(",") if "--views" in sys.argv else ["side"]
allviews = {
    "side": ((0.85, 0.0, 0.22), (0, 0.02, 0.16)),
    "front": ((0.12, -0.85, 0.25), (0, 0, 0.18)),
    "persp": ((0.6, -0.6, 0.45), (0, 0.02, 0.16)),
    "rear": ((0.5, 0.75, 0.35), (0, 0.02, 0.16)),
}
names = [s.split(":")[0] for s in specs]
cats.build_all(only=["Cat_" + n for n in names])

for spec in specs:
    n, frames = spec.split(":")
    act = bpy.data.actions["Cat_" + n]
    arm.animation_data.action = act
    try:
        arm.animation_data.action_slot = act.slots[0]
    except Exception:
        pass
    for f in [int(x) for x in frames.split(",")]:
        bpy.context.scene.frame_set(f)
        catlib.render_views(SP + "/renders/chk_%s_f%03d" % (n, f),
                            views={v: allviews[v] for v in views})
print("DONE")
