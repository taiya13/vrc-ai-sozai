"""Cat animation authoring: analytic leg IK + procedural generators, keyed per frame."""
import bpy, math
from mathutils import Vector, Matrix, Quaternion, Euler

TAU = math.tau
D = math.radians


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pulse(t, t0, t1):
    """smooth 0->1->0 bump between t0 and t1"""
    if t <= t0 or t >= t1:
        return 0.0
    s = (t - t0) / (t1 - t0)
    return math.sin(math.pi * s) ** 2


def ramp(t, t0, t1):
    """smooth 0->1 transition between t0,t1"""
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return smoothstep((t - t0) / (t1 - t0))


class Rig:
    def __init__(self, arm):
        self.arm = arm
        self.rest = {}      # bone -> matrix_local (armature space rest)
        self.rest_rel = {}  # bone -> parent^-1 @ matrix_local
        self.parent = {}
        for b in arm.data.bones:
            self.rest[b.name] = b.matrix_local.copy()
            self.parent[b.name] = b.parent.name if b.parent else None
            if b.parent:
                self.rest_rel[b.name] = b.parent.matrix_local.inverted() @ b.matrix_local
            else:
                self.rest_rel[b.name] = b.matrix_local.copy()
        self.lengths = {b.name: b.length for b in arm.data.bones}
        self.children = {}
        for b in arm.data.bones:
            self.children.setdefault(self.parent[b.name], []).append(b.name)
        self.prev_q = {}

    def _invalidate(self, bone):
        stack = [bone]
        while stack:
            b = stack.pop()
            self.world.pop(b, None)
            stack.extend(self.children.get(b, []))

    # ---- per-frame state ----
    def begin(self):
        self.basis = {}   # bone -> 4x4 basis matrix
        self.world = {}   # bone -> 4x4 world pose matrix (cache)

    def set_euler(self, bone, x=0, y=0, z=0):
        self.basis[bone] = Euler((D(x), D(y), D(z)), 'XYZ').to_matrix().to_4x4()
        self._invalidate(bone)

    def set_quat(self, bone, q):
        self.basis[bone] = q.to_matrix().to_4x4()
        self._invalidate(bone)

    def set_world(self, bone, W):
        """set basis so bone's world pose matrix equals W"""
        self._invalidate(bone)
        pre = self.world_of(self.parent[bone]) @ self.rest_rel[bone] if self.parent[bone] else self.rest_rel[bone]
        self.basis[bone] = pre.inverted() @ W
        self.world[bone] = W.copy()

    def world_of(self, bone):
        if bone is None:
            return Matrix.Identity(4)
        if bone in self.world:
            return self.world[bone]
        pw = self.world_of(self.parent[bone])
        pre = pw @ self.rest_rel[bone]
        W = pre @ self.basis.get(bone, Matrix.Identity(4))
        self.world[bone] = W
        return W

    def head_pos(self, bone):
        return self.world_of(bone).translation.copy()

    def aim_bone(self, bone, target_dir, twist=None):
        """rotate bone (shortest arc) so its +Y axis points along target_dir (world)."""
        self._invalidate(bone)
        pw = self.world_of(self.parent[bone]) if self.parent[bone] else Matrix.Identity(4)
        pre = pw @ self.rest_rel[bone]
        pre3 = pre.to_3x3()
        y0 = (pre3 @ Vector((0, 1, 0))).normalized()
        q = y0.rotation_difference(target_dir.normalized())
        R_new = q.to_matrix() @ pre3
        basis3 = pre3.inverted() @ R_new
        self.basis[bone] = basis3.to_4x4()
        W = Matrix.Translation(pre.translation) @ R_new.to_4x4()
        self.world[bone] = W

    # ---- leg solvers ----
    def solve_2bone(self, bone1, bone2, target, hint):
        """aim bone1(len L1)+bone2(len L2) so tail of bone2 hits target; bend toward hint."""
        S = self.head_pos(bone1)
        L1, L2 = self.lengths[bone1], self.lengths[bone2]
        d_vec = target - S
        d = max(min(d_vec.length, (L1 + L2) * 0.999), abs(L1 - L2) * 1.001 + 1e-5)
        a = d_vec.normalized()
        h = hint - a * hint.dot(a)
        if h.length < 1e-6:
            h = Vector((0, 0, 1)) - a * a.z
        h.normalize()
        cosA = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
        cosA = max(-1.0, min(1.0, cosA))
        sinA = math.sqrt(max(0.0, 1 - cosA * cosA))
        E = S + a * (L1 * cosA) + h * (L1 * sinA)
        self.aim_bone(bone1, E - S)
        self.aim_bone(bone2, S + a * d - E)
        return S + a * d  # actual wrist/hock position (may differ if clamped)

    def solve_front_leg(self, side, contact, paw_pitch_extra=0.0, scap_swing=0.0):
        """contact: world pos of toe-ground contact; paw_pitch_extra: extra curl (deg)."""
        s = "_L" if side > 0 else "_R"
        # scapula procedural swing (deg, + = shoulder forward)
        self.set_euler("Scapula" + s, x=-scap_swing)
        self.world.pop("Scapula" + s, None)
        # paw direction at pitch
        phi = D(39.0 + paw_pitch_extra)
        Lp = self.lengths["FrontPaw" + s]
        dirp = Vector((0, -math.cos(phi), -math.sin(phi)))
        toe = contact + Vector((0, -0.012, 0.004))
        wrist_t = toe - dirp * Lp
        w = self.solve_2bone("UpperArm" + s, "Forearm" + s, wrist_t, Vector((0, 1, 0)))
        self.aim_bone("FrontPaw" + s, dirp)

    def solve_hind_leg(self, side, contact, foot_pitch_extra=0.0):
        s = "_L" if side > 0 else "_R"
        psi = D(58.0 + foot_pitch_extra)
        Lf = self.lengths["Foot" + s]
        dirf = Vector((0, -math.cos(psi), -math.sin(psi)))
        pawj = contact + Vector((0, 0.004, 0.008))
        hock_t = pawj - dirf * Lf
        self.solve_2bone("Thigh" + s, "Shin" + s, hock_t, Vector((0, -1, 0)))
        self.aim_bone("Foot" + s, dirf)
        # toe: keep roughly flat on ground during stance, curled in swing
        toe_dir = Vector((0, -1, -0.15 - 0.02 * foot_pitch_extra)).normalized()
        self.aim_bone("Toe" + s, toe_dir)

    def set_fk_leg(self, prefix, s, rots):
        """rots: dict bonebase -> (x,y,z) degrees for FK-posed legs."""
        for bb, r in rots.items():
            self.set_euler(bb + s, *r)
            self.world.pop(bb + s, None)

    # ---- body helper ----
    def set_body(self, loc=Vector((0, 0, 0)), pitch=0.0, roll=0.0, yaw=0.0, pivot=None):
        """world-space body transform. pitch: +

 = nose down (rot about X),
        pivot: world point to rotate around (default: Body rest head)."""
        rest = self.rest["Body"]
        R = (Euler((D(pitch), D(roll), D(yaw)), 'XYZ')).to_matrix().to_4x4()
        p = pivot if pivot is not None else rest.translation
        W = Matrix.Translation(Vector(loc) + Vector(p)) @ R @ Matrix.Translation(-Vector(p)) @ rest
        self.set_world("Body", W)

    # ---- keying ----
    def key_frame(self, frame, loc_bones=("Body",)):
        """Key EVERY bone every frame (identity when untouched) so each
        action fully defines the pose — no leakage between clips."""
        pb = self.arm.pose.bones
        ident = Matrix.Identity(4)
        for bn in self.rest:
            b = pb[bn]
            m = self.basis.get(bn, ident)
            q = m.to_quaternion()
            pq = self.prev_q.get(bn)
            if pq and pq.dot(q) < 0:
                q.negate()
            self.prev_q[bn] = q.copy()
            b.rotation_mode = 'QUATERNION'
            b.rotation_quaternion = q
            b.keyframe_insert('rotation_quaternion', frame=frame)
            if bn in loc_bones:
                b.location = m.to_translation()
                b.keyframe_insert('location', frame=frame)


# ------------------------------------------------------------- gait helper

def gait_offset(phase, duty, A, lift):
    """returns (y_offset, z_lift, swing_curl 0..1). y: + is backward (cat faces -Y)."""
    phase = phase % 1.0
    if phase < duty:
        sp = phase / duty
        return (-A + 2 * A * sp, 0.0, 0.0)
    sp = (phase - duty) / (1 - duty)
    o = A - 2 * A * smoothstep(sp)
    return (o, lift * math.sin(math.pi * sp), math.sin(math.pi * sp))


# ------------------------------------------------------------- clip runner

def make_action(arm, name):
    if arm.animation_data is None:
        arm.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    # Blender 5 slotted actions: ensure a slot exists and is assigned
    try:
        slot = act.slots.new(id_type='OBJECT', name=name)
        arm.animation_data.action_slot = slot
    except Exception:
        pass
    return act


def run_clip(arm, rig, name, nframes, framefunc, step=1):
    """framefunc(rig, t) with t = frame/nframes in [0,1]; keys frames 0..nframes (loop closed)."""
    act = make_action(arm, name)
    rig.prev_q = {}
    frames = list(range(0, nframes, step)) + [nframes]
    for f in frames:
        t = 0.0 if f == nframes else f / nframes
        rig.begin()
        framefunc(rig, t, f)
        rig.key_frame(f)
    return act


def push_nla(arm, act, name, end):
    tr = arm.animation_data.nla_tracks.new()
    tr.name = name
    st = tr.strips.new(name, 0, act)
    st.name = name
    st.action_frame_end = end
    tr.mute = True
    arm.animation_data.action = None
