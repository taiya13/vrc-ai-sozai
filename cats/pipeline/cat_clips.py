"""The 13 cat clips. All loops close exactly (frame N == frame 0)."""
import math
from mathutils import Vector
from animlib import Rig, gait_offset, smoothstep, pulse, ramp, run_clip, push_nla, D

TAU = math.tau
S = math.sin


class Cats:
    """Holds rig + landmark-derived constants; provides all clip generators."""

    def __init__(self, arm):
        self.arm = arm
        self.rig = Rig(arm)
        bd = arm.data.bones
        tf = bd["FrontPaw_L"].tail_local
        th = bd["Foot_L"].tail_local
        self.C0F = Vector((tf.x, tf.y + 0.012, 0.0))
        self.C0H = Vector((th.x, th.y - 0.004, 0.0))
        # scapula swing sign: positive swing should move shoulder forward (-Y)
        r = self.rig
        r.begin()
        s0 = r.head_pos("UpperArm_L").y
        r.begin()
        r.set_euler("Scapula_L", x=-10)
        s1 = r.head_pos("UpperArm_L").y
        self.k_scap = 1.0 if s1 < s0 else -1.0

    # -------- shared building blocks --------
    def plant_all(self, r, fp=0.0, hp=0.0, dyF=0.0, dyH=0.0, spread=0.0):
        """all four feet planted at rest contacts (with optional y shift/spread)."""
        for sd in (1, -1):
            cf = Vector((sd * (abs(self.C0F.x) + spread), self.C0F.y + dyF, 0))
            ch = Vector((sd * (abs(self.C0H.x) + spread), self.C0H.y + dyH, 0))
            r.solve_front_leg(sd, cf, paw_pitch_extra=fp)
            r.solve_hind_leg(sd, ch, foot_pitch_extra=hp)

    def breathing(self, r, t, cycles, amp=1.2):
        r.set_euler("Spine2", x=amp * S(TAU * cycles * t))

    def tail_relax(self, r, t, cycles=1.0, amp=7.0, up=4.0, phase=0.0):
        for i in range(5):
            r.set_euler("Tail%d" % (i + 1),
                        x=up if i == 0 else up * 0.3,
                        z=amp * S(TAU * cycles * t - i * 0.8 + phase))

    def ear_flick(self, r, t, tl=None, tr=None):
        xl = xr = 0.0
        yl = yr = 0.0
        if tl is not None:
            p = pulse(t, tl, tl + 0.05)
            yl = -35 * p
        if tr is not None:
            p = pulse(t, tr, tr + 0.05)
            yr = 35 * p
        r.set_euler("Ear_L", y=yl)
        r.set_euler("Ear_R", y=yr)

    # ================= 0 IDLE =================
    def idle(self, r, t, f):
        b = 0.0015 * S(TAU * 2 * t)
        sway = 0.003 * S(TAU * t)
        r.set_body(loc=(sway, 0, b))
        self.breathing(r, t, 8)
        r.set_euler("Spine3", x=0.6 * S(TAU * 8 * t + 0.5))
        # head slow drift
        r.set_euler("Neck", x=2.0 * S(TAU * t + 1.0), z=2.5 * S(TAU * t))
        r.set_euler("Head", x=-1.5 * S(TAU * t + 1.5), z=4.0 * S(TAU * 2 * t + 0.7))
        self.tail_relax(r, t, cycles=2, amp=9, up=5)
        # tail tip flick around t=0.58
        p = pulse(t, 0.55, 0.66)
        r.set_euler("Tail4", x=6 + 18 * p, z=9 * S(TAU * 2 * t - 3 * 0.8) + 12 * p * S(TAU * 6 * t))
        r.set_euler("Tail5", x=4 + 22 * p, z=9 * S(TAU * 2 * t - 4 * 0.8) - 10 * p * S(TAU * 6 * t))
        self.ear_flick(r, t, tl=0.28, tr=0.75)
        self.plant_all(r)

    # ================= 1 WALK =================
    # in-place stride: v = 2*A / (duty*T) = 2*0.065 / (0.6*0.8s) = 0.271 m/s
    WALK_SPEED = 0.271  # m/s — move the cat's transform at this speed while Walk plays

    def walk(self, r, t, f):
        # 軽やかな足取り: 左右の揺れ(sway/roll/yaw)は控えめ、足はしっかり上げる
        duty, A, lift = 0.6, 0.065, 0.042
        ph = {"LH": 0.0, "LF": 0.25, "RH": 0.5, "RF": 0.75}
        bob = 0.003 * S(TAU * 2 * t + 0.6)
        sway = 0.0016 * S(TAU * t + 0.25)
        r.set_body(loc=(sway, 0, -0.001 + bob),
                   pitch=0.6 * S(TAU * 2 * t), roll=0.5 * S(TAU * t + 1.8), yaw=0.7 * S(TAU * t))
        r.set_euler("Pelvis", z=1.4 * S(TAU * t))
        r.set_euler("Spine2", z=-0.7 * S(TAU * t), x=0.4 * S(TAU * 2 * t))
        r.set_euler("Chest", z=-0.9 * S(TAU * t))
        r.set_euler("Neck", x=1.2 * S(TAU * 2 * t + 1.2), z=-0.7 * S(TAU * t))
        r.set_euler("Head", x=-1.2 * S(TAU * 2 * t + 1.2), z=0.5 * S(TAU * t))
        for i in range(5):
            r.set_euler("Tail%d" % (i + 1), x=(10 if i == 0 else 3) + 1.5 * S(TAU * 2 * t - i),
                        z=6 * S(TAU * t - i * 0.9))
        r.set_euler("Ear_L", x=2 * S(TAU * 2 * t))
        r.set_euler("Ear_R", x=2 * S(TAU * 2 * t + 0.4))
        for name, sd, hind in (("LF", 1, 0), ("RF", -1, 0), ("LH", 1, 1), ("RH", -1, 1)):
            o, zl, curl = gait_offset(t + ph[name], duty, A, lift)
            if hind:
                c = Vector((sd * abs(self.C0H.x), self.C0H.y + o, zl))
                r.solve_hind_leg(sd, c, foot_pitch_extra=14 * curl)
            else:
                c = Vector((sd * abs(self.C0F.x), self.C0F.y + o, zl))
                r.solve_front_leg(sd, c, paw_pitch_extra=24 * curl,
                                  scap_swing=self.k_scap * 9 * (-o / A))

    # ================= 4 FLEE (gallop) =================
    # v = 2*0.105 / (0.34*0.4s) = 1.54 m/s
    FLEE_SPEED = 1.54  # m/s — transform speed while Flee plays

    def flee(self, r, t, f):
        duty, A, lift = 0.34, 0.105, 0.07
        ph = {"LH": 0.0, "RH": 0.12, "LF": 0.52, "RF": 0.64}
        bob = 0.018 * S(TAU * t + 2.2)
        r.set_body(loc=(0, 0, -0.006 + bob), pitch=-6 * S(TAU * t + 0.5))
        gather = S(TAU * t)  # spine flex/extend
        r.set_euler("Pelvis", x=-9 * gather)
        r.set_euler("Spine1", x=-7 * gather)
        r.set_euler("Spine2", x=-9 * gather)
        r.set_euler("Spine3", x=-7 * gather)
        r.set_euler("Chest", x=-5 * gather)
        r.set_euler("Neck", x=-14 + 3 * S(TAU * t))
        r.set_euler("Head", x=6 - 3 * S(TAU * t))
        r.set_euler("Ear_L", y=-30, x=-10)
        r.set_euler("Ear_R", y=30, x=-10)
        for i in range(5):
            r.set_euler("Tail%d" % (i + 1), x=(4 if i == 0 else 2) + 4 * S(TAU * t - i * 0.5))
        for name, sd, hind in (("LF", 1, 0), ("RF", -1, 0), ("LH", 1, 1), ("RH", -1, 1)):
            o, zl, curl = gait_offset(t + ph[name], duty, A, lift)
            if hind:
                c = Vector((sd * abs(self.C0H.x), self.C0H.y + o, zl))
                r.solve_hind_leg(sd, c, foot_pitch_extra=20 * curl)
            else:
                c = Vector((sd * abs(self.C0F.x), self.C0F.y + o, zl))
                r.solve_front_leg(sd, c, paw_pitch_extra=30 * curl,
                                  scap_swing=self.k_scap * 14 * (-o / A))

    # ================= 11 SIT =================
    def sit_base(self, r, w=1.0, breathe=(0.0, 0.0)):
        """w: blend 0(stand)->1(sit). Hips drop to ground, spine curls up."""
        t, cyc = breathe
        br = 1.0 * S(TAU * cyc * t) * w
        r.set_body(loc=(0, 0.018 * w, -0.132 * w))
        r.set_euler("Pelvis", x=-18 * w)
        r.set_euler("Spine1", x=-8 * w)
        r.set_euler("Spine2", x=-8 * w + br)
        r.set_euler("Spine3", x=-8 * w)
        r.set_euler("Chest", x=-8 * w)
        r.set_euler("Neck", x=16 * w)
        r.set_euler("Head", x=46 * w)
        # tail: down and wrapped to the right side on ground
        r.set_euler("Tail1", x=-28 * w, z=-16 * w)
        r.set_euler("Tail2", x=-6 * w, z=-30 * w)
        r.set_euler("Tail3", x=6 * w, z=-35 * w)
        r.set_euler("Tail4", x=5 * w, z=-30 * w)
        r.set_euler("Tail5", x=4 * w, z=-22 * w)
        # front legs: straight, planted under the (raised) shoulders
        for sd in (1, -1):
            sh = r.head_pos("UpperArm" + ("_L" if sd > 0 else "_R"))
            cf = Vector((sd * abs(self.C0F.x),
                         (1 - w) * self.C0F.y + w * (sh.y - 0.006), 0))
            r.solve_front_leg(sd, cf, paw_pitch_extra=-6 * w)
            ch = Vector((sd * (abs(self.C0H.x) + 0.006 * w), self.C0H.y + 0.005 * w, 0))
            r.solve_hind_leg(sd, ch, foot_pitch_extra=-46 * w)

    def sit(self, r, t, f):
        self.sit_base(r, 1.0, breathe=(t, 6))
        # tail tip idly taps
        p = pulse(t, 0.45, 0.62)
        r.set_euler("Tail5", x=4 + 20 * p * S(TAU * 8 * t), z=-22)
        r.set_euler("Head", x=46 + 2 * S(TAU * t), z=4 * S(TAU * t + 0.8))
        self.ear_flick(r, t, tl=0.3, tr=0.8)

    # ================= 2 EAT =================
    def eat(self, r, t, f):
        nib = S(TAU * 10 * t)
        r.set_body(loc=(0, -0.006, -0.010), pitch=5)
        r.set_euler("Spine3", x=4)
        r.set_euler("Chest", x=5)
        r.set_euler("Neck", x=38 + 2.0 * nib)
        r.set_euler("Head", x=34 + 3.0 * nib, z=3 * S(TAU * 2 * t))
        r.set_euler("Jaw", x=6 + 5 * S(TAU * 10 * t + 1.5))
        r.set_euler("Ear_L", y=-12, x=4)
        r.set_euler("Ear_R", y=12, x=4)
        self.tail_relax(r, t, cycles=2, amp=6, up=-12)
        self.plant_all(r, dyF=0.012, spread=0.003)

    # ================= 5 DRINK =================
    def drink(self, r, t, f):
        lap = S(TAU * 12 * t)
        r.set_body(loc=(0, -0.004, -0.007), pitch=4)
        r.set_euler("Spine3", x=3)
        r.set_euler("Chest", x=4)
        r.set_euler("Neck", x=30 + 1.5 * lap)
        r.set_euler("Head", x=26 + 2.5 * lap)
        r.set_euler("Jaw", x=4 + 4 * S(TAU * 12 * t + 1.2))
        r.set_euler("Ear_L", y=-10, x=3)
        r.set_euler("Ear_R", y=10, x=3)
        self.tail_relax(r, t, cycles=1, amp=5, up=-8)
        self.plant_all(r, dyF=0.008)

    # ================= 3 SLEEP (loaf) =================
    def sleep(self, r, t, f):
        br = S(TAU * 4 * t)  # 4 slow breaths per 8s loop
        r.set_body(loc=(0, 0, -0.113 + 0.002 * br), pitch=1)
        r.set_euler("Spine2", x=1.8 * br)
        # dozy head: lowered but not buried, slight side tilt
        r.set_euler("Neck", x=32)
        r.set_euler("Head", x=24 + 0.8 * br, z=12)
        r.set_euler("Ear_L", y=-10)
        r.set_euler("Ear_R", y=10)
        # tail wrapped around body on the ground, right side
        r.set_euler("Tail1", x=-30, z=-20)
        r.set_euler("Tail2", x=-6, z=-36)
        r.set_euler("Tail3", x=4, z=-40)
        r.set_euler("Tail4", x=3, z=-34)
        r.set_euler("Tail5", x=2, z=-24)
        # legs folded under the dropped body
        for sd in (1, -1):
            cf = Vector((sd * (abs(self.C0F.x) - 0.003), self.C0F.y + 0.045, 0))
            r.solve_front_leg(sd, cf, paw_pitch_extra=-14)
            ch = Vector((sd * (abs(self.C0H.x) + 0.004), self.C0H.y - 0.012, 0))
            r.solve_hind_leg(sd, ch, foot_pitch_extra=-46)

    # ================= 9 STRETCH =================
    def stretch(self, r, t, f):
        # one-shot loopable: 0-0.22 enter, 0.22-0.72 hold w/ pulses, 0.72-1 exit
        w = ramp(t, 0.02, 0.24) * (1 - ramp(t, 0.7, 0.96))
        knead = pulse(t, 0.3, 0.45) - pulse(t, 0.5, 0.65)
        r.set_body(loc=(0, -0.01 * w, -0.045 * w), pitch=13 * w,
                   pivot=Vector((0, 0.11, 0.05)))
        r.set_euler("Pelvis", x=-10 * w)
        r.set_euler("Spine1", x=2 * w)
        r.set_euler("Spine2", x=6 * w)
        r.set_euler("Spine3", x=8 * w)
        r.set_euler("Chest", x=8 * w)
        r.set_euler("Neck", x=-26 * w)
        r.set_euler("Head", x=4 * w)
        r.set_euler("Ear_L", y=-6 * w)
        r.set_euler("Ear_R", y=6 * w)
        r.set_euler("Tail1", x=18 * w)
        for i in range(2, 6):
            r.set_euler("Tail%d" % i, x=8 * w + 3 * S(TAU * 2 * t - i))
        for sd in (1, -1):
            cf = Vector((sd * abs(self.C0F.x), self.C0F.y - 0.085 * w, 0))
            r.solve_front_leg(sd, cf, paw_pitch_extra=-30 * w + 6 * knead * (1 if sd > 0 else -1))
            ch = Vector((sd * abs(self.C0H.x), self.C0H.y - 0.012 * w, 0))
            r.solve_hind_leg(sd, ch, foot_pitch_extra=6 * w)

    # ================= 10 YAWN =================
    def yawn(self, r, t, f):
        w = ramp(t, 0.1, 0.3) * (1 - ramp(t, 0.62, 0.85))
        r.set_body(loc=(0, 0, -0.004 * w))
        r.set_euler("Spine3", x=-2 * w)
        r.set_euler("Chest", x=-2 * w)
        r.set_euler("Neck", x=-14 * w)
        r.set_euler("Head", x=-16 * w)
        r.set_euler("Jaw", x=30 * w)
        r.set_euler("Ear_L", y=-26 * w, x=-8 * w)
        r.set_euler("Ear_R", y=26 * w, x=-8 * w)
        self.tail_relax(r, t, cycles=1, amp=5, up=4)
        self.plant_all(r)
        self.breathing(r, t, 2, amp=0.8)

    # ================= 8 GROOM (sit + lick front paw) =================
    def groom(self, r, t, f):
        self.sit_base(r, 1.0, breathe=(t, 4))
        lick = S(TAU * 9 * t)
        # head down-left toward raised left paw
        r.set_euler("Neck", x=16 + 3 * lick, z=14)
        r.set_euler("Head", x=40 + 5 * lick, z=18)
        r.set_euler("Jaw", x=5 + 4 * S(TAU * 9 * t + 1.0))
        r.set_euler("Ear_L", y=-10)
        r.set_euler("Ear_R", y=6)
        # left front paw raised toward the mouth
        r.set_euler("Scapula_L", x=self.k_scap * -4)
        jaw = r.head_pos("Jaw")
        # 体・胸に前腕がめり込まないよう、目標を外側(+x)・前方(-y)に逃がす
        tgt = jaw + Vector((0.026, -0.030 - 0.004 * lick, -0.050))
        r.solve_2bone("UpperArm_L", "Forearm_L", tgt, Vector((0.45, 1, 0.2)))
        r.aim_bone("FrontPaw_L", Vector((0.2, -0.5, 0.84)))

    # ================= 12 LOOK AROUND =================
    def lookaround(self, r, t, f):
        # yaw path: 0 -> left -> hold -> right -> hold -> 0
        yawc = (ramp(t, 0.06, 0.2) - 2 * ramp(t, 0.38, 0.58) + ramp(t, 0.78, 0.94))
        yaw = 21 * yawc  # 大きすぎるとあご周りが潰れるため控えめに
        tilt = 4 * pulse(t, 0.2, 0.38) - 4 * pulse(t, 0.58, 0.78)
        r.set_body(loc=(0.004 * yawc, 0, 0.0015 * S(TAU * 2 * t)))
        self.breathing(r, t, 5, amp=0.9)
        r.set_euler("Chest", z=5 * yawc)
        r.set_euler("Neck", x=-4 * abs(yawc), z=yaw * 0.55)
        r.set_euler("Head", x=-3 * abs(yawc) + tilt * 0.3, y=tilt, z=yaw * 0.45)
        r.set_euler("Ear_L", y=-6 * yawc, x=2 * S(TAU * 3 * t))
        r.set_euler("Ear_R", y=-6 * yawc, x=2 * S(TAU * 3 * t + 1))
        self.tail_relax(r, t, cycles=1.0, amp=8, up=5, phase=1.0)
        self.plant_all(r)

    # ================= 6 PLAY (bow + paw bat) =================
    def play(self, r, t, f):
        w = 1.0
        bow = 0.75 + 0.25 * S(TAU * t)
        r.set_body(loc=(0, -0.008, -0.02 * bow), pitch=10 * bow,
                   pivot=Vector((0, 0.11, 0.05)))
        r.set_euler("Pelvis", x=-8 * bow)
        r.set_euler("Spine2", x=4 * bow)
        r.set_euler("Spine3", x=6 * bow)
        r.set_euler("Neck", x=-4 + 6 * S(TAU * 2 * t))
        r.set_euler("Head", x=10 + 5 * S(TAU * 2 * t + 1), z=8 * S(TAU * t + 2))
        r.set_euler("Ear_L", x=-6)
        r.set_euler("Ear_R", x=-6)
        # excited tail lashing
        for i in range(5):
            r.set_euler("Tail%d" % (i + 1), x=(26 if i == 0 else 8),
                        z=(6 + 5 * i) * S(TAU * 2 * t - i * 1.1))
        # hind + right front planted; left front bats at 0.15-0.45, right at 0.55-0.85
        for sd in (1, -1):
            ch = Vector((sd * abs(self.C0H.x), self.C0H.y, 0))
            r.solve_hind_leg(sd, ch, foot_pitch_extra=2 * bow)
        batL = pulse(t, 0.12, 0.46)
        batR = pulse(t, 0.54, 0.88)
        for sd, bat, ph in ((1, batL, 0.12), (-1, batR, 0.54)):
            if bat < 0.01:
                cf = Vector((sd * abs(self.C0F.x), self.C0F.y - 0.02 * bow, 0))
                r.solve_front_leg(sd, cf, paw_pitch_extra=-8 * bow)
            else:
                swipe = S(TAU * 2.0 * (t - ph) / 0.72)
                tgt = Vector((sd * (abs(self.C0F.x) + 0.01),
                              self.C0F.y - 0.05 - 0.045 * bat,
                              0.02 + 0.055 * bat * (0.5 + 0.5 * swipe)))
                sname = "_L" if sd > 0 else "_R"
                r.set_euler("Scapula" + sname, x=self.k_scap * -8 * bat)
                r.world.pop("Scapula" + sname, None)
                r.solve_2bone("UpperArm" + sname, "Forearm" + sname, tgt, Vector((0, 1, 0)))
                r.aim_bone("FrontPaw" + sname, Vector((0, -0.9, -0.44 + 0.6 * bat)))

    # ================= 7 SCRATCH (post) =================
    def scratch(self, r, t, f):
        w = 1.0
        r.set_body(loc=(0, 0.015, 0), pitch=-38, pivot=Vector((0, 0.12, 0.03)))
        r.set_euler("Pelvis", x=18)
        r.set_euler("Spine1", x=-4)
        r.set_euler("Spine2", x=-6)
        r.set_euler("Spine3", x=-6)
        r.set_euler("Chest", x=-4)
        r.set_euler("Neck", x=16)
        r.set_euler("Head", x=14)
        r.set_euler("Tail1", x=-20, z=8 * S(TAU * t))
        for i in range(2, 6):
            r.set_euler("Tail%d" % i, x=6, z=6 * S(TAU * t - i * 0.7))
        for sd in (1, -1):
            ch = Vector((sd * (abs(self.C0H.x) + 0.004), self.C0H.y + 0.015, 0))
            r.solve_hind_leg(sd, ch, foot_pitch_extra=-20)
        # front paws on the post, alternating vertical drags (2 strokes each per loop)
        for sd, ph in ((1, 0.0), (-1, 0.5)):
            drag = S(TAU * 2 * t + ph * TAU)
            zpaw = 0.345 + 0.04 * drag
            tgt = Vector((sd * 0.030, -0.093 - 0.008 * (1 - abs(drag)), zpaw))
            sname = "_L" if sd > 0 else "_R"
            r.set_euler("Scapula" + sname, x=self.k_scap * -12)
            r.world.pop("Scapula" + sname, None)
            r.solve_2bone("UpperArm" + sname, "Forearm" + sname, tgt, Vector((0, 1, -0.2)))
            r.aim_bone("FrontPaw" + sname, Vector((0, -0.35, -0.94)))

    # ================= 13 PET (touch reaction / 撫でられて喜ぶ) =================
    def pet(self, r, t, f):
        # 立ち姿で頭を上げて手にすり寄せ、体を持ち上げてゴロゴロ(小刻み)、
        # しっぽを高く上げて左右に、耳は前向き、頭を左右にすりつける。ループ安全。
        purr = 0.4 * S(TAU * 12 * t)        # ゴロゴロの微振動
        lean = 0.5 + 0.5 * S(TAU * t)       # ゆっくり体を持ち上げる(手に体を預ける)
        nuzzle = S(TAU * 2 * t)             # 頭を左右にすりつけ
        r.set_body(loc=(0.004 * S(TAU * t), 0, 0.010 * lean + 0.001 * purr),
                   pitch=-3 * lean)
        r.set_euler("Pelvis", x=2 * lean)
        r.set_euler("Spine2", x=-2 * lean + purr)
        r.set_euler("Spine3", x=-3 * lean)
        r.set_euler("Chest", x=-3 * lean, z=3 * nuzzle)
        # 頭を上げて手にすりよせる
        r.set_euler("Neck", x=-22 * lean + 2 * purr, z=6 * nuzzle)
        r.set_euler("Head", x=-14 * lean, y=8 * nuzzle, z=10 * nuzzle)
        # 耳ぴん(前向き)
        r.set_euler("Ear_L", y=-16, x=-4)
        r.set_euler("Ear_R", y=16, x=-4)
        # ごきげんなしっぽ(高く上げてゆらゆら、先だけ小刻み)
        tail_up = [55, 30, 16, 8, 5]
        for i in range(5):
            tip = 6 * S(TAU * 6 * t) if i >= 3 else 0.0
            r.set_euler("Tail%d" % (i + 1),
                        x=tail_up[i],
                        z=(8 + 4 * i) * S(TAU * t - i * 0.6) + tip)
        self.plant_all(r)

    # ================= registry =================
    def clips(self):
        return [
            ("Cat_Idle", 240, self.idle),
            ("Cat_Walk", 24, self.walk),
            ("Cat_Eat", 90, self.eat),
            ("Cat_Sleep", 240, self.sleep),
            ("Cat_Flee", 12, self.flee),
            ("Cat_Drink", 90, self.drink),
            ("Cat_Play", 84, self.play),
            ("Cat_Scratch", 60, self.scratch),
            ("Cat_Groom", 120, self.groom),
            ("Cat_Stretch", 84, self.stretch),
            ("Cat_Yawn", 66, self.yawn),
            ("Cat_Sit", 200, self.sit),
            ("Cat_LookAround", 160, self.lookaround),
            ("Cat_Pet", 120, self.pet),
        ]

    def build_all(self, only=None):
        import animlib
        for name, n, fn in self.clips():
            if only and name not in only:
                continue
            act = run_clip(self.arm, self.rig, name, n, fn)
            push_nla(self.arm, act, name, n)
            print("built", name, n)
