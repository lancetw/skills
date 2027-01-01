#!/usr/bin/env python3
"""Check, and fix, joints of a rigged character that lose their thickness when they bend or twist.

    blender -b --disable-autoexec in.blend --python-exit-code 9 -P helper_bones.py -- check --bend lowerarm_l --twist hand_l
    blender -b --disable-autoexec in.blend --python-exit-code 9 -P helper_bones.py -- add --bend lowerarm_l --twist hand_l --out out.blend --sheet x.png

add puts helper bones into the joint, each turning a fixed part of the way, and hands every vertex
over to the two whose turn is closest to its own. The bones that were there, their clips and the
rest shape stay as they are. Runs in Blender, tested in 5.3.
"""

import argparse
import math
import sys
from pathlib import Path

import numpy as np

KEPT = 0.9  # least share of its distance from the joint that skin may keep
MOST = 4  # bones per vertex that every engine takes
BENDS = {"bend": (1 / 4, 1 / 2, 3 / 4), "raise": (1 / 4, 1 / 2, 3 / 4), "finger": (1 / 2,)}
TWIST = (1 / 3, 2 / 3, 1)  # the last one takes the whole twist, so the wrist only has to bend
FURTHEST = {"bend": 140, "finger": 100, "twist": 90}  # degrees from a straight limb
HANGING, OVERHEAD = 10, 160  # the upper arm, degrees from straight down
MARK = "helper "

# ---------------------------------------------------------------- weights, no Blender needed


def ladder(turn, rungs):
    """Share 1 between the two rungs around turn, so that the average is turn again."""
    return np.stack([np.interp(turn, rungs, row) for row in np.eye(len(rungs))], 1)


def bend_weights(w, low, rungs):
    """w: (vertices, bones). low: which bones turn with the joint. Returns w and the helpers' weights."""
    total, far = w.sum(1), w[:, low].sum(1)
    turn = np.divide(far, total, out=np.zeros_like(far), where=total > 0)
    share = ladder(turn, [0, *rungs, 1])
    w = w.copy()
    w[:, low] *= np.divide(share[:, -1], turn, out=np.ones_like(turn), where=turn > 0)[:, None]
    w[:, ~low] *= np.divide(share[:, 0], 1 - turn, out=np.ones_like(turn), where=turn < 1)[:, None]
    return w, share[:, 1:-1] * total[:, None]


def twist_weights(w, arm, along):
    """Hand the forearm's weight to the helpers by the place along it, 0 elbow to 1 wrist."""
    share = ladder(along, [0, *TWIST])
    w, had = w.copy(), w[:, arm]
    w[:, arm] = had * share[:, 0]
    return w, share[:, 1:] * had[:, None]


def trim(w, before):
    """Drop the smallest weights over MOST, unless the vertex had that many already."""
    w, sums = w.copy(), w.sum(1)
    for v in np.flatnonzero((w > 0).sum(1) > np.maximum(MOST, (before > 0).sum(1))):
        w[v, np.argsort(w[v])[:-MOST]] = 0
        w[v] *= sums[v] / w[v].sum()
    return w


def kept(rest, now, joint, axis=None):
    """Distance from the joint, or from a line through it, now against at rest."""

    def far(x):
        x = x - joint
        return np.linalg.norm(x if axis is None else x - np.outer(x @ axis, axis), axis=1)

    return far(now) / np.maximum(far(rest), 1e-9)


def lopsided(x, joint, axis=None):
    """0 when the skin lies all around the joint, 1 when the joint is far outside it."""
    x = x - joint
    if axis is not None:
        x = x - np.outer(x @ axis, axis)
    return np.linalg.norm((x / np.maximum(np.linalg.norm(x, axis=1), 1e-9)[:, None]).mean(0))


# ---------------------------------------------------------------- Blender


class Joint:
    """One joint to check or fix. Everything in the armature's space, in the rest pose."""

    def __init__(self, rig, kind, spec):
        self.rig, self.kind = rig, kind
        self.name, _, way = spec.rpartition(":")
        if way.lower().lstrip("-") not in ("x", "y", "z"):  # mixamorig:LeftArm is a name
            self.name, way = spec, ""
        bone = rig.data.bones.get(self.name) or sys.exit(f"no bone called {self.name}")
        parent = bone.parent or sys.exit(f"{self.name} has no parent bone to turn against")
        self.parent, self.twist = parent.name, kind == "twist"
        self.chest = parent.parent and parent.parent.name
        self.at, self.start = np.array(bone.head_local), np.array(parent.head_local)
        upper, self.low = self.at - self.start, self.end(bone) - self.at
        self.size = np.linalg.norm(upper)
        self.along = upper / self.size
        if self.twist:
            self.axis = self.along
        elif way and kind != "raise":
            sign, letter = (-1, way[1:]) if way[0] == "-" else (1, way)
            self.axis = sign * np.array(bone.matrix_local)[:3, "xyz".index(letter.lower())]
        elif kind == "raise":
            self.up = np.linalg.inv(np.array(rig.matrix_world)[:3, :3]) @ [0, 0, 1]
            self.axis = np.cross(self.low, self.up)
            cos = self.low @ self.up / np.linalg.norm(self.low) / np.linalg.norm(self.up)
            hangs = 180 - math.degrees(math.acos(cos))  # 0 straight down, 90 level
            self.furthest, self.lowest = OVERHEAD - hangs, HANGING - hangs
        else:
            self.axis = np.cross(upper, self.low)
            if np.linalg.norm(self.axis) < 0.02 * self.size * np.linalg.norm(self.low):
                sys.exit(
                    f"{self.name} is straight at rest. Say which way it bends: {self.name}:x, :-x, :z or :-z"
                )
        self.axis = self.axis / np.linalg.norm(self.axis)
        if kind != "raise":
            cos = upper @ self.low / self.size / np.linalg.norm(self.low)
            bent = 0 if self.twist else math.degrees(math.acos(min(cos, 1)))  # already, at rest
            self.furthest = FURTHEST[kind] - bent
        self.side = np.cross(self.along, np.eye(3)[np.abs(self.along).argmin()])
        self.side /= np.linalg.norm(self.side)

    @staticmethod
    def end(bone):
        heads = [np.array(c.head_local) for c in bone.children if c.head_local != bone.head_local]
        return np.mean(heads, 0) if heads else np.array(bone.tail_local)

    @property
    def rungs(self):
        return TWIST if self.twist else BENDS[self.kind]

    @property
    def helpers(self):
        """Name: its share of the turn, and the bone it starts from."""
        rides = {"": self.parent}
        if self.kind == "raise" and self.chest:
            rides[" chest"] = self.chest
        return {
            f"{MARK}{self.name}{which} {round(100 * r)}": (r, base)
            for which, base in rides.items()
            for r in self.rungs
        }

    def room(self):
        """Stop if the rig already has a bone of this kind here: the two would share the turn twice."""
        place, host = (self.start, self.parent) if self.twist else (self.at, self.name)
        for other in self.rig.data.bones:
            near = np.linalg.norm(np.array(other.head_local) - place) < 0.01 * self.size
            # a half bone for the elbow starts here too, but hangs from the upper arm
            if self.twist:
                near = near and other.parent == self.rig.data.bones[self.parent]
            if near and other.use_deform and other.name not in (host, self.parent):
                sys.exit(
                    f"{other.name} already sits where the helpers of {self.name} go. "
                    "Start from a file without it, or leave this joint out"
                )

    def poses(self):
        """Degrees from rest: both ways for a twist, and for an upper arm down to the side first."""
        if self.twist:
            return [-self.furthest, self.furthest]
        down = [self.lowest] if self.kind == "raise" else []
        return [*down, self.furthest / 2, self.furthest]

    def add_bones(self):
        bones = self.rig.data.edit_bones
        like = bones[self.parent if self.twist else self.name]
        for name, (rung, base) in self.helpers.items():
            b = bones.new(name)
            b.head, b.tail, b.roll = like.head, like.tail, like.roll
            b.length = like.length * (0.3 + 0.1 * rung)
            b.parent = bones[base]

    def add_motion(self):
        for name, (rung, base) in self.helpers.items():
            b = self.rig.pose.bones[name]
            if self.twist:
                b.rotation_mode = "XYZ"
                d = b.driver_add("rotation_euler", 1).driver
                v = d.variables.new()
                v.type = "TRANSFORMS"
                t = v.targets[0]
                t.id, t.bone_target, t.transform_type = self.rig, self.name, "ROT_Y"
                t.transform_space, t.rotation_mode = "LOCAL_SPACE", "SWING_TWIST_Y"
                d.expression = f"{v.name} * {rung}"
                continue
            # From the chest the joint itself moves too, and the helper goes its share of that way
            for kind in ["COPY_ROTATION"] + ["COPY_LOCATION"] * (base != self.parent):
                c = b.constraints.new(kind)
                c.target, c.subtarget, c.influence = self.rig, self.name, rung
                if base == self.parent:
                    c.owner_space = c.target_space = "LOCAL"


class Skin:
    """A mesh the rig moves, with its weights as a table."""

    def __init__(self, ob, rig):
        self.ob, self.rig = ob, rig
        to_rig = np.array(rig.matrix_world.inverted() @ ob.matrix_world)
        self.turn, self.shift = to_rig[:3, :3], to_rig[:3, 3]
        self.bones = [
            g.name
            for g in ob.vertex_groups
            if getattr(rig.data.bones.get(g.name), "use_deform", False)
        ]
        column = {ob.vertex_groups[n].index: k for k, n in enumerate(self.bones)}
        self.w = np.zeros((len(ob.data.vertices), len(self.bones)))
        for v in ob.data.vertices:
            for g in v.groups:
                if g.group in column:
                    self.w[v.index, column[g.group]] = g.weight
        self.had = self.w
        x = np.empty(3 * len(self.w))
        ob.data.vertices.foreach_get("co", x)
        self.rest = x.reshape(-1, 3) @ self.turn.T + self.shift
        ob.data.calc_loop_triangles()
        self.tris = np.array([t.vertices for t in ob.data.loop_triangles]).reshape(-1, 3)

    def add(self, joint):
        if joint.twist:
            if joint.parent not in self.bones:
                return
            along = (self.rest - joint.start) @ joint.along / joint.size
            self.w, more = twist_weights(self.w, self.bones.index(joint.parent), along)
        else:
            low, w = self.low(joint), self.w
            self.w, more = bend_weights(w, low, joint.rungs)
            if len(joint.helpers) > len(joint.rungs):  # a set for each bone the skin follows
                rides = w[:, [n == joint.parent for n in self.bones]].sum(1)
                own = np.minimum(rides / np.maximum(w[:, ~low].sum(1), 1e-9), 1)[:, None]
                more = np.hstack([more * own, more * (1 - own)])
        self.w, self.bones = np.hstack([self.w, more]), [*self.bones, *joint.helpers]
        self.had = np.hstack([self.had, np.zeros_like(more)])

    def low(self, joint):
        below = {joint.name} | {b.name for b in self.rig.data.bones[joint.name].children_recursive}
        return np.array([n in below for n in self.bones], bool)

    def store(self, new, old):
        groups = self.ob.vertex_groups
        for k, name in enumerate(self.bones):
            group = groups.get(name) or groups.new(name=name)
            for v in np.flatnonzero(new[:, k] != old[:, k]):
                if new[v, k] > 0:
                    group.add([int(v)], new[v, k], "REPLACE")
                else:
                    group.remove([int(v)])

    def moved(self, joint):
        """Skin that this joint can pull out of shape: whatever turns only part of the way."""
        if joint.twist:
            arm = self.had[:, [n in (joint.parent, *joint.helpers) for n in self.bones]].sum(1)
            along = (self.rest - joint.start) @ joint.along / joint.size
            return (arm > 0.02) & (along > 0) & (along < 1.1)
        part = self.low(joint) + [joint.helpers.get(n, (0,))[0] for n in self.bones]
        turn = self.had @ part / np.maximum(self.had.sum(1), 1e-9)
        return (turn > 0.02) & (turn < 0.98)

    def now(self):
        import bpy

        mesh = self.ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        x = np.empty(3 * len(mesh.vertices))
        mesh.vertices.foreach_get("co", x)
        return x.reshape(-1, 3) @ self.turn.T + self.shift


def pose(joint, degrees):
    import bpy
    from mathutils import Matrix, Vector

    bone = joint.rig.pose.bones[joint.name]
    local = bone.bone.matrix_local.to_3x3().inverted() @ Vector(joint.axis)
    bone.matrix_basis = Matrix.Rotation(math.radians(degrees), 4, local)
    bpy.context.view_layer.update()


def still(rig, skins, joints):
    """Rest pose, moved by nothing but the armature. The file is saved before this."""
    names = [j.name for j in joints]
    if rig.animation_data:
        rig.animation_data.action = None
        rig.animation_data.use_nla = False
    for b in rig.pose.bones:
        if not b.name.startswith(MARK):
            b.matrix_basis.identity()
            for c in b.constraints:
                # a half bone of the rig's own follows a joint under test, and has to go on doing so
                c.mute = c.mute or getattr(c, "subtarget", "") not in names
    for s in skins:
        for m in s.ob.modifiers:
            m.show_viewport = m.type == "ARMATURE"


def inside(joint, skins):
    """Stop if the numbers would mean nothing: they say how far skin is from a joint, not where the joint is."""
    skin = np.concatenate([s.rest[s.moved(joint)] for s in skins])
    if not len(skin):
        sys.exit(f"no skin follows both {joint.name} and {joint.parent}")
    if lopsided(skin, joint.at, joint.along if joint.twist else None) > 0.8:  # test body: 0.47
        sys.exit(f"{joint.name} starts outside the skin it moves. Fix the bone or the mesh first")


def measure(joints, skins, state, cells):
    good = True
    for j in joints:
        line = j.along if j.twist else None
        where = [s.moved(j) for s in skins]
        for degrees in (0, *j.poses()):
            pose(j, degrees)
            now = [s.now() for s in skins]
            cells.setdefault(j.name, {})[state, degrees] = now
            if not degrees:
                continue
            r = np.concatenate(
                [
                    kept(rest[m], x[m], j.at, line)
                    for rest, x, m in zip(cells[j.name][state, 0], now, where, strict=True)
                ]
            )
            bad = r.min() < KEPT
            good &= not bad
            print(
                f"{j.kind} {j.name} {state}, {degrees:.0f} degrees: kept {r.min():.2f}, average {r.mean():.2f}"
                + ("  MISS" if bad else "")
            )
        pose(j, 0)
    return good


def sheet(joint, skins, cells, path):
    """Clay, close to the joint: one row per state and view, one column per pose."""
    import bpy

    scene = bpy.data.scenes.new("sheet")
    size = (2.5 if joint.kind == "finger" else 1.5) * max(
        joint.size, np.linalg.norm(joint.low) * (not joint.twist)
    )
    middle = joint.at - 0.35 * joint.size * joint.along * joint.twist
    up = np.cross(joint.along, joint.side) if joint.twist else joint.along
    if joint.kind == "raise":
        up = np.cross(joint.axis, np.cross(joint.up, joint.axis))
        up /= np.linalg.norm(up)
    shown = []  # the same skin in every picture: a ball around the joint, without other limbs
    for s in skins:
        near = np.linalg.norm(s.rest - middle, axis=1) < 0.48 * size
        if joint.kind != "raise":
            limb = s.low(joint) | [n in (joint.parent, *joint.helpers) for n in s.bones]
            near &= s.had[:, limb].sum(1) > 0.5 * s.had.sum(1)
        shown.append(s.tris[near[s.tris].all(1)].tolist())
    states = sorted({s for s, _ in cells}, reverse=True)  # before, after
    rows = [(s, v) for v in (0, 180 if joint.kind == "raise" else 50) for s in states]
    for r, (state, view) in enumerate(rows):
        look = joint.side if joint.twist else joint.axis
        y = look * math.cos(math.radians(view)) + np.cross(up, look) * math.sin(math.radians(view))
        frame = np.stack([np.cross(y, up), y, up])
        for c, degrees in enumerate((0, *joint.poses())):
            at = np.array([c * size, 0, -r * size])
            for tris, x in zip(shown, cells[state, degrees], strict=True):
                mesh = bpy.data.meshes.new("clay")
                mesh.from_pydata(((x - middle) @ frame.T + at).tolist(), [], tris)
                mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
                scene.collection.objects.link(bpy.data.objects.new("clay", mesh))
            text = bpy.data.curves.new("label", "FONT")
            text.body, text.size = f"{state}, {degrees:.0f}", 0.05 * size
            label = bpy.data.objects.new("label", text)
            label.location = at + [-0.46 * size, -2 * size, -0.47 * size]
            label.rotation_euler = (math.pi / 2, 0, 0)
            scene.collection.objects.link(label)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    scene.camera, camera.data.type = camera, "ORTHO"
    wide = 1 + len(joint.poses())
    camera.location = ((wide - 1) / 2 * size, -10 * size, -(len(rows) - 1) / 2 * size)
    camera.rotation_euler = (math.pi / 2, 0, 0)
    camera.data.ortho_scale, camera.data.clip_end = max(wide, len(rows)) * size, 100 * size
    scene.world = bpy.data.worlds.new("sheet")
    scene.world.color = (0.1, 0.1, 0.1)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y = 550 * wide, 550 * len(rows)
    shade = scene.display.shading
    shade.light, shade.color_type, shade.single_color = "STUDIO", "SINGLE", (0.75, 0.75, 0.75)
    shade.show_cavity, shade.cavity_type = True, "BOTH"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(Path(path).resolve())
    bpy.ops.render.render(write_still=True, scene=scene.name)
    bpy.data.scenes.remove(scene)


def main(argv):
    import bpy

    p = argparse.ArgumentParser(
        prog="helper_bones.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("mode", choices=("check", "add"))
    p.add_argument("--bend", nargs="+", default=[], help="forearms and calves: three helpers each")
    p.add_argument("--finger", nargs="+", default=[], help="finger bones: one helper each")
    p.add_argument("--raise", nargs="+", default=[], help="upper arms: six helpers each")
    p.add_argument("--twist", nargs="+", default=[], help="hands: three helpers along the forearm")
    p.add_argument("--rig", help="the armature, when the file has several")
    p.add_argument("--sheet", help="PNG to render, one per joint: x.png becomes x_hand_l.png")
    p.add_argument("--out", help=".blend to save. add needs it")
    a = p.parse_args(argv)
    if a.mode == "add" and not a.out:
        p.error("add needs --out")
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE" and a.rig in (None, o.name)]
    if len(rigs) != 1:
        p.error(
            f"--rig must be one of: {', '.join(o.name for o in bpy.data.objects if o.type == 'ARMATURE')}"
        )
    rig = rigs[0]
    joints = [Joint(rig, k, s) for k in ("bend", "raise", "finger", "twist") for s in getattr(a, k)]
    if not joints:
        p.error("name at least one bone with --bend, --raise, --finger or --twist")
    skins = [
        Skin(o, rig)
        for o in bpy.data.objects
        if o.type == "MESH" and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)
    ]
    for s in skins:
        for m in s.ob.modifiers:
            if m.type == "ARMATURE" and m.use_deform_preserve_volume:
                print(f"Preserve Volume switched off on {s.ob.name}: exports lose it")
                m.use_deform_preserve_volume = False
    for j in joints:
        inside(j, skins)
    if a.mode == "add":
        for j in joints:
            j.room()
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for j in joints:
            j.add_bones()
        bpy.ops.object.mode_set(mode="OBJECT")
        for j in joints:
            j.add_motion()
            for s in skins:
                s.add(j)
        for s in skins:
            s.w = trim(s.w, s.had)
            s.store(s.w, s.had)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.out).resolve()))
    still(rig, skins, joints)
    cells = {}
    good = measure(joints, skins, "after" if a.mode == "add" else "as it is", cells)
    if a.mode == "add":  # the file is saved: from here on only the pictures need the old weights
        for s in skins:
            s.store(s.had, s.w)
        measure(joints, skins, "before", cells)
    if a.sheet:
        for j in joints:
            path = Path(a.sheet).with_stem(f"{Path(a.sheet).stem}_{j.name.replace(':', '_')}")
            sheet(j, skins, cells[j.name], path)
            print(f"{j.name} sheet: {path}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []))
