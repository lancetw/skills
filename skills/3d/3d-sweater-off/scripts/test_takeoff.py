"""Runs takeoff.py the way the skill does, on a sleeve around one arm that points along x."""

import json
import math
import struct
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).with_name("takeoff.py")
FPS, SECONDS = 60, 1.5
AROUND, ROWS, STEP = 16, 14, 0.015
ARM = 0.03


def scene(slip=0.4, relaxed=0.17, lift=0.0, **cloth):
    """The hand holds the cuff from 0.2 s and moves out along x by slip. The arm moves up by lift
    within one frame, faster than any contact can follow."""
    r = ARM + 0.006
    verts = [
        [0.30 + STEP * i, r * math.cos(a), 1 + r * math.sin(a)]
        for i in range(ROWS)
        for a in (2 * math.pi * j / AROUND for j in range(AROUND))
    ]
    faces = [
        [i * AROUND + j, i * AROUND + k, (i + 1) * AROUND + k, (i + 1) * AROUND + j]
        for i in range(ROWS - 1)
        for j in range(AROUND)
        for k in [(j + 1) % AROUND]
    ]
    upper, lower, hand = [], [], []
    for f in range(round(FPS * SECONDS) + 1):
        z = 1 + (lift if f > 30 else 0)
        upper.append([[0, 0, z], [0.25, 0, z]])
        lower.append([[0.25, 0, z], [0.6, 0, z]])
        x = 0.52 + slip * min(1, max(0, f / FPS - 0.3))
        hand.append([[x, 0.1, 1], [x, 0.045, 1]])
    turn = [[[1, 0, 0], [0, 1, 0], [0, 0, 1]]] * len(hand)
    return {
        "fps": FPS,
        "verts": verts,
        "faces": faces,
        "capsules": [
            {"name": "upper", "r": [ARM, ARM], "ends": upper},
            {"name": "lower", "r": [ARM, ARM], "ends": lower},
            {"name": "hand", "r": [0.01, 0.01], "ends": hand, "rot": turn},
        ],
        "limbs": {"arm": ["upper", "lower"]},
        "openings": {
            "cuff": {"vertex": (ROWS - 1) * AROUND, "relaxed": relaxed, "limb": "arm"},
            "top": {"vertex": 0, "relaxed": 0.22, "limb": "arm"},
        },
        "grabs": [{"capsule": "hand", "from": 0.2, "to": 9, "opening": "cuff"}],
        "cloth": cloth,
    }


def run(tmp_path, data):
    (tmp_path / "scene.json").write_text(json.dumps(data), encoding="utf-8")
    out = tmp_path / "out.pc2"
    done = subprocess.run(
        ["uv", "run", "--script", str(SCRIPT), str(tmp_path / "scene.json"), str(out)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return done.returncode, done.stdout + done.stderr, out


def test_a_pulled_sleeve_comes_off_and_the_cache_holds_every_frame(tmp_path):
    data = scene()
    code, text, out = run(tmp_path, data)
    assert code == 0, text
    assert "ok   cuff came off arm" in text and "ok   top came off arm" in text
    raw = out.read_bytes()
    magic, _, points, _, _, frames = struct.unpack("<12siiffi", raw[:32])
    assert (magic, points, frames) == (b"POINTCACHE2\0", len(data["verts"]), 91)
    assert len(raw) == 32 + 12 * points * frames
    first = struct.unpack("<3f", raw[32:44])
    assert math.dist(first, data["verts"][0]) < 1e-6


def test_a_sleeve_nobody_pulls_far_enough_is_still_on(tmp_path):
    code, text, _ = run(tmp_path, scene(slip=0.05))
    assert code == 1
    assert "MISS cuff is still around arm" in text


def test_a_hand_too_weak_for_the_cloth_lets_it_slide(tmp_path):
    code, text, _ = run(tmp_path, scene(grip=0.05))
    assert code == 1
    assert "is still around arm" in text


def test_an_arm_that_breaks_out_through_the_cloth_does_not_count_as_off(tmp_path):
    data = scene(slip=0.05, lift=0.3)
    code, text, _ = run(tmp_path, data)
    assert code == 1
    assert "cut through arm" in text


def test_an_opening_that_starts_beside_its_limb_is_refused(tmp_path):
    data = scene()
    data["verts"] = [[x, y, z + 0.2] for x, y, z in data["verts"]]
    code, text, out = run(tmp_path, data)
    assert code == 1
    assert "MISS cuff is not around arm on frame 0" in text
    assert not out.exists()


def test_a_rim_goes_back_to_its_relaxed_length_once_it_is_off(tmp_path):
    data = scene(relaxed=0.17)  # 0.22 as worn
    data["grabs"][0]["to"] = 1.3
    _, text, _ = run(tmp_path, data)
    line = next(row for row in text.splitlines() if "cuff came off" in row)
    assert 0.15 < float(line.split(" at the end")[0].split()[-1]) < 0.19


def test_without_an_output_only_the_quick_checks_run(tmp_path):
    (tmp_path / "scene.json").write_text(json.dumps(scene()), encoding="utf-8")
    done = subprocess.run(
        ["uv", "run", "--script", str(SCRIPT), str(tmp_path / "scene.json")],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert done.returncode == 0
    assert "came off" not in done.stdout


def test_a_hand_that_reaches_for_nothing_fails(tmp_path):
    data = scene(slip=0.0)
    for ends in data["capsules"][2]["ends"]:
        ends[0][1] = ends[1][1] = 0.4
    code, text, _ = run(tmp_path, data)
    assert code == 1
    assert "MISS grab hand" in text


def test_a_hand_inside_the_arm_is_reported(tmp_path):
    data = scene()
    for f in range(60, 70):
        data["capsules"][2]["ends"][f] = [[0.4, 0.1, 1], [0.4, 0.0, 1]]
    data["limbs"]["other"] = ["upper", "hand"]
    _, text, _ = run(tmp_path, data)
    assert "tight at 1.00 s: lower and hand" in text
