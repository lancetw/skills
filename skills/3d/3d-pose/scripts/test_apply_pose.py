"""Poses a made-up character with random turns and checks that Blender's bones end up where the doll's point."""

import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("apply_pose.py")
BLENDER = shutil.which("blender")
pytestmark = pytest.mark.skipif(BLENDER is None, reason="needs blender on the PATH")

# Joints with the left arm out to the side (A or T pose) and a character that looks along -y; build() turns it around.
BUILD = """
import bpy, sys
from mathutils import Matrix, Vector
out, arms, back, sleeves = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
drop = {"T": 0, "A": -0.7}[arms]
joints = {"pelvis": ((0, 0, 1), (0, 0, 1.2), None), "spine": ((0, 0, 1.2), (0, 0, 1.5), "pelvis"), "head": ((0, 0, 1.5), (0, 0, 1.8), "spine")}
for s, x in (("L", 1), ("R", -1)):
    a = [Vector((x * (0.2 + r), 0.02 * k, 1.45 + r * drop)) for k, r in enumerate((0, 0.3, 0.55, 0.65))]
    joints |= {f"upperArm{s}": (a[0], a[1], "spine"), f"foreArm{s}": (a[1], a[2], f"upperArm{s}"), f"hand{s}": (a[2], a[3], f"foreArm{s}")}
    joints |= {f"thigh{s}": ((x * 0.1, 0, 0.95), (x * 0.12, -0.02, 0.5), "pelvis"), f"shin{s}": ((x * 0.12, -0.02, 0.5), (x * 0.12, 0, 0.08), f"thigh{s}")}
    joints |= {f"foot{s}": ((x * 0.12, 0, 0.08), (x * 0.12, -0.12, 0.02), f"shin{s}"), f"toes{s}": ((x * 0.12, -0.12, 0.02), (x * 0.12, -0.18, 0.02), f"foot{s}")}
    if sleeves == "helper":
        joints[f"sleeve{s}"] = (a[0], a[0] + Vector((0, 0, 0.05)), "spine")
turn = Matrix.Rotation(3.14159265 if back == "back" else 0, 3, "Z")
data = bpy.data.armatures.new("rig"); rig = bpy.data.objects.new("rig", data); bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
for name, (head, tail, parent) in joints.items():
    b = data.edit_bones.new(name); b.head, b.tail = turn @ Vector(head), turn @ Vector(tail)
    b.parent = parent and data.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")
verts, owner = [], []
for name, (head, tail, _) in joints.items():
    if name.startswith("sleeve"):
        continue
    carrier = name.replace("upperArm", "sleeve") if sleeves == "helper" and name.startswith("upperArm") else name
    for i in range(31):
        verts.append(turn @ Vector(head).lerp(Vector(tail), i / 30)); owner.append(carrier)
mesh = bpy.data.meshes.new("skin"); mesh.from_pydata(verts, [], []); skin = bpy.data.objects.new("skin", mesh)
bpy.context.scene.collection.objects.link(skin); skin.parent = rig; skin.modifiers.new("rig", "ARMATURE").object = rig
for i, name in enumerate(owner):
    (skin.vertex_groups.get(name) or skin.vertex_groups.new(name=name)).add([i], 1, "REPLACE")
script = bpy.data.texts.new("startup.py"); script.use_module = True
script.write(f"open({out + '.ran'!r}, 'w').close()")
bpy.ops.wm.save_as_mainfile(filepath=out)
"""

SIDE = ("upperArm", "foreArm", "hand", "thigh", "shin", "foot", "toes")
MAP = {"armature": "rig", "pelvis": "pelvis", "spine": ["spine"], "head": "head"}
MAP |= {s: {k: k + s for k in SIDE} for s in "LR"}


def random_turn(rng):
    q = [rng.gauss(0, 1) for _ in range(4)]
    size = sum(v * v for v in q) ** 0.5
    return [v / size for v in q]


def down(q):
    """Where straight down goes after the turn [x, y, z, w]; the doll has y up."""
    x, y, z, w = q
    return [-2 * (x * y - w * z), -(1 - 2 * (x * x + z * z)), -2 * (y * z + w * x)]


def random_pose(seed):
    rng = random.Random(seed)
    names = ["pelvis", "chest", "head", *(k + s for k in SIDE for s in "LR")]
    turn = {n: random_turn(rng) for n in names}
    now = {n: down(q) for n, q in turn.items() if n[:-1] in SIDE[:5]}
    return {"name": "random", "turn": turn, "now": now, "finger": {}, "touches": [], "lowest": 0.3}


def run(tmp_path, seed, *shape, script=SCRIPT, names=MAP, more=(), blender=()):
    char, builder = tmp_path / "char.blend", tmp_path / "build.py"
    builder.write_text(BUILD, encoding="utf-8")
    subprocess.run(
        [BLENDER, "-b", "--python-exit-code", "1", "--python", builder, "--", char, *shape],
        check=True,
        capture_output=True,
    )
    (tmp_path / "pose.json").write_text(json.dumps(random_pose(seed)), encoding="utf-8")
    (tmp_path / "map.json").write_text(json.dumps(names), encoding="utf-8")
    done = subprocess.run(
        [
            BLENDER,
            "-b",
            *blender,
            "--python-exit-code",
            "1",
            "--python",
            script,
            "--",
            char,
            "--pose",
            tmp_path / "pose.json",
            "--map",
            tmp_path / "map.json",
            "--out",
            tmp_path / "posed.blend",
            *more,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    found = [line for line in done.stdout.splitlines() if line.startswith("RESULT ")]
    return json.loads(found[0][7:]) if found else done.stdout + done.stderr


@pytest.mark.parametrize(
    ("seed", "shape"),
    [
        (1, ("T", "front", "plain")),
        (2, ("A", "front", "plain")),
        (3, ("T", "back", "plain")),
        (4, ("A", "back", "helper")),
    ],
)
def test_limbs_point_where_the_dolls_do(tmp_path, seed, shape):
    result = run(tmp_path, seed, *shape)
    assert result["worst"][1] <= 0.1, result
    assert result["lowest"][1] == pytest.approx(30, abs=0.1), (
        "an airborne pose keeps the doll's height"
    )
    assert result["leftBehind"] == {}


def test_a_sleeve_that_stays_in_the_rest_pose_is_reported(tmp_path):
    still = tmp_path / "still.py"
    text = SCRIPT.read_text(encoding="utf-8")
    assert "self.helpers = self.stray()" in text
    still.write_text(
        text.replace("self.helpers = self.stray()", "self.helpers = {}"), encoding="utf-8"
    )
    result = run(tmp_path, 4, "A", "back", "helper", script=still)
    assert {limb for limb, _ in result["leftBehind"]["skin"]} & {"upperArmL", "upperArmR"}


def test_left_and_right_swapped_is_refused(tmp_path):
    result = run(tmp_path, 1, "T", "front", "plain", names=MAP | {"L": MAP["R"], "R": MAP["L"]})
    assert "left and right are swapped" in result


def test_a_shifted_hand_arrives_or_says_how_far_it_missed(tmp_path):
    near = run(tmp_path, 1, "T", "back", "plain", more=["--shift", "handR=1,-2,1"])
    assert near["shiftMissedCm"] == {"handR": 0.0}
    far = run(tmp_path, 1, "T", "back", "plain", more=["--shift", "handR=0,200,0"])
    assert far["shiftMissedCm"]["handR"] > 50


def test_a_script_inside_the_character_file_does_not_run(tmp_path):
    result = run(tmp_path, 1, "T", "front", "plain", blender=["--enable-autoexec"])
    assert "worst" in result
    assert not (tmp_path / "char.blend.ran").exists()
