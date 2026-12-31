"""A made-up foot whose skin follows the bones badly must come out right on tiptoe and pointed."""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
import tiptoe

JOINTS = tiptoe.Joints(np.array([0, 0, 0.4]), np.array([0, 0, 0.07]), np.array([0, 0.125, 0.02]))


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def boot():
    """Rest skin of a foot, open at the top: the surface of blocks of 1 cm, rounded."""
    solid = {(x, y, z) for x in range(-4, 4) for y in range(-4, 4) for z in range(22)}
    top = lambda y: 6 if y < 0 else max(4, min(9, 12 - y))  # noqa: E731
    solid |= {(x, y, z) for x in range(-4, 4) for y in range(-7, 20) for z in range(top(y))}
    index, faces = {}, []
    for c in sorted(solid):
        for axis in range(3):
            for side in (0, 1):
                beside = list(c)
                beside[axis] += 2 * side - 1
                if tuple(beside) in solid or beside[2] == 22:
                    continue
                a, b = (axis + 1) % 3, (axis + 2) % 3
                ring = []
                for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))[:: 2 * side - 1]:
                    p = list(c)
                    p[axis] += side
                    p[a] += i
                    p[b] += j
                    ring.append(index.setdefault(tuple(p), len(index)))
                faces.append(ring)
    x = np.array(list(index), float) / 100
    edges = np.array([(f[k - 1], f[k]) for f in faces for k in range(4)])
    keep = (x[:, 2] > 0.215) | (x[:, 2] < 1e-9)
    for _ in range(6):
        mean = tiptoe.scatter(edges[:, 0], x[edges[:, 1]], len(x))
        mean /= np.bincount(edges[:, 0], minlength=len(x))[:, None]
        x = np.where(keep[:, None], x, mean)
    return x, faces


def careless(x):
    """Shin, foot and toe weights with both changes too wide, and the toes' too far forward."""
    toes = smooth((x[:, 1] - 0.125) / 0.05) * (x[:, 2] < 0.08)
    shin = smooth((x[:, 2] - 0.03) / 0.09)
    return np.stack([shin, (1 - shin) * (1 - toes), (1 - shin) * toes], 1)


@pytest.fixture(scope="module")
def foot():
    return tiptoe.Foot(*boot(), JOINTS)


def skinned(foot, pitch, toes):
    move = np.stack([m(foot.x) for m in foot.bones(pitch, toes)], 1)
    return (careless(foot.x)[:, :, None] * move).sum(1)


def misses(got):
    return [k for k, (low, high) in tiptoe.LIMITS.items() if k in got and not low <= got[k] <= high]


TIPTOE = [(30, 30, True), (60, 60, True)]
POINTED = (75, 0, False)


@pytest.mark.parametrize("pose", TIPTOE)
def test_careless_weights_miss_on_tiptoe(foot, pose):
    assert misses(foot.measure(skinned(foot, *pose[:2]), *pose))


@pytest.mark.parametrize("pose", [*TIPTOE, POINTED])
def test_the_settled_foot_passes(foot, pose):
    after = foot.settled(skinned(foot, *pose[:2]), *pose[:2])
    assert not misses(foot.measure(after, *pose)), foot.measure(after, *pose)


def out_of_shape(rest, now):
    """How far a patch of skin is from its rest shape, wherever it has moved and turned to."""
    rest, now = rest - rest.mean(0), now - now.mean(0)
    u, _, vt = np.linalg.svd(rest.T @ now)
    return np.linalg.norm(rest @ u @ vt - now, axis=1).max()


def test_heel_and_toe_tips_keep_the_shape_they_have_at_rest(foot):
    heel = (foot.x[:, 1] < -0.05) & (foot.x[:, 2] < 0.05)
    tips = foot.x[:, 1] > 0.17
    pointed = foot.settled(skinned(foot, *POINTED[:2]), *POINTED[:2])
    tiptoe60 = foot.settled(skinned(foot, *TIPTOE[1][:2]), *TIPTOE[1][:2])
    assert out_of_shape(foot.x[heel], pointed[heel]) < 0.003
    assert out_of_shape(foot.x[tips], tiptoe60[tips]) < 0.002


def test_skin_next_to_the_rest_of_the_leg_does_not_move():
    x, faces = boot()
    faces = [f for f in faces if x[f, 2].max() < 0.14 or x[f, 1].mean() > 0]  # an uneven cut
    used = np.unique(faces)
    foot = tiptoe.Foot(x[used], np.searchsorted(used, faces).tolist(), JOINTS)
    before = skinned(foot, *POINTED[:2])
    moved = np.linalg.norm(foot.settled(before, *POINTED[:2]) - before, axis=1)
    low_side = (foot.x[:, 1] < -0.02) & (
        foot.x[:, 2] > foot.x[foot.x[:, 1] < -0.02, 2].max() - 0.004
    )
    assert low_side.any()
    assert moved[low_side].max() < 1e-4


def test_a_foot_at_rest_is_left_alone(foot):
    assert np.abs(foot.settled(foot.x, 0, 0) - foot.x).max() < 1e-6


def test_settling_does_not_depend_on_where_the_foot_is_or_how_it_is_turned(foot):
    rng = np.random.default_rng(7)
    start, goal = skinned(foot, 60, 0), foot.bones(60, 0)[1](foot.x)
    settle = lambda s, g: tiptoe.settle(foot.x, s, foot.edges, g, foot.hold)  # noqa: E731
    want = settle(start, goal)
    for _ in range(3):
        turn = np.linalg.qr(rng.normal(size=(3, 3)))[0]
        turn *= np.sign(np.linalg.det(turn))
        by = rng.normal(size=3)
        assert np.abs(settle(start @ turn + by, goal @ turn + by) - (want @ turn + by)).max() < 2e-4


def test_vertices_split_by_a_uv_seam_stay_together(foot):
    x, faces = boot()
    split = np.array([x[i] for f in faces for i in f])  # every face on its own
    apart = tiptoe.Foot(split, [list(range(4 * k, 4 * k + 4)) for k in range(len(faces))], JOINTS)
    assert len(apart.x) == len(foot.x)
    assert len(apart.edges) == len(foot.edges)


def test_a_foot_made_for_heels_is_refused():
    x, faces = boot()
    x[:, 2] += 0.05 * smooth(1 - x[:, 1] / 0.12)
    with pytest.raises(SystemExit, match="flat"):
        tiptoe.Foot(x, faces, JOINTS)


BUILD = """
import bpy, json, sys
x, faces, weights, out = json.load(open(sys.argv[-1], encoding="utf-8"))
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
for name, a, b in (("shin", (0, 0, .4), (0, 0, .07)), ("foot", (0, 0, .07), (0, .125, .02)), ("toe", (0, .125, .02), (0, .2, .02))):
    bone = rig.data.edit_bones.new(name)
    bone.head, bone.tail, bone.parent = a, b, last
    last = bone
bpy.ops.object.mode_set(mode="OBJECT")
for k, name in enumerate(("shin", "foot", "toe")):
    g = skin.vertex_groups.new(name=name)
    for i, w in enumerate(weights):
        g.add([i], w[k], "REPLACE")
skin.modifiers.new("rig", "ARMATURE").object = rig
rig.rotation_euler.z = 0.6
skin.rotation_euler.z = 0.6
bpy.ops.wm.save_as_mainfile(filepath=out)
"""


@pytest.mark.skipif(not shutil.which("blender"), reason="needs Blender")
def test_in_blender_the_saved_file_passes_and_its_keys_follow_the_bones(tmp_path):
    def blender(*args):
        return subprocess.run(
            ["blender", "-b", *map(str, args)], capture_output=True, text=True, timeout=300
        )

    x, faces = boot()
    data, build = tmp_path / "foot.json", tmp_path / "build.py"
    data.write_text(
        json.dumps([x.tolist(), faces, careless(x).tolist(), str(tmp_path / "in.blend")]),
        encoding="utf-8",
    )
    build.write_text(BUILD, encoding="utf-8")
    blender("-P", build, "--", data)
    script = Path(tiptoe.__file__)
    broken = blender(tmp_path / "in.blend", "-P", script, "--", "check", "--foot", "foot")
    assert broken.returncode == 1, broken.stdout + broken.stderr
    assert "MISS" in broken.stdout
    too_low = blender(
        tmp_path / "in.blend", "-P", script, "--", "check", "--foot", "foot", "--limit", "50"
    )
    assert "--limit must be over 60" in too_low.stdout + too_low.stderr
    fixed = blender(
        tmp_path / "in.blend",
        "-P",
        script,
        "--",
        "fix",
        "--foot",
        "foot",
        "--out",
        tmp_path / "out.blend",
        "--sheet",
        tmp_path / "sheet.png",
    )
    assert fixed.returncode == 0, fixed.stdout + fixed.stderr
    assert (tmp_path / "sheet_foot.png").exists()
    twice = blender(
        tmp_path / "out.blend",
        "-P",
        script,
        "--",
        "fix",
        "--foot",
        "foot",
        "--out",
        tmp_path / "twice.blend",
    )
    assert twice.returncode == 0, twice.stdout + twice.stderr
    for file in ("out.blend", "twice.blend"):
        again = blender(tmp_path / file, "-P", script, "--", "check", "--foot", "foot")
        assert again.returncode == 0, again.stdout + again.stderr
        assert "MISS" not in again.stdout
