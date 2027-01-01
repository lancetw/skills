"""Skin handed to helper bones must turn as far as before, and keep its distance from the joint."""

import json
import shutil
import subprocess
from pathlib import Path

import helper_bones as h
import numpy as np
import pytest

RUNGS = [(0.5,), (0.25, 0.5, 0.75)]


def random_weights(seed, bones=6):
    rng = np.random.default_rng(seed)
    w = rng.random((200, bones)) * (rng.random((200, bones)) < 0.5)
    w[:3] = np.eye(3, bones)  # skin that follows one bone alone
    w[3] = 0  # and skin that follows none
    return w


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("rungs", RUNGS)
def test_every_vertex_keeps_its_total_weight_and_its_average_turn(seed, rungs):
    w, low = random_weights(seed), np.array([False, True, False, True, False, False])
    new, helpers = h.bend_weights(w, low, rungs)
    assert (new >= 0).all()
    assert (helpers >= 0).all()
    assert np.allclose(new.sum(1) + helpers.sum(1), w.sum(1))
    assert np.allclose(new[:, low].sum(1) + helpers @ rungs, w[:, low].sum(1))


@pytest.mark.parametrize("rungs", RUNGS)
def test_a_vertex_follows_only_neighbouring_rungs(rungs):
    share = h.ladder(np.linspace(0, 1, 101), [0, *rungs, 1])
    first, last = (share > 0).argmax(1), share.shape[1] - 1 - (share[:, ::-1] > 0).argmax(1)
    assert (last - first <= 1).all()


@pytest.mark.parametrize("seed", range(5))
def test_twist_helpers_take_weight_from_the_forearm_alone(seed):
    w, along = random_weights(seed), np.linspace(-0.3, 1.3, 200)
    new, helpers = h.twist_weights(w, 2, along)
    assert np.allclose(new[:, 2] + helpers.sum(1), w[:, 2])
    assert np.array_equal(np.delete(new, 2, 1), np.delete(w, 2, 1))
    assert np.allclose(helpers @ h.TWIST, w[:, 2] * np.clip(along, 0, 1))


@pytest.mark.parametrize("seed", range(5))
def test_trimming_keeps_the_total_and_four_bones(seed):
    w = random_weights(seed, 9)
    had = np.where(np.arange(9) < 3, w, 0)
    new = h.trim(w, had)
    assert np.allclose(new.sum(1), w.sum(1))
    assert (new > 0).sum(1).max() <= h.MOST


def test_trimming_leaves_a_vertex_that_had_more_bones_alone():
    w = random_weights(0, 9)
    assert np.array_equal(h.trim(w, w), w)


BUILD = """
import bpy, json, sys
x, faces, weights, joints, out = json.load(open(sys.argv[-1], encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
rig = bpy.data.objects.new("rig", bpy.data.armatures.new("rig"))
mesh = bpy.data.meshes.new("skin")
mesh.from_pydata(x, [], faces)
skin = bpy.data.objects.new("skin", mesh)
for o in (rig, skin):
    bpy.context.collection.objects.link(o)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
last = None
names = ("chest", "collar", "my:upper", "lower", "hand")
for name, a, b in zip(names, joints, joints[1:]):
    bone = rig.data.edit_bones.new(name)
    bone.head, bone.tail, bone.parent = a, b, last
    last = bone
bpy.ops.object.mode_set(mode="OBJECT")
for k, name in enumerate(names):
    g = skin.vertex_groups.new(name=name)
    for i, w in enumerate(weights):
        g.add([i], w[k], "REPLACE")
skin.modifiers.new("rig", "ARMATURE").object = rig
rig.rotation_euler.z = skin.rotation_euler.z = 0.6
rig.scale = skin.scale = (2, 2, 2)
bpy.ops.wm.save_as_mainfile(filepath=out)
"""
LOOK = """
import bpy, json, math, sys
rig, skin = bpy.data.objects["rig"], bpy.data.objects["skin"]
def turned(name):
    bone = rig.pose.bones[name]
    rest = bone.bone.parent.matrix_local.inverted() @ bone.bone.matrix_local
    return math.degrees((rest.inverted() @ bone.parent.matrix.inverted() @ bone.matrix).to_quaternion().angle)
def shape():
    bpy.context.view_layer.update()
    return [v.co[:] for v in skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
rest = shape()
goal = bpy.data.objects.new("goal", None)
bpy.context.collection.objects.link(goal)
goal.location = rig.matrix_world @ rig.data.bones["lower"].head_local.lerp(rig.data.bones["chest"].head_local, 0.3)
goal.location.z += 0.5
ik = rig.pose.bones["lower"].constraints.new("IK")
ik.target, ik.chain_count = goal, 2
bpy.context.view_layer.update()
angles = {n: turned(n) for n in ("lower", "helper lower 25", "helper lower 50", "helper lower 75")}
json.dump([rest, angles], open(sys.argv[-1], "w", encoding="utf-8"))
for b in rig.pose.bones:
    for c in b.constraints:
        c.mute = True
rig.pose.bones["lower"].constraints.remove(ik)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-2])
"""


def arm(bend=0.03, off=0.0):
    """A tube along x, its bones, and weights that change too fast at every joint. Below, in the
    armpit, the skin before the shoulder follows the chest, and above it the collarbone."""
    at = np.array([0, 0.1, 0.2, 0.5, 0.8, 1.0])
    joints = np.stack([at, np.zeros(6), bend * np.maximum(at - 0.5, 0) / 0.3], 1)
    along, around = np.linspace(0, 1, 101), np.linspace(0, 2 * np.pi, 16, endpoint=False)
    u, v = (g.ravel() for g in np.meshgrid(along, around, indexing="ij"))
    x = np.stack([u, 0.05 * np.cos(v), 0.05 * np.sin(v) + np.interp(u, at, joints[:, 2])], 1)
    faces = [
        [16 * i + j, 16 * i + (j + 1) % 16, 16 * i + 16 + (j + 1) % 16, 16 * i + 16 + j]
        for i in range(100)
        for j in range(16)
    ]
    past = [np.clip((u - a) / 0.06 + 0.5, 0, 1) for a in at[2:5]]
    collar = np.clip((u - 0.1) / 0.06 + 0.5, 0, 1) * (0.5 + 0.5 * np.sin(v)) * (1 - past[0])
    w = [1 - past[0] - collar, collar, past[0] - past[1], past[1] - past[2], past[2]]
    return x.tolist(), faces, np.stack(w, 1).tolist(), (joints + [0, off, 0]).tolist()


RENAME = """
import bpy, sys
bpy.data.objects["rig"].data.bones["helper lower 50"].name = "elbow half"
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
"""
SHRUG = """
import bpy, json, math, sys
from mathutils import Matrix, Vector
rig, skin = bpy.data.objects["rig"], bpy.data.objects["skin"]
bone = rig.pose.bones["collar"]
axis = bone.bone.matrix_local.to_3x3().inverted() @ Vector((0, 1, 0))
bone.matrix_basis = Matrix.Rotation(math.radians(15), 4, axis)
bpy.context.view_layer.update()
seen = skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
json.dump([v.co[:] for v in seen], open(sys.argv[-1], "w", encoding="utf-8"))
"""


@pytest.fixture
def blender(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("needs Blender")

    def run(file, script, *args):
        cmd = [
            "blender",
            "-b",
            "--disable-autoexec",
            *([tmp_path / file] if file else []),
            "--python-exit-code",
            "9",
        ]
        done = subprocess.run(
            [*map(str, cmd), "-P", str(script), "--", *map(str, args)],
            capture_output=True,
            text=True,
            timeout=300,
        )
        return done.returncode, done.stdout + done.stderr

    def build(name, *parts):
        data, script = tmp_path / "arm.json", tmp_path / "build.py"
        data.write_text(json.dumps([*parts, str(tmp_path / name)]), encoding="utf-8")
        script.write_text(BUILD, encoding="utf-8")
        code, out = run(None, script, data)
        assert code == 0, out

    run.build, run.dir = build, tmp_path
    return run


TOOL = Path(h.__file__)
ALL = ["--bend", "lower", "--raise", "my:upper", "--twist", "hand"]


def test_in_blender_helpers_keep_the_joints_thick_and_follow_ik(blender):
    parts = arm()
    blender.build("in.blend", *parts)
    code, out = blender("in.blend", TOOL, "check", *ALL)
    assert code == 1, out
    for line in ("bend lower", "raise my:upper", "twist hand"):
        assert line in out
    assert out.count("MISS") >= 4, out

    fixed = blender.dir / "out.blend"
    code, out = blender(
        "in.blend", TOOL, "add", *ALL, "--out", fixed, "--sheet", blender.dir / "s.png"
    )
    assert code == 0, out
    assert {p.name for p in blender.dir.glob("s_*.png")} == {
        "s_lower.png",
        "s_my_upper.png",
        "s_hand.png",
    }
    code, out = blender("out.blend", TOOL, "check", *ALL)
    assert code == 0, out
    code, out = blender("out.blend", TOOL, "add", *ALL, "--out", blender.dir / "twice.blend")
    assert code == 1, out
    assert "already sits where" in out

    look = blender.dir / "look.py"
    look.write_text(LOOK, encoding="utf-8")
    code, out = blender("out.blend", look, blender.dir / "still.blend", blender.dir / "look.json")
    assert code == 0, out
    rest, angles = json.loads((blender.dir / "look.json").read_text(encoding="utf-8"))
    assert np.abs(np.array(rest) - parts[0]).max() < 1e-5
    assert angles["lower"] > 30
    for rung in (25, 50, 75):
        assert angles[f"helper lower {rung}"] == pytest.approx(
            angles["lower"] * rung / 100, abs=0.2
        )
    code, out = blender("still.blend", TOOL, "check", "--bend", "lower")
    assert code == 1, out
    assert "MISS" in out


def test_in_blender_the_armpit_stays_with_the_chest_when_the_collarbone_drops(blender):
    blender.build("in.blend", *arm())
    code, out = blender(
        "in.blend", TOOL, "add", "--raise", "my:upper", "--out", blender.dir / "out.blend"
    )
    assert code == 0, out
    script, shapes = blender.dir / "shrug.py", []
    script.write_text(SHRUG, encoding="utf-8")
    for name in ("in", "out"):
        code, out = blender(f"{name}.blend", script, blender.dir / f"{name}.json")
        assert code == 0, out
        shapes.append(
            np.array(json.loads((blender.dir / f"{name}.json").read_text(encoding="utf-8")))
        )
    off = np.linalg.norm(shapes[1] - shapes[0], axis=1).max()
    assert off < 0.002, f"the skin moved {off:.4f} away from where it was without helpers"


def test_in_blender_a_half_bone_at_the_elbow_does_not_block_the_forearm(blender):
    """--finger puts one bone at the elbow that turns half as far, the kind 3d-joint-fix adds."""
    half, both, twice = (blender.dir / f"{n}.blend" for n in ("half", "both", "twice"))
    blender.build("in.blend", *arm())
    code, out = blender("in.blend", TOOL, "add", "--finger", "lower", "--out", half)
    assert code == 0, out
    rename = blender.dir / "rename.py"
    rename.write_text(RENAME, encoding="utf-8")
    code, out = blender("half.blend", rename, half)
    assert code == 0, out
    code, out = blender("half.blend", TOOL, "add", "--twist", "hand", "--out", both)
    assert code == 0, out
    code, out = blender("both.blend", TOOL, "check", "--finger", "lower", "--twist", "hand")
    assert code == 0, out
    for spec in (("--twist", "hand"), ("--bend", "lower")):
        code, out = blender("both.blend", TOOL, "add", *spec, "--out", twice)
        assert code == 1, out
        assert "already sits where" in out


@pytest.mark.parametrize(
    ("shape", "says"),
    [({"bend": 0}, "straight at rest"), ({"off": 0.5}, "outside the skin")],
)
def test_in_blender_a_joint_it_cannot_judge_is_refused_and_nothing_is_saved(blender, shape, says):
    blender.build("in.blend", *arm(**shape))
    code, out = blender(
        "in.blend", TOOL, "add", "--bend", "lower", "--out", blender.dir / "out.blend"
    )
    assert code == 1, out
    assert says in out
    assert not (blender.dir / "out.blend").exists()


def test_in_blender_a_straight_arm_bends_the_way_it_is_told(blender):
    blender.build("in.blend", *arm(bend=0))
    code, out = blender(
        "in.blend", TOOL, "add", "--bend", "lower:-x", "--out", blender.dir / "out.blend"
    )
    assert code == 0, out
