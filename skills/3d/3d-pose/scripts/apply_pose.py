"""Puts a pose saved with doll.bones() on a rigged humanoid. Run by Blender:

blender -b --python-exit-code 1 --python apply_pose.py -- CHARACTER --list
blender -b --python-exit-code 1 --python apply_pose.py -- CHARACTER --pose bones.json --map map.json --out posed.blend [--views 0,90] [--tilt 8]

CHARACTER is a .blend, .glb, .vrm or .fbx. It is only read; --out must be another file.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

LIMBS = ("upperArm", "foreArm", "hand", "thigh", "shin")
DOWN, SIDE, FRONT = (
    Vector((0, 0, -1)),
    Vector((1, 0, 0)),
    Vector((0, -1, 0)),
)  # the character's own, x to its left
DOLL = Matrix(
    ((1, 0, 0), (0, 0, -1), (0, 1, 0))
)  # the doll has y up and z in front, Blender z up and -y in front


def load(path):
    if path.suffix.lower() == ".blend":
        # a downloaded character may carry scripts
        bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path.suffix.lower() == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path))
    else:
        bpy.ops.import_scene.gltf(filepath=str(path))


def rig_of(name):
    rigs = [o for o in bpy.context.scene.objects if o.type == "ARMATURE" and name in (None, o.name)]
    if len(rigs) != 1:
        sys.exit(
            f"put the armature's name in the map as 'armature'; the scene has {[o.name for o in rigs]}"
        )
    return rigs[0]


def pairs(names):
    """(doll segment, bone, share of the way from one doll segment to the next, that next segment)."""
    out = [("pelvis", names["pelvis"], 0, None)]
    out += [
        ("pelvis", b, (i + 1) / len(names["spine"]), "chest") for i, b in enumerate(names["spine"])
    ]
    neck = names.get("neck", [])
    out += [("chest", b, (i + 1) / (len(neck) + 1), "head") for i, b in enumerate(neck)] + [
        ("head", names["head"], 0, None)
    ]
    for s in "LR":
        side = names[s]
        out += [
            (k + s, side[k], 0, None)
            for k in ("clavicle", "upperArm", "foreArm", "hand")
            if side.get(k)
        ]
        out += [
            (f"finger{f + 1}-{k + 1}{s}", b, 0, None)
            for f, row in enumerate(side.get("fingers", []))
            for k, b in enumerate(row)
        ]
        out += [(k + s, side[k], 0, None) for k in ("thigh", "shin", "foot", "toes") if side.get(k)]
    return out


class Character:
    def __init__(self, rig, names):
        self.rig, self.names, self.pairs = rig, names, pairs(names)
        self.segments = {s: b for s, b, _, _ in self.pairs}
        used = [b for _, b, _, _ in self.pairs]
        missing = [b for b in used if b not in rig.pose.bones]
        if missing or len(set(used)) != len(used):
            sys.exit(
                f"map: not in the armature {missing}, used twice {sorted({b for b in used if used.count(b) > 1})}"
            )
        rig.data.pose_position = "POSE"
        # IK and copy constraints on these bones would win over the pose
        self.muted = [
            f"{b}: {c.name}" for b in used for c in rig.pose.bones[b].constraints if not c.mute
        ]
        for b in used:
            for c in rig.pose.bones[b].constraints:
                c.mute = True
        if rig.animation_data:
            rig.animation_data.action = None
            for track in rig.animation_data.nla_tracks:
                track.mute = True
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix()
        bpy.context.view_layer.update()
        across = self.at(names["L"]["thigh"]) - self.at(names["R"]["thigh"])
        across.z = 0
        across.normalize()
        up = Vector((0, 0, 1))
        self.frame = Matrix(
            (across, up.cross(across), up)
        ).transposed()  # which way the character faces at rest
        toes = [(names[s]["toes"], names[s]["foot"]) for s in "LR" if names[s].get("toes")]
        if any((self.at(t) - self.at(f)).dot(self.frame @ FRONT) < 0 for t, f in toes):
            sys.exit(
                "map: the toes point backwards, so left and right are swapped. L is the character's own left"
            )
        self.skins = [
            o
            for o in bpy.context.scene.objects
            if o.type == "MESH"
            and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)
        ]
        if not self.skins:
            sys.exit("no mesh follows this armature")
        self.helpers = self.stray()
        self.owner = self.owners()
        self.floor = min(z for z, _ in self.lowest().values())
        self.rest = self.around()

    def at(self, bone):
        return self.rig.matrix_world @ self.rig.pose.bones[bone].head

    def direction(self, segment, bone):
        """From this joint to the next one of the map. Bone tails are not used: importers put them anywhere."""
        s, part = segment[-1], segment[:-1]
        if part.startswith("finger"):
            row = self.names[s]["fingers"][int(part[6]) - 1]
            k = min(int(part[8]), len(row) - 1)
            return (self.at(row[k]) - self.at(row[k - 1])).normalized() if k else None
        follow = {"upperArm": "foreArm", "foreArm": "hand", "thigh": "shin", "shin": "foot"}.get(
            part
        )
        if part == "hand" and len(self.names[s].get("fingers", [])) > 2:
            return (self.at(self.names[s]["fingers"][2][0]) - self.at(bone)).normalized()
        if follow:
            return (self.at(self.names[s][follow]) - self.at(bone)).normalized()
        pose = self.rig.pose.bones[bone]
        return (self.rig.matrix_world.to_3x3() @ (pose.tail - pose.head)).normalized()

    def stray(self):
        """{helper: limb bone}. A sleeve or twist bone that sits in a limb's joint but hangs from another bone was moved by a
        constraint that the file format or the importer dropped. Without help it stays behind."""
        carry = {g.name for o in self.skins for g in o.vertex_groups}
        near = 0.006 * (self.at(self.names["head"]) - self.at(self.names["L"]["foot"])).length
        limbs = [self.names[s][k] for s in "LR" for k in LIMBS]
        used, out = {b for _, b, _, _ in self.pairs}, {}
        for bone in self.rig.data.bones:
            if (
                bone.name in used
                or bone.parent is None
                or not carry & {bone.name, *(c.name for c in bone.children_recursive)}
            ):
                continue
            if used & {c.name for c in bone.children_recursive} or any(
                not c.mute for c in self.rig.pose.bones[bone.name].constraints
            ):
                continue
            above = {p.name for p in bone.parent_recursive}
            for limb in limbs:
                if (
                    (self.at(bone.name) - self.at(limb)).length < near
                    and limb not in above
                    and not above & set(out)
                ):
                    out[bone.name] = limb
                    break
        return out

    def owners(self):
        """For every vertex the mapped bone that carries it, through helper bones to the nearest mapped parent."""
        named = {b: s for s, b, _, _ in self.pairs}
        root = {}
        for bone in self.rig.data.bones:
            up = bone
            while up and up.name not in named:
                up = up.parent
            root[bone.name] = up and up.name
        out = {}
        for o in self.skins:
            groups = {g.index: g.name for g in o.vertex_groups if g.name in root}
            out[o.name] = []
            for v in o.data.vertices:
                best = max(
                    (g for g in v.groups if g.group in groups), key=lambda g: g.weight, default=None
                )
                own = best and groups[best.group]
                # hair, skirts and other loose parts hang from a mapped bone but are not the body
                out[o.name].append(
                    root[own]
                    if own
                    and (own in named or root[own] and not loose(self.rig.data.bones[own], named))
                    else None
                )
        return out

    def lowest(self):
        """Lowest point of the body per mapped bone: {bone: (z, mesh)}."""
        graph, out = bpy.context.evaluated_depsgraph_get(), {}
        for o in self.skins:
            shape = o.evaluated_get(graph)
            mesh, world, own = shape.data, shape.matrix_world, self.owner[o.name]
            if len(mesh.vertices) != len(own):
                sys.exit(
                    f"{o.name}: a modifier changes the number of vertices, switch it off in the copy"
                )
            for v, bone in zip(mesh.vertices, own, strict=True):
                z = (world @ v.co).z
                if bone and (bone not in out or z < out[bone][0]):
                    out[bone] = (z, o.name)
        return out

    def around(self):
        """{(mesh, limb): distance of its points to the middle part of that limb, as a share of the limb's length}."""
        graph, out = bpy.context.evaluated_depsgraph_get(), {}
        parts = [
            (k + s, n)
            for s in "LR"
            for k, n in (
                ("upperArm", "foreArm"),
                ("foreArm", "hand"),
                ("thigh", "shin"),
                ("shin", "foot"),
            )
        ]
        for o in self.skins:
            shape = o.evaluated_get(graph)
            points = np.empty(len(shape.data.vertices) * 3, dtype=np.float32)
            shape.data.vertices.foreach_get("co", points)
            world = np.array(shape.matrix_world)
            points = points.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
            for segment, after in parts:
                a, b = (
                    np.array(self.at(self.names[segment[-1]][k])) for k in (segment[:-1], after)
                )
                along = np.clip((points - a) @ (b - a) / ((b - a) @ (b - a)), 0.3, 0.9)
                out[o.name, segment] = np.linalg.norm(
                    points - a - along[:, None] * (b - a), axis=1
                ) / np.linalg.norm(b - a)
        return out

    def left_behind(self):
        """Skin or cloth that lay close around a limb at rest and is far from it now. {mesh: [limb, share of its points]}."""
        out = {}
        nearest = {
            o.name: np.min([d for (m, _), d in self.rest.items() if m == o.name], axis=0)
            for o in self.skins
        }
        for (mesh, segment), now in self.around().items():
            near = (self.rest[mesh, segment] < 0.3) & (self.rest[mesh, segment] == nearest[mesh])
            if near.sum() > 20 and (share := float((now[near] > 0.6).mean())) > 0.05:
                out.setdefault(mesh, []).append([segment, round(share, 2)])
        return out

    def turn(self, bone, rotation):
        """Gives a bone this rotation in the world and leaves its joint where the parents put it."""
        pose = self.rig.pose.bones[bone]
        world = self.rig.matrix_world.to_quaternion().inverted() @ rotation
        pose.matrix = Matrix.LocRotScale(pose.head, world, pose.matrix.to_scale())
        bpy.context.view_layer.update()

    def shift(self, by):
        pose = self.rig.pose.bones[self.names["pelvis"]]
        moved = pose.matrix.copy()
        moved.translation += self.rig.matrix_world.to_3x3().inverted() @ by
        pose.matrix = moved
        bpy.context.view_layer.update()


def loose(bone, named):
    """A chain that ends without reaching another mapped bone, and is longer than one helper bone."""
    top = bone
    while top.parent and top.parent.name not in named:
        top = top.parent
    return any(c.children for c in [top]) and not any(
        c.name in named for c in top.children_recursive
    )


def world_turn(char, q):
    """A turn of the doll, as [x, y, z, w], for the way this character faces."""
    to = char.frame @ DOLL
    return (to @ Quaternion((q[3], *q[:3])).to_matrix() @ to.transposed()).to_quaternion()


def bend(char, side, limb, by):
    """Moves an ankle or wrist by turning the two bones above it; foot or hand keeps its angle."""
    names = char.names[side]
    first, second, end = limb
    hip, knee, ankle = (char.at(names[k]) for k in limb)
    kept = (char.rig.matrix_world @ char.rig.pose.bones[names[end]].matrix).to_quaternion()
    a, b = (knee - hip).length, (ankle - knee).length
    goal = ankle + by - hip
    far = min(max(goal.length, abs(a - b) + 1e-4), (a + b) * 0.9995)
    goal = goal.normalized()
    side_way = (knee - hip) - goal * (knee - hip).dot(goal)
    if side_way.length < 1e-5:
        side_way = char.frame @ (FRONT if end == "foot" else -FRONT)
        side_way -= goal * side_way.dot(goal)
    along = (a * a - b * b + far * far) / (2 * far)
    new_knee = hip + goal * along + side_way.normalized() * math.sqrt(max(a * a - along * along, 0))
    for key, old, new in (
        (first, knee - hip, new_knee - hip),
        (second, None, hip + goal * far - new_knee),
    ):
        bone = names[key]
        old = old or char.at(names[end]) - char.at(bone)
        now = (char.rig.matrix_world @ char.rig.pose.bones[bone].matrix).to_quaternion()
        swing = old.rotation_difference(new)
        followers = {
            h: (char.rig.matrix_world @ char.rig.pose.bones[h].matrix).to_quaternion()
            for h, limb in char.helpers.items()
            if limb == bone
        }
        char.turn(bone, swing @ now)
        for helper, was in followers.items():
            char.turn(helper, swing @ was)
    char.turn(names[end], kept)


def axes(along, second):
    """Frame of two directions; the first is kept exactly."""
    along = along.normalized()
    second = (second - along * second.dot(along)).normalized()
    return Matrix((along, second, along.cross(second))).transposed()


def hanging(char, segment):
    """The turn from standing with hanging arms to the character's own rest pose, for one part."""
    part, side = segment[:-1], segment[-1]
    if segment in ("pelvis", "chest", "head") or part == "clavicle":
        return Matrix.Identity(3)
    names, own = char.names[side], char.frame.transposed()
    way = own @ char.direction(segment, char.segments[segment]) if part in LIMBS else None
    if part in ("upperArm", "foreArm"):
        upper, fore = (own @ char.direction(k + side, names[k]) for k in ("upperArm", "foreArm"))
        hinge = (
            upper.cross(fore) if upper.angle(fore) > math.radians(10) else way.cross(FRONT)
        )  # a straight elbow bends forward
        return axes(way, hinge) @ axes(DOWN, -SIDE).transposed()
    if part == "hand":
        rows = names.get("fingers", [])
        across = (
            own @ (char.at(rows[1][0]) - char.at(rows[-1][0])) if len(rows) > 2 else FRONT
        )  # little finger to index
        return axes(way, across) @ axes(DOWN, FRONT).transposed()
    toe = (
        own @ (char.at(names["toes"]) - char.at(names["foot"]))
        if names.get("toes")
        else FRONT.copy()
    )
    toe.z = 0
    yaw = axes(-DOWN, toe) @ axes(-DOWN, FRONT).transposed()
    return (
        axes(way, yaw @ SIDE) @ axes(DOWN, SIDE).transposed() if part in ("thigh", "shin") else yaw
    )


def pose(char, doll):
    own, first, back = char.frame.transposed(), {}, {}
    for segment, bone, _, _ in char.pairs:
        first[bone] = (
            char.rig.matrix_world @ char.rig.data.bones[bone].matrix_local
        ).to_quaternion()
        if segment.startswith("finger"):
            hand = hanging(char, "hand" + segment[-1])
            way = char.direction(segment, bone)
            rest = DOLL @ Vector(doll["finger"][segment])
            back[bone] = hand @ (
                rest.rotation_difference(hand.transposed() @ own @ way).to_matrix()
                if way
                else Matrix.Identity(3)
            )
        else:
            back[bone] = hanging(char, segment)
    helpers = {
        h: (char.rig.matrix_world @ char.rig.data.bones[h].matrix_local).to_quaternion()
        for h in char.helpers
    }
    for segment, bone, share, after in char.pairs:
        turn = world_turn(char, doll["turn"][segment])
        if after:
            turn = turn.slerp(world_turn(char, doll["turn"][after]), share)
        turn = turn @ (char.frame @ back[bone].transposed() @ own).to_quaternion()
        char.turn(bone, turn @ first[bone])
        for helper in (h for h, limb in char.helpers.items() if limb == bone):
            char.turn(helper, turn @ helpers[helper])


def ground(char, doll):
    """Sets the character down. Feet and hands that rest on the floor do so here too, whatever the length of the limbs."""
    rest = {}
    for s in "LR":
        names = char.names[s]
        if {f"heel{s}", f"fore{s}"} & set(doll["touches"]):
            rest[s, ("thigh", "shin", "foot")] = [
                names[k] for k in ("foot", "toes") if names.get(k)
            ]
        if f"hand{s}" in doll["touches"]:
            rest[s, ("upperArm", "foreArm", "hand")] = [
                names["hand"],
                *(b for row in names.get("fingers", []) for b in row),
            ]
            if f"arm{s}" in doll["touches"]:
                rest[s, ("upperArm", "foreArm", "hand")].append(names["foreArm"])

    def under(bones, low):
        return min(low[b][0] for b in bones if b in low)

    low = char.lowest()
    only_feet = doll["touches"] and all(t[:4] in ("heel", "fore") for t in doll["touches"])
    # on feet alone the higher foot decides: the other leg can always bend, but a straight one cannot get longer
    base = (
        max(under(b, low) for b in rest.values()) if only_feet else min(z for z, _ in low.values())
    )
    char.shift(Vector((0, 0, char.floor + (0 if doll["touches"] else doll["lowest"]) - base)))
    for (s, limb), bones in rest.items():
        for _ in range(3):
            gap = under(bones, char.lowest()) - char.floor
            if abs(gap) > 0.0005:
                bend(char, s, limb, Vector((0, 0, -gap)))


def report(char, doll):
    """Read back from the posed character, so constraints and locked bones show."""
    to, off = char.frame @ DOLL, {}
    for segment, bone, _, _ in char.pairs:
        if segment in doll["now"] and (way := char.direction(segment, bone)):
            off[segment] = round(math.degrees(way.angle(to @ Vector(doll["now"][segment]))), 1)
    for s in "LR":
        if len(rows := char.names[s].get("fingers", [])) == 5:
            way = char.at(rows[1][0]) - char.at(rows[4][0])
            off["palm" + s] = round(
                math.degrees(way.angle(to @ Vector(doll["now"]["palm" + s]))), 1
            )
    low = {b: round((z - char.floor) * 100, 1) for b, (z, _) in char.lowest().items()}
    part = {
        "heel": ("foot", "toes"),
        "fore": ("foot", "toes"),
        "hand": ("hand",),
        "arm": ("foreArm",),
        "shoulder": ("upperArm",),
        "shin": ("shin",),
        "thigh": ("thigh",),
    }
    whole = {
        "seat": [char.names["pelvis"]],
        "back": char.names["spine"],
        "head": [char.names["head"]],
    }
    touch = {}
    for t in doll["touches"]:
        side = char.names.get(t[-1], {})
        bones = whole.get(t) or [side[k] for k in part[t[:-1]] if side.get(k)]
        if t.startswith("hand"):
            bones += [b for row in side.get("fingers", []) for b in row]
        touch[t] = min((low[b] for b in bones if b in low), default=None)
    deepest = min(low, key=low.get)
    return {
        "offDegrees": {k: v for k, v in off.items() if v > 1},
        "worst": max(off.items(), key=lambda x: x[1]),
        "aboveFloorCm": touch,
        "lowest": [deepest, low[deepest]],
        "leftBehind": char.left_behind(),
        "helpersMoved": char.helpers,
        "constraintsOff": char.muted,
    }


def render(char, out, views, tilt, close=None):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    points = [
        s.matrix_world @ v.co
        for o in char.skins
        for s in [o.evaluated_get(graph)]
        for v in s.data.vertices
    ]
    middle = (
        Vector(map(min, zip(*points, strict=True))) + Vector(map(max, zip(*points, strict=True)))
    ) / 2
    size = 2 * max((p - middle).length for p in points)
    reach = size * 3
    if close:
        bone = (
            char.names[close] if close in ("head", "pelvis") else char.names[close[-1]][close[:-1]]
        )
        middle, size = char.at(bone), 0.4 / 1.05
    camera = bpy.data.objects.new("pose camera", bpy.data.cameras.new("pose camera"))
    scene.collection.objects.link(camera)
    scene.camera, camera.data.type, camera.data.ortho_scale = camera, "ORTHO", size * 1.05
    camera.data.clip_end = 100
    scene.render.engine, scene.render.film_transparent = "BLENDER_WORKBENCH", False
    scene.display.shading.light, scene.display.shading.color_type = "STUDIO", "TEXTURE"
    scene.display.shading.show_cavity = True
    # the file's own compositor, video strips and line styles could write files, run code or replace the picture
    scene.render.use_compositing = scene.render.use_sequencer = False
    scene.render.use_freestyle = False
    scene.world = bpy.data.worlds.new("pose white")
    scene.world.color = (1, 1, 1)
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    for view in views:
        a, b = math.radians(view), math.radians(tilt)
        away = char.frame @ Vector(
            (math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))
        )
        camera.matrix_world = Matrix.LocRotScale(
            middle + away * reach, away.to_track_quat("Z", "Y"), None
        )
        scene.render.filepath = str(
            out.with_name(f"{out.stem}-{close + '-' if close else ''}{view:g}.png")
        )
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera)


def shift(text):
    part, _, by = text.partition("=")
    by = [float(v) for v in by.split(",")]
    if part not in ("handL", "handR", "footL", "footR") or len(by) != 3:
        raise argparse.ArgumentTypeError("write it as handR=left,up,front in cm")
    return part, by


def main():
    args = argparse.ArgumentParser(prog="apply_pose.py")
    args.add_argument("character", type=Path)
    args.add_argument("--list", action="store_true", help="print the bones and stop")
    args.add_argument("--pose", type=Path)
    args.add_argument("--map", type=Path)
    args.add_argument("--out", type=Path)
    args.add_argument(
        "--views",
        default="",
        help="also render from these angles, 0 = front, 90 = the character's left",
    )
    args.add_argument("--tilt", type=float, default=8)
    args.add_argument(
        "--close", help="also render 40 cm around this part of the map, such as handR or head"
    )
    args.add_argument(
        "--shift",
        type=shift,
        action="append",
        default=[],
        help="move a hand or foot of the character, in cm to its left, up and front: handR=0,-4,-2",
    )
    a = args.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if not a.list and not (a.pose and a.map and a.out):
        args.error("give --list, or --pose, --map and --out")
    if a.out and (a.out.resolve() == a.character.resolve() or a.out.suffix != ".blend"):
        args.error("--out must be a .blend other than the character")
    load(a.character.resolve())
    if a.list:
        for rig in (o for o in bpy.context.scene.objects if o.type == "ARMATURE"):
            print("ARMATURE", rig.name)
            for b in rig.data.bones:
                x, y, z = rig.matrix_world @ b.head_local
                held = [c.type for c in rig.pose.bones[b.name].constraints if not c.mute]
                print(
                    f"{b.name} < {b.parent.name if b.parent else '-'} ({x:.2f} {y:.2f} {z:.2f}) {' '.join(held)}"
                )
        return
    doll, names = (json.loads(p.read_text(encoding="utf-8")) for p in (a.pose, a.map))
    char = Character(rig_of(names.get("armature")), names)
    pose(char, doll)
    ground(char, doll)
    missed = {}
    for part, by in a.shift:
        limb = ("upperArm", "foreArm", "hand") if part[:-1] == "hand" else ("thigh", "shin", "foot")
        by = char.frame @ Vector((by[0], -by[2], by[1])) / 100
        goal = char.at(char.names[part[-1]][part[:-1]]) + by
        bend(char, part[-1], limb, by)
        missed[part] = round((char.at(char.names[part[-1]][part[:-1]]) - goal).length * 100, 1)
    result = report(char, doll) | {"shiftMissedCm": missed}
    char.rig.animation_data_create().action = bpy.data.actions.new(doll.get("name") or "pose")
    for bone in [b for _, b, _, _ in char.pairs] + list(char.helpers):
        p = char.rig.pose.bones[bone]
        p.keyframe_insert(
            {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(
                p.rotation_mode, "rotation_euler"
            )
        )
        p.keyframe_insert("location")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out.resolve()), copy=True)
    if a.views:
        for close in (None, a.close) if a.close else (None,):
            render(char, a.out.resolve(), [float(v) for v in a.views.split(",")], a.tilt, close)
    print("RESULT", json.dumps(result))


main()
