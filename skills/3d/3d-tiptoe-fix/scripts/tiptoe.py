#!/usr/bin/env python3
"""Check, and fix, the shape of a rigged character's bare feet on tiptoe and pointed. Runs in Blender, tested in 5.3.

    blender -b model.blend -P tiptoe.py -- check --foot foot.L foot.R --sheet before.png
    blender -b model.blend -P tiptoe.py -- fix --foot foot.L foot.R --out fixed.blend --sheet after.png

fix lets the skin around the ankle and the ball of the foot settle like elastic flesh over bones
that don't bend, and stores the difference as shape keys driven by the joint angles. The bones,
the weights and the rest shape stay as they are.
"""

import argparse
import math
import sys
from collections import namedtuple
from pathlib import Path

import numpy as np

# Stiffness, where every edge of the mesh has 1
STRUT = 4  # through the foot, from skin to skin. A whole number: each strut is listed this often
HOLD = 20.0  # from skin to its bone, far from a joint
FIRM = 1e4  # for skin that has to stay where it is
DENSE = (
    6000  # vertices in one foot. 4,600 came out smooth, 18,500 wrinkled with every number passing
)
# What a healthy foot measures, set between the feet that looked wrong and the same feet fixed
LIMITS = {"leg": (0.92, 9), "ball": (0.9, 1.2), "lift": (-0.02, 0.02), "sunk": (0, 0.02)}

# ---------------------------------------------------------------- geometry, no Blender needed
# Foot space: x along the hinge, y toward the toes, z up. Metres, or whatever the file uses.


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def scatter(index, values, n):
    return np.stack([np.bincount(index, values[:, a], n) for a in range(values.shape[1])], 1)


def struts(x, tris):
    """Pairs of vertices on opposite skin: each vertex, and what it sees looking inward."""
    a, e1, e2 = x[tris[:, 0]], x[tris[:, 1]] - x[tris[:, 0]], x[tris[:, 2]] - x[tris[:, 0]]
    face = np.cross(e1, e2)
    normal = unit(sum(scatter(tris[:, k], face, len(x)) for k in range(3)))
    near = 1e-3 * np.linalg.norm(np.ptp(x, 0))
    pairs = []
    for i, d in enumerate(-normal):
        p = np.cross(d, e2)
        det = (e1 * p).sum(1)
        inv = np.divide(1.0, det, out=np.zeros_like(det), where=np.abs(det) > 1e-18)
        s = x[i] - a
        q = np.cross(s, e1)
        u, v, t = (s * p).sum(1) * inv, (q @ d) * inv, (e2 * q).sum(1) * inv
        hit = np.flatnonzero((u >= 0) & (v >= 0) & (u + v <= 1) & (t > near))
        if len(hit):
            k = hit[t[hit].argmin()]
            j = tris[k][np.argmax([1 - u[k] - v[k], u[k], v[k]])]
            if i != j:
                pairs.append((i, j))
    return np.array(pairs, int).reshape(-1, 2)


def settle(rest, start, edges, goal, hold, steps=150):
    """The shape that keeps every neighbourhood of rest, turned but not stretched, while it
    follows goal by hold."""
    n, size = len(rest), np.linalg.norm(np.ptp(rest, 0))
    i, j = np.r_[edges[:, 0], edges[:, 1]], np.r_[edges[:, 1], edges[:, 0]]
    d0, x = rest[i] - rest[j], start.copy()
    base = (2 * np.bincount(i, minlength=n) + hold)[:, None]
    for _ in range(steps):
        e = x[i] - x[j]
        cov = scatter(i, (e[:, :, None] * d0[:, None]).reshape(-1, 9), n)
        u, _, vt = np.linalg.svd(cov.reshape(n, 3, 3))
        u[:, :, 2] *= np.sign(np.linalg.det(u @ vt))[:, None]
        turn = u @ vt
        rhs = scatter(i, np.einsum("nab,nb->na", turn[i] + turn[j], d0), n)
        rhs += hold[:, None] * goal

        def pull(v):
            return base * v - 2 * scatter(i, v[j], n)

        y = x.copy()  # conjugate gradients, from the last shape
        r = rhs - pull(y)
        z = p = r / base
        rz = (r * z).sum(0)
        for _ in range(60):
            ap = pull(p)
            a = rz / np.maximum((p * ap).sum(0), 1e-30)
            y, r = y + a * p, r - a * ap
            if np.linalg.norm(r) < 1e-7 * np.linalg.norm(rhs):
                break
            z = r / base
            rz, last = (r * z).sum(0), rz
            p = z + rz / np.maximum(last, 1e-30) * p
        moved, x = np.abs(y - x).max(), y
        if moved < 3e-5 * size:
            break
    return x


def to_segment(x, a, b):
    """Distance to the segment a-b, seen along the hinge."""
    x, a, b = x[:, 1:], a[1:], b[1:]
    t = np.clip((x - a) @ (b - a) / max((b - a) @ (b - a), 1e-12), 0, 1)
    return np.linalg.norm(x - a - t[:, None] * (b - a), axis=1)


def cut(x, tris, point, normal):
    """Where a plane cuts the triangles: (m, 2, 3) segments, ordered with the skin's outside."""
    d = (x - point) @ normal
    s = d[tris] > 0
    segs = []
    for t in tris[s.any(1) & ~s.all(1)]:
        ends = {}
        for a, b in ((0, 1), (1, 2), (2, 0)):
            p, q = t[a], t[b]
            if (d[p] > 0) != (d[q] > 0):
                ends[bool(d[p] > 0)] = x[p] + (x[q] - x[p]) * d[p] / (d[p] - d[q])
        segs.append((ends[True], ends[False]))
    return np.array(segs).reshape(-1, 2, 3)


def area(x, tris, point, normal):
    s = cut(x, tris, point, unit(normal)) - point
    return abs((np.cross(s[:, 0], s[:, 1]) @ unit(normal)).sum()) / 2


def tilt(v, degrees):
    """Turn about the hinge. Positive lifts the heel."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    v = np.asarray(v, float)
    return np.stack([v[..., 0], c * v[..., 1] + s * v[..., 2], c * v[..., 2] - s * v[..., 1]], -1)


Joints = namedtuple("Joints", "knee ankle ball")


class Foot:
    """The rest shape of one foot, and what follows from it."""

    def __init__(self, x, faces, joints):
        key = np.round(x / (1e-5 * np.linalg.norm(np.ptp(x, 0)))).astype(np.int64)
        _, first, self.weld = np.unique(key, axis=0, return_index=True, return_inverse=True)
        self.weld = self.weld.reshape(-1)  # a UV seam splits vertices. Solve them as one
        self.x, self.first, self.joints = x[first], first, joints
        faces = [[self.weld[i] for i in f] for f in faces]
        self.tris = np.array([(f[0], f[k], f[k + 1]) for f in faces for k in range(1, len(f) - 1)])
        self.tris = self.tris[[len(set(t)) == 3 for t in self.tris.tolist()]]
        rim = {tuple(sorted((f[k - 1], f[k]))) for f in faces for k in range(len(f))}
        rim |= {tuple(sorted((f[k], f[k - 2]))) for f in faces if len(f) == 4 for k in (2, 3)}
        rim = np.array([e for e in rim if e[0] != e[1]])
        self.floor = self.x[:, 2].min()

        knee, ankle, ball = joints
        x = self.x
        ring = cut(x, self.tris, ankle, unit(knee - ankle)).reshape(-1, 3)
        self.depth = np.ptp(ring[:, 1])
        sole = x[(x[:, 1] > ankle[1]) & (np.abs(x[:, 1] - ball[1]) < 0.2 * self.depth)]
        self.height = np.ptp(sole[:, 2])
        low = x[x[:, 2] < ankle[2]]
        heel = low[low[:, 1].argmin()]
        heel = heel + 0.3 * (ankle - heel)
        tip = np.array([0, x[:, 1].max(), ball[2]])
        far = np.stack(
            [
                to_segment(x, ankle, knee),
                np.minimum(to_segment(x, ankle, ball), to_segment(x, ankle, heel)),
                to_segment(x, ball, tip),
            ],
            1,
        )
        self.bone = far.argmin(1)  # 0 shin, 1 foot, 2 toes
        # A strut stands for the thickness of the foot. Along its length it would tie skin to a
        # bone that turns away, and drag spikes out of the toes and a corner out of the heel
        through = struts(x, self.tris)
        apart = self.bone[through[:, 0]] != self.bone[through[:, 1]]
        long = np.linalg.norm(x[through[:, 0]] - x[through[:, 1]], axis=1) > self.height
        through = through[~(apart & long)]
        self.edges = np.r_[(rim, *[through] * STRUT)]
        order = np.sort(far, 1)
        # Skin is free at a joint, and follows its bone fully where it is farthest from the next.
        # Counted in the thickness of the nearest joint, or the ankle would stiffen the thin toes
        near_ball = np.linalg.norm((x - ball)[:, 1:], axis=1) < np.linalg.norm(
            (x - ankle)[:, 1:], axis=1
        )
        lead = (order[:, 1] - order[:, 0]) / np.where(near_ball, self.height, self.depth)
        most = np.array([lead[self.bone == b].max(initial=1e-9) for b in range(3)])
        lead = np.clip(lead / (0.8 * most[self.bone]), 0, 1)
        self.hold = HOLD * lead * lead * (3 - 2 * lead)
        # Where the foot was cut off from the rest of the skin, nothing may move
        sides, count = np.unique(
            np.sort(self.tris[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1), axis=0, return_counts=True
        )
        self.top = x[:, 2] > x[:, 2].max() - 0.4 * self.depth
        cut_off = sides[count == 1].ravel()
        self.top[cut_off[x[cut_off, 2] > ankle[2]]] = True
        self.pads = (x[:, 1] > ball[1] + 0.5 * self.height) & (
            x[:, 2] < self.floor + 0.15 * self.height
        )
        raised = low[low[:, 1] < ankle[1], 2].min() - self.floor
        if not self.pads.any() or raised > 0.15 * self.depth:
            raise SystemExit(
                "the foot must stand flat at rest, barefoot: heel and toes on the floor"
            )

    def bones(self, pitch, toes):
        """Rest to posed, for shin, foot and toes, when the foot is pitched and the toes bent up."""
        _, ankle, ball = self.joints
        ball1 = ankle + tilt(ball - ankle, pitch)
        return (
            lambda v: v,
            lambda v: ankle + tilt(v - ankle, pitch),
            lambda v: ball1 + tilt(v - ball, pitch - toes),
        )

    def settled(self, posed, pitch, toes):
        """The posed skin (welded) after the flesh has found its balance."""
        move = self.bones(pitch, toes)
        goal = np.stack([m(self.x) for m in move], 1)[np.arange(len(self.x)), self.bone]
        goal[self.top] = posed[self.top]
        hold = np.where(self.top, FIRM, self.hold)
        return settle(self.x, posed, self.edges, goal, hold)

    def ground(self, pitch, toes):
        """Height of the floor under the toes, once they are turned level."""
        under = np.array([0, self.joints.ball[1], self.floor])
        return tilt(self.bones(pitch, toes)[2](under), toes - pitch)[2]

    def measure(self, x, pitch, toes, ground):
        """What a viewer would point at, as numbers. x is posed and welded."""
        knee, ankle, ball = self.joints
        move = self.bones(pitch, toes)
        out = {}
        up = unit(knee - ankle)
        out["leg"] = min(
            area(x, self.tris, at, up) / area(self.x, self.tris, at, up)
            for at in (ankle + up * t * self.depth for t in (0.3, 0.45, 0.6, 0.75))
        )
        along, ball1 = np.array([0.0, 1, 0]), move[1](ball)
        out["ball"] = area(x, self.tris, ball1, tilt(along, pitch - toes / 2)) / area(
            self.x, self.tris, ball, along
        )
        if ground:
            level = tilt(x, toes - pitch)
            floor = self.ground(pitch, toes)
            rest = self.x[self.pads, 2] - self.floor
            out["lift"] = (level[self.pads, 2] - floor - rest).mean() / self.height
            out["sunk"] = max(0.0, floor - level[:, 2].min()) / self.height
        return out


# ---------------------------------------------------------------- Blender


VIEWS = (("left", 90), ("right", -90), ("front", 0), ("front left", 35), ("front right", -35))


class Model:
    def __init__(self, mesh_name, foot_name):
        import bpy
        from mathutils import Matrix

        self.bpy, self.Matrix = bpy, Matrix
        rigs = [o for o in bpy.data.objects if o.type == "ARMATURE" and foot_name in o.data.bones]
        if not rigs:
            raise SystemExit(f"no armature has a bone called {foot_name}")
        self.rig = rigs[0]
        skins = [
            o
            for o in bpy.data.objects
            if o.type == "MESH"
            and foot_name in o.vertex_groups
            and any(m.type == "ARMATURE" and m.object == self.rig for m in o.modifiers)
        ]
        if mesh_name:
            skins = [o for o in skins if o.name == mesh_name]
        if len(skins) != 1:
            raise SystemExit(f"need one skin, found {[o.name for o in skins]}: name it with --mesh")
        self.skin = skins[0]
        if any(m.type == "MIRROR" for m in self.skin.modifiers):
            raise SystemExit("apply the Mirror modifier first")

        bones = self.rig.data.bones
        self.foot = foot_name
        shin = bones[foot_name].parent
        toes = [b for b in bones[foot_name].children if b.name in self.skin.vertex_groups]
        if shin is None or not toes:
            raise SystemExit(f"{foot_name} needs a parent, the shin, and a child, the toes")
        world = self.rig.matrix_world
        place = lambda v: np.array(world @ v)  # noqa: E731
        ankle = place(bones[foot_name].head_local)
        ball = np.mean([place(b.head_local) for b in toes], 0)
        self.toes = [b.name for b in toes]
        self.toe = min(toes, key=lambda b: np.linalg.norm(place(b.head_local) - ball)).name
        ahead = unit((ball - ankle) * [1, 1, 0])
        self.frame = np.stack([np.cross(ahead, [0, 0, 1]), ahead, [0, 0, 1]])
        self.off = {}

        with self:
            self.pose(0, 0)
            x = self.read()
            limb = [
                shin,
                *shin.parent_recursive,
                bones[foot_name],
                *bones[foot_name].children_recursive,
            ]
            limb = {b.name for b in limb}
            # Blender scales weights that don't sum to 1, so what counts is the limb's share
            part = {
                g.index: g.name in limb
                for g in self.skin.vertex_groups
                if g.name in bones and bones[g.name].use_deform
            }
            mine = np.array(
                [
                    sum(
                        g.weight * (1 if part[g.group] else -1) for g in v.groups if g.group in part
                    )
                    > 0
                    for v in self.skin.data.vertices
                ]
            )
            reach = np.linalg.norm(ball - ankle)
            mine &= (x[:, 2] < (self.frame @ ankle)[2] + 1.1 * reach) & self.unmasked()
            faces = [p.vertices[:] for p in self.skin.data.polygons if mine[list(p.vertices)].all()]
            self.index = np.unique([i for f in faces for i in f])
            new = {i: k for k, i in enumerate(self.index)}
            faces = [[new[i] for i in f] for f in faces]
            joints = Joints(*(self.frame @ p for p in (place(shin.head_local), ankle, ball)))
            self.shape = Foot(x[self.index], faces, joints)

    def unmasked(self):
        """Which vertices the Mask modifiers leave, such as a body without its helper geometry."""
        mesh, seen = self.skin.data, np.zeros(len(self.skin.data.vertices), bool)
        tag = mesh.attributes.new("tiptoe_index", "INT", "POINT")
        tag.data.foreach_set("value", np.arange(len(seen), dtype=np.int32))
        for m, show in self.off["modifiers"]:
            m.show_viewport = m.type == "MASK" and show
        graph = self.bpy.context.evaluated_depsgraph_get()
        left = self.skin.evaluated_get(graph).data.attributes["tiptoe_index"].data
        index = np.empty(len(left), np.int32)
        left.foreach_get("value", index)
        seen[index] = True
        for m, _ in self.off["modifiers"]:
            m.show_viewport = m.type == "ARMATURE"
        mesh.attributes.remove(mesh.attributes["tiptoe_index"])
        return seen

    def __enter__(self):
        """Nothing but this tool moves the bones, and nothing but the bones moves the skin."""
        rig, skin = self.rig, self.skin
        anim = rig.animation_data
        self.off = {
            "basis": {b.name: b.matrix_basis.copy() for b in rig.pose.bones},
            "constraints": [(c, c.mute) for b in rig.pose.bones for c in b.constraints],
            "modifiers": [(m, m.show_viewport) for m in skin.modifiers],
            "action": anim and (anim.action, getattr(anim, "action_slot", None), anim.use_nla),
            "position": rig.data.pose_position,
        }
        for c, _ in self.off["constraints"]:
            c.mute = True
        for m, _ in self.off["modifiers"]:
            m.show_viewport = m.type == "ARMATURE"
        if anim:
            anim.action, anim.use_nla = None, False
        rig.data.pose_position = "POSE"
        return self

    def __exit__(self, *_):
        rig, off = self.rig, self.off
        for name, basis in off["basis"].items():
            rig.pose.bones[name].matrix_basis = basis
        for c, mute in off["constraints"]:
            c.mute = mute
        for m, show in off["modifiers"]:
            m.show_viewport = show
        if off["action"]:
            anim, (action, slot, nla) = rig.animation_data, off["action"]
            anim.action, anim.use_nla = action, nla
            if slot:
                anim.action_slot = slot
        rig.data.pose_position = off["position"]
        self.bpy.context.view_layer.update()

    def pose(self, pitch, toes):
        """Lift the heel by pitch and bend the toes up by toes, about the hinge. Degrees."""
        rig, update = self.rig, self.bpy.context.view_layer.update
        for b in rig.pose.bones:
            b.matrix_basis = self.Matrix()
        update()
        axis = tuple(self.frame[0])
        for names, angle in (([self.foot], -pitch), (self.toes, toes)):
            for name in names:
                b = rig.pose.bones[name]
                now = rig.matrix_world @ b.matrix
                at = self.Matrix.Translation(now.translation)
                spin = self.Matrix.Rotation(math.radians(angle), 4, axis)
                b.matrix = rig.matrix_world.inverted() @ at @ spin @ at.inverted() @ now
            update()

    def read(self):
        """Every vertex as the bones and keys put it, in foot space."""
        graph = self.bpy.context.evaluated_depsgraph_get()
        skin = self.skin.evaluated_get(graph)
        x = np.empty(3 * len(skin.data.vertices))
        skin.data.vertices.foreach_get("co", x)
        m = np.array(skin.matrix_world)
        return (x.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]) @ self.frame.T

    def posed(self, pitch, toes):
        self.pose(pitch, toes)
        return self.read()[self.index]

    def twist(self, name):
        """The bone's own axis nearest the hinge, and how far it has turned about it."""
        b = self.rig.pose.bones[name]
        axes = np.array((self.rig.matrix_world @ b.bone.matrix_local).to_3x3().normalized()).T
        k = int(np.abs(axes @ self.frame[0]).argmax())
        q = b.matrix_basis.to_quaternion()
        return "XYZ"[k], 2 * math.atan2(q[k + 1], q[0])

    def key(self, name, values=None):
        keys = self.skin.data.shape_keys
        block = keys and keys.key_blocks.get(name)
        if not block:
            block = self.skin.shape_key_add(name=name, from_mix=False)
            block.value = 0  # Blender 5 starts a new key at 1
        if values is not None:
            block.data.foreach_set("co", values.ravel())
        return block

    def fix(self, pitches, bends):
        if not self.skin.data.shape_keys:
            self.key("Basis")
        keys = self.skin.data.shape_keys
        for old in [k for k in keys.key_blocks if k.name.startswith(f"tiptoe {self.foot} ")]:
            old.driver_remove("value")
            self.skin.shape_key_remove(old)
        flat = np.empty(3 * len(self.skin.data.vertices))
        keys.reference_key.data.foreach_get("co", flat)
        flat = flat.reshape(-1, 3)
        made = []
        for bone, name, stops in ((self.foot, "ankle", pitches), (self.toe, "toes", bends)):
            found = [(0.0, None)]
            for stop in stops:
                angles = (stop, 0) if name == "ankle" else (0, stop)
                x = self.posed(*angles)
                axis, turned = self.twist(bone)
                want = self.shape.settled(x[self.shape.first], *angles)
                move = want[self.shape.weld] - x
                # How a small push on the rest shape comes out in this pose, vertex by vertex
                probe, eps = self.key("probe"), 1e-3 * self.shape.depth
                probe.value = 1
                push = []
                for a in range(3):
                    probe.data.foreach_set("co", (flat + eps * np.eye(3)[a]).ravel())
                    self.skin.data.update()
                    push.append((self.read()[self.index] - x) / eps)
                self.skin.shape_key_remove(probe)
                full = flat.copy()
                full[self.index] += np.linalg.solve(np.stack(push, 2), move[:, :, None])[:, :, 0]
                found.append((turned, full))
            sign = math.copysign(1, found[-1][0])
            turns = [sign * t for t, _ in found]
            for k in range(1, len(found)):
                block = self.key(f"tiptoe {self.foot} {name} {stops[k - 1]:g}", found[k][1])
                made.append((block, bone, axis, sign, turns[k - 1 : k + 2]))
        for block, bone, axis, sign, turns in made:
            driver = block.driver_add("value").driver
            v = driver.variables.new()
            v.name, v.type = "turn", "TRANSFORMS"
            t = v.targets[0]
            t.id, t.bone_target = self.rig, bone
            t.transform_type, t.transform_space = f"ROT_{axis}", "LOCAL_SPACE"
            t.rotation_mode = f"SWING_TWIST_{axis}"
            a, b = turns[:2]
            rise = f"max(0,({sign:g}*turn-{a:.5f})/{b - a:.5f})"
            fall = f"max(0,({turns[2]:.5f}-{sign:g}*turn)/{turns[2] - b:.5f})" if turns[2:] else "1"
            driver.expression = f"min({rise},{fall})"

    def mute(self, on):
        keys = self.skin.data.shape_keys
        for k in keys.key_blocks if keys else ():
            if k.name.startswith("tiptoe "):
                k.mute = on

    def table(self, poses, state):
        """Print every pose, and return its skin and whether it passed."""
        rows = []
        for name, pitch, toes, ground in poses:
            x = self.posed(pitch, toes)
            got = self.shape.measure(x[self.shape.first], pitch, toes, ground)
            bad = [k for k, (low, high) in LIMITS.items() if k in got and not low <= got[k] <= high]
            line = " ".join(f"{k} {v:.2f}" for k, v in got.items())
            print(f"{self.foot} {state}, {name}: {line}" + "".join(f"  MISS {k}" for k in bad))
            rows.append((x, not bad))
        return rows


def sheet(rows, path):
    """rows: (label, vertices in foot space, faces, floor or None). Clay, five views each."""
    import bpy

    scene = bpy.data.scenes.new("sheet")
    size = max(np.ptp(x, 0).max() for _, x, _, _ in rows) * 1.08
    clay = lambda name, data: scene.collection.objects.link(bpy.data.objects.new(name, data))  # noqa: E731
    for r, (label, x, faces, floor) in enumerate(rows):
        for c, (view, angle) in enumerate(VIEWS):
            s, k = math.sin(math.radians(angle)), math.cos(math.radians(angle))
            # The camera looks along +y, so the toes point at it at angle 0
            turned = np.stack([-k * x[:, 0] + s * x[:, 1], -s * x[:, 0] - k * x[:, 1], x[:, 2]], 1)
            turned -= (turned.max(0) + turned.min(0)) / 2
            turned += [c * size, 0, -r * size]
            m = bpy.data.meshes.new(label)
            m.from_pydata(turned.tolist(), [], faces)
            m.polygons.foreach_set("use_smooth", [True] * len(faces))
            clay(label, m)
            if floor is not None:
                z = floor - (x[:, 2].max() + x[:, 2].min()) / 2 - r * size
                line = bpy.data.meshes.new("floor")
                half, thin = 0.46 * size, 0.002 * size
                at = c * size
                line.from_pydata(
                    [
                        (at - half, 0, z - thin),
                        (at + half, 0, z - thin),
                        (at + half, 0, z),
                        (at - half, 0, z),
                    ],
                    [],
                    [(0, 1, 2, 3)],
                )
                clay("floor", line)
            text = bpy.data.curves.new("label", "FONT")
            text.body, text.size = f"{label}\n{view}" if c == 0 else view, 0.05 * size
            clay("label", text)
            o = scene.collection.objects[-1]
            o.location, o.rotation_euler = (
                ((c - 0.48) * size, -size, (0.45 - r) * size),
                (math.pi / 2, 0, 0),
            )
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(cam)
    scene.camera, cam.data.type = cam, "ORTHO"
    cam.location = (2 * size, -10 * size, -(len(rows) - 1) / 2 * size)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cam.data.ortho_scale, cam.data.clip_end = max(5, len(rows)) * size, 100 * size
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y = 2400, 480 * len(rows)
    scene.world = bpy.data.worlds.new("sheet")
    scene.world.color = (0.35, 0.35, 0.35)
    shade = scene.display.shading
    shade.light, shade.color_type, shade.single_color = "STUDIO", "SINGLE", (0.75, 0.75, 0.75)
    shade.show_cavity, shade.cavity_type = True, "BOTH"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=scene.name)
    bpy.data.scenes.remove(scene)


def main(argv):
    import bpy

    p = argparse.ArgumentParser(
        prog="tiptoe.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("mode", choices=("check", "fix"))
    p.add_argument(
        "--foot", nargs="+", required=True, help="the bone from ankle to ball, one per side"
    )
    p.add_argument("--mesh", help="the skin, when the rig moves several meshes")
    p.add_argument(
        "--limit", type=float, default=75, help="pitch of the fully pointed foot, in degrees"
    )
    p.add_argument("--sheet", help="PNG to render, one per foot: x.png becomes x_foot.L.png")
    p.add_argument("--out", help=".blend to save. fix needs it")
    a = p.parse_args(argv)
    if a.mode == "fix" and not a.out:
        p.error("fix needs --out")
    if a.limit <= 60:
        p.error("--limit must be over 60: the keys at 30 and 60 cover the angles below")
    poses = [("rest", 0, 0, True)] + [(f"tiptoe {d}", d, d, True) for d in (15, 30, 45, 60)]
    poses += [("half pointed", a.limit / 2, 0, False), ("pointed", a.limit, 0, False)]
    shown = {"tiptoe 30", "tiptoe 60", "pointed"}
    pictures, good = {name: [] for name in a.foot}, True
    for name in a.foot:
        m = Model(a.mesh, name)
        if len(m.shape.x) > DENSE:
            print(f"WARNING {name}: {len(m.shape.x)} vertices, the skin will wrinkle like cloth")
        with m:
            states = ["as it is"]
            if a.mode == "fix":
                states = ["before", "after"]
                m.mute(True)
            for state in states:
                if state == "after":
                    m.fix((30, 60, a.limit), (30, 60))
                    m.mute(False)
                for (pose, pitch, toes, ground), (x, ok) in zip(
                    poses, m.table(poses, state), strict=True
                ):
                    good &= ok or state == "before"
                    if pose in shown:
                        floor = m.shape.ground(pitch, toes) if ground else None
                        tris = m.shape.tris.tolist()
                        pictures[name].append((f"{pose}, {state}", x[m.shape.first], tris, floor))
    if a.out:
        bpy.ops.wm.save_as_mainfile(filepath=a.out)
    if a.sheet:
        order = [name for name, *_ in poses]
        for name, rows in pictures.items():
            path = Path(a.sheet).with_stem(f"{Path(a.sheet).stem}_{name.replace(':', '_')}")
            sheet(sorted(rows, key=lambda r: order.index(r[0].split(",")[0])), str(path.resolve()))
            print(f"{name} sheet: {path}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []))
