"""Shared library: import cat OBJ, extract landmarks, build rig, skin, render checks."""
import bpy, math
from mathutils import Vector, Matrix, Quaternion

SCALE = 0.01  # cm -> m

# ---------------------------------------------------------------- mesh prep

def import_and_normalize(obj_path, name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=obj_path, forward_axis='Y', up_axis='Z')
    ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    ob.name = name
    ob.data.name = name

    vs = [v.co for v in ob.data.vertices]
    zmin = min(v.z for v in vs)
    # paw contact verts to find y midpoint
    low = [v for v in vs if v.z < zmin + 2.0]
    ylow = sorted(v.y for v in low)
    # front cluster = lowest y contact, hind = highest y contact
    yf = sum(y for y in ylow if y < (ylow[0]+ylow[-1])/2)/max(1,len([y for y in ylow if y < (ylow[0]+ylow[-1])/2]))
    yh = sum(y for y in ylow if y >= (ylow[0]+ylow[-1])/2)/max(1,len([y for y in ylow if y >= (ylow[0]+ylow[-1])/2]))
    ymid = (yf + yh) / 2
    # normalize: paw midpoint -> y 0, ground -> z 0, scale to meters
    T = Matrix.Translation(Vector((0, -ymid, -zmin)))
    S = Matrix.Scale(SCALE, 4)
    ob.data.transform(S @ T)
    ob.data.update()
    return ob


def landmarks(ob):
    """Extract skeleton landmark positions from normalized mesh (meters)."""
    vs = [v.co.copy() for v in ob.data.vertices]
    L = {}
    ymin = min(v.y for v in vs); ymax = max(v.y for v in vs)
    zmax = max(v.z for v in vs)
    L['nose'] = centroid([v for v in vs if v.y < ymin + 0.012])
    L['ymin'], L['ymax'], L['zmax'] = ymin, ymax, zmax

    # paw contact patches
    contact = [v for v in vs if v.z < 0.02]
    ysplit = (min(v.y for v in contact) + max(v.y for v in contact)) / 2
    fr = [v for v in contact if v.y < ysplit]
    hi = [v for v in contact if v.y >= ysplit]
    L['fpaw_l'] = centroid([v for v in fr if v.x > 0.004])
    L['fpaw_r'] = centroid([v for v in fr if v.x < -0.004])
    L['hpaw_l'] = centroid([v for v in hi if v.x > 0.004])
    L['hpaw_r'] = centroid([v for v in hi if v.x < -0.004])
    yF = (L['fpaw_l'].y + L['fpaw_r'].y) / 2
    yH = (L['hpaw_l'].y + L['hpaw_r'].y) / 2
    L['yF'], L['yH'] = yF, yH

    # back profile: max z in slices (excluding tail/head by narrow width test)
    def slice_verts(y0, y1):
        return [v for v in vs if y0 <= v.y < y1]

    def back_z(y):
        sl = slice_verts(y - 0.01, y + 0.01)
        return max(v.z for v in sl) if sl else 0.26

    L['back_hip'] = back_z(yH - 0.01)
    L['back_chest'] = back_z(yF + 0.04)
    L['back_mid'] = back_z((yF + yH) / 2)
    # belly: min z in mid band (no legs there)
    band = [v for v in vs if yF + 0.055 < v.y < yH - 0.055]
    L['belly'] = min(v.z for v in band) if band else 0.12

    # ears: top verts in head region
    headv = [v for v in vs if v.y < yF - 0.02]
    ztope = max(v.z for v in headv)
    ears = [v for v in headv if v.z > ztope - 0.02]
    L['ear_l'] = centroid([v for v in ears if v.x > 0])
    L['ear_r'] = centroid([v for v in ears if v.x < 0])
    # skull center: dense region behind nose
    sk = [v for v in vs if ymin + 0.02 < v.y < ymin + 0.06 and v.z > 0.22]
    L['skull'] = centroid(sk)

    # tail: narrow slices at rear
    tail_pts = []
    n = 14
    ty0 = yH + 0.035
    for i in range(n):
        y0 = ty0 + (ymax - ty0) * i / n
        y1 = ty0 + (ymax - ty0) * (i + 1) / n
        sl = [v for v in vs if y0 <= v.y < y1 and v.z > 0.14]
        if not sl:
            continue
        xw = max(v.x for v in sl) - min(v.x for v in sl)
        if xw < 0.06:
            tail_pts.append(centroid(sl))
    L['tail_pts'] = tail_pts
    return L


def centroid(vlist):
    return sum(vlist, Vector()) / len(vlist) if vlist else Vector()


# ---------------------------------------------------------------- armature

def build_armature(L, name="CatRig"):
    yF, yH = L['yF'], L['yH']
    bk_hip, bk_chest = L['back_hip'], L['back_chest']
    nose, skull = L['nose'], L['skull']

    spine_z_rear = bk_hip - 0.035
    spine_z_front = bk_chest - 0.04

    p_pelvis = Vector((0, yH + 0.005, spine_z_rear))
    p_chest = Vector((0, yF + 0.012, spine_z_front + 0.005))
    p_neckb = Vector((0, yF - 0.032, spine_z_front))
    p_smid = (p_pelvis + p_chest) / 2 + Vector((0, 0, 0.008))
    p_s1 = (p_pelvis + p_smid) / 2 + Vector((0, 0, 0.004))
    p_headb = skull + Vector((0, 0.028, -0.012))
    p_headend = nose + Vector((0, 0.02, 0.008))
    p_jaw = skull + Vector((0, 0.008, -0.030))
    p_jawend = nose + Vector((0, 0.006, -0.024))

    tp = L['tail_pts']
    tail_chain = [tp[0]] + [tp[int(len(tp)*i/5)] for i in range(1, 5)] + [tp[-1]]

    bones = []  # (name, head, tail, parent)
    A = bones.append
    A(("Root", Vector((0, 0.05, 0)), Vector((0, -0.07, 0)), None))
    A(("Body", Vector((0, 0.02, spine_z_rear - 0.01)), Vector((0, 0.02, spine_z_rear + 0.07)), "Root"))
    A(("Pelvis", p_pelvis, p_pelvis + Vector((0, 0.045, -0.02)), "Body"))
    A(("Spine1", p_pelvis, p_s1, "Pelvis"))
    A(("Spine2", p_s1, p_smid, "Spine1"))
    A(("Spine3", p_smid, p_chest, "Spine2"))
    A(("Chest", p_chest, p_neckb, "Spine3"))
    A(("Neck", p_neckb, p_headb, "Chest"))
    A(("Head", p_headb, p_headend, "Neck"))
    A(("Jaw", p_jaw, p_jawend, "Head"))
    for s, sn in (("_L", 1), ("_R", -1)):
        et = L['ear_l'] if sn > 0 else L['ear_r']
        eh = et + (skull - et) * 0.45
        A(("Ear" + s, eh, et + Vector((0, 0, 0.004)), "Head"))
    prev = None
    for i in range(5):
        A(("Tail%d" % (i + 1), tail_chain[i], tail_chain[i + 1], prev or "Pelvis"))
        prev = "Tail%d" % (i + 1)

    # legs
    for s, sn in (("_L", 1), ("_R", -1)):
        fp = L['fpaw_l'] if sn > 0 else L['fpaw_r']
        xF = fp.x
        wrist = Vector((xF, fp.y + 0.012, 0.042))
        elbow = Vector((xF, yF + 0.022, 0.135))
        shoulder = Vector((xF * 0.85, yF + 0.005, 0.192))
        scap = Vector((xF * 0.6, yF + 0.030, bk_chest - 0.035))
        toe = Vector((xF, fp.y - 0.032, 0.006))
        A(("Scapula" + s, scap, shoulder, "Chest"))
        A(("UpperArm" + s, shoulder, elbow, "Scapula" + s))
        A(("Forearm" + s, elbow, wrist, "UpperArm" + s))
        A(("FrontPaw" + s, wrist, toe, "Forearm" + s))

        hp = L['hpaw_l'] if sn > 0 else L['hpaw_r']
        xH = hp.x
        hip = Vector((xH * 0.8, yH - 0.008, bk_hip - 0.075))
        knee = Vector((xH, yH - 0.030, 0.105))
        hock = Vector((xH, yH + 0.030, 0.048))
        hpaw = Vector((xH, hp.y + 0.010, 0.012))
        htoe = Vector((xH, hp.y - 0.028, 0.005))
        A(("Thigh" + s, hip, knee, "Pelvis"))
        A(("Shin" + s, knee, hock, "Thigh" + s))
        A(("Foot" + s, hock, hpaw, "Shin" + s))
        A(("Toe" + s, hpaw, htoe, "Foot" + s))

    arm_data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones
    made = {}
    for bn, h, t, par in bones:
        b = eb.new(bn)
        b.head, b.tail = h, t
        b.roll = 0.0
        if par:
            b.parent = made[par]
        made[bn] = b
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm


# ---------------------------------------------------------------- skinning

def skin(mesh_ob, arm):
    # Bone heat fails on this mesh (intersecting shells: eyes etc.).
    # Workaround: voxel-remesh a watertight proxy, heat-skin the proxy,
    # then transfer weights back to the original mesh.
    proxy = mesh_ob.copy()
    proxy.data = mesh_ob.data.copy()
    proxy.name = "WeightProxy"
    bpy.context.scene.collection.objects.link(proxy)
    rm = proxy.modifiers.new("Remesh", 'REMESH')
    rm.mode = 'VOXEL'
    rm.voxel_size = 0.005
    bpy.context.view_layer.objects.active = proxy
    bpy.ops.object.modifier_apply(modifier="Remesh")
    print("proxy verts:", len(proxy.data.vertices))

    for o in bpy.context.scene.objects:
        o.select_set(False)
    proxy.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    nz = sum(1 for v in proxy.data.vertices if sum(g.weight for g in v.groups) > 0.05)
    print("proxy weighted verts: %d / %d" % (nz, len(proxy.data.vertices)))

    # transfer weights proxy -> original
    for o in bpy.context.scene.objects:
        o.select_set(False)
    mesh_ob.select_set(True)
    bpy.context.view_layer.objects.active = mesh_ob
    dt = mesh_ob.modifiers.new("DT", 'DATA_TRANSFER')
    dt.object = proxy
    dt.use_vert_data = True
    dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'POLYINTERP_NEAREST'
    dt.layers_vgroup_select_src = 'ALL'
    bpy.ops.object.datalayout_transfer(modifier="DT")
    bpy.ops.object.modifier_apply(modifier="DT")

    # remove proxy, parent original to armature (without recomputing weights)
    bpy.data.objects.remove(proxy, do_unlink=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    mesh_ob.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_NAME')  # keeps existing groups
    # ARMATURE_NAME creates empty groups only for missing ones; modifier added

    # fix unweighted verts: bind to nearest bone segment
    bone_segs = []
    for b in arm.data.bones:
        if b.name == "Root":
            continue
        bone_segs.append((b.name, b.head_local.copy(), b.tail_local.copy()))
    vg = mesh_ob.vertex_groups
    fixed = 0
    for v in mesh_ob.data.vertices:
        tot = sum(g.weight for g in v.groups)
        if tot > 0.05:
            continue
        p = v.co
        best, bd = None, 1e9
        for bn, h, t in bone_segs:
            d = dist_point_seg(p, h, t)
            if d < bd:
                bd, best = d, bn
        if best:
            if best not in vg:
                grp = vg.new(name=best)
            vg[best].add([v.index], 1.0, 'REPLACE')
            fixed += 1
    print("skin: fixed %d unweighted verts" % fixed)

    # limit to 4 influences + normalize (Unity)
    bpy.context.view_layer.objects.active = mesh_ob
    bpy.ops.object.vertex_group_limit_total(limit=4)
    bpy.ops.object.vertex_group_normalize_all(lock_active=False)


def dist_point_seg(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (p - (a + ab * t)).length


# ---------------------------------------------------------------- render check

def setup_render(res=(640, 512)):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 24
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.cycles.device = 'CPU'
    if not any(o.type == 'LIGHT' for o in sc.objects):
        ld = bpy.data.lights.new("Sun", 'SUN')
        ld.energy = 4
        lo = bpy.data.objects.new("Sun", ld)
        lo.rotation_euler = (math.radians(50), math.radians(15), math.radians(30))
        sc.collection.objects.link(lo)
        ld2 = bpy.data.lights.new("Fill", 'SUN')
        ld2.energy = 1.5
        lo2 = bpy.data.objects.new("Fill", ld2)
        lo2.rotation_euler = (math.radians(60), 0, math.radians(200))
        sc.collection.objects.link(lo2)
    cam = bpy.data.objects.get("CheckCam")
    if not cam:
        cd = bpy.data.cameras.new("CheckCam")
        cam = bpy.data.objects.new("CheckCam", cd)
        sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def aim_camera(cam, loc, target):
    cam.location = loc
    d = (Vector(target) - Vector(loc)).normalized()
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def render_views(prefix, frame=None, views=None):
    sc = bpy.context.scene
    if frame is not None:
        sc.frame_set(frame)
    cam = setup_render()
    if views is None:
        views = {
            "side": ((0.85, 0.0, 0.22), (0, 0.02, 0.16)),
            "front": ((0.12, -0.85, 0.25), (0, 0, 0.18)),
            "persp": ((0.6, -0.6, 0.45), (0, 0.02, 0.16)),
        }
    for vn, (loc, tgt) in views.items():
        aim_camera(cam, loc, tgt)
        sc.render.filepath = prefix + "_" + vn + ".png"
        bpy.ops.render.render(write_still=True)
        print("rendered", sc.render.filepath)
