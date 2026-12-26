import math

import pytest
import sway

FPS = 60
# Tip travel up and down in a 10 km/h run, part 8 of the source.
RUN_MM = {"none": 85, "bikini": 67, "bra": 51, "sports": 40}


def benched(**freq):
    return sway.bake(sway.bench(FPS), {**sway.frequencies("bra"), **freq})


def misses(rows, garment="bra", fps=FPS):
    return [name for name, _, _, ok in sway.judge(rows, sway.frequencies(garment), fps) if not ok]


@pytest.mark.parametrize("garment", RUN_MM)
def test_shake_reproduces_the_source_run(garment):
    rows = sway.bake(sway.bench(FPS), sway.frequencies(garment))
    assert sway.bench_numbers(rows)["shake travel mm"] == pytest.approx(RUN_MM[garment], rel=0.03)


def test_ring_recovers_the_set_frequency_and_damping():
    freq, ratio = sway.ring(benched(), "side", sway.STEPS["side"])
    assert freq == pytest.approx(3.9, rel=0.03)
    assert ratio == pytest.approx(sway.DAMPING, abs=0.02)


@pytest.mark.parametrize("fps", [30, 60, 120])
def test_the_model_passes_its_own_bench_at_any_frame_rate(fps):
    rows = sway.bake(sway.bench(fps), sway.frequencies("bra"))
    assert misses(rows, fps=fps) == []


def test_bench_catches_wrong_rigs(monkeypatch):
    fast = misses(benched(side=4.9))
    assert "side ring Hz" in fast
    assert all(name.startswith("side") for name in fast)
    assert "shake travel mm" in misses(benched(up=2.7))
    assert "shake travel mm" in misses([(r[0], 0.0, 0.0, 0.0) for r in benched()])
    monkeypatch.setattr(sway, "DAMPING", 0.03)
    loose = benched()
    monkeypatch.undo()
    assert "side damping" in misses(loose)


def test_bench_catches_a_reversed_axis():
    flipped = [(t, side, forward, -up) for t, side, forward, up in benched()]
    assert misses(flipped) == ["up likeness"]


def test_the_measured_point_may_rest_off_the_track():
    # A garment vertex sits a few millimetres in front of the skin the track was made from.
    assert misses([(t, side, forward + 0.004, up) for t, side, forward, up in benched()]) == []


def test_a_bone_that_only_turns_is_not_failed_for_forward():
    # A 90 mm bone: swinging up or sideways pulls the tip back along an arc.
    arc = [
        (t, side, math.sqrt(0.09**2 - side**2 - up**2) - 0.09, up) for t, side, _, up in benched()
    ]
    assert sway.travel(arc, "forward") > 0.002
    assert misses(arc) == []


def test_leaning_shifts_the_tip_and_standing_does_not():
    upright = [(i / FPS, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1) for i in range(5 * FPS)]
    assert sway.bake(upright, sway.frequencies("none"))[-1][1:] == pytest.approx(
        (0, 0, 0), abs=1e-9
    )
    # On the left side, the character's left axis points down.
    lying = [(*r[:4], 0, 0, -1, 0, 1, 0, 1, 0, 0) for r in upright]
    side = sway.bake(lying, sway.frequencies("none"))[-1][1]
    assert side == pytest.approx(sway.G / (2 * math.pi * 2.7) ** 2, rel=0.02)


def test_loop_closes_while_the_character_moves_forward():
    n = 22
    turn = [2 * math.pi * i / n for i in range(n + 1)]
    track = [
        (
            i / 30,
            0.02 * math.sin(a),
            2.8 * i / 30,
            0.039 * math.sin(2 * a),
            1,
            0,
            0,
            0,
            1,
            0,
            0,
            0,
            1,
        )
        for i, a in enumerate(turn)
    ]
    out = sway.looped(track, sway.frequencies("bra"), (0, 0, 1))
    assert out[0][1:] == pytest.approx(out[-1][1:], abs=2e-4)
    assert sway.travel(out, "up") > 0.03


def test_bigger_is_slower_and_more_so_sideways():
    small, big = sway.frequencies("bra", 300), sway.frequencies("bra", 1200)
    assert small["up"] > big["up"]
    assert small["side"] / big["side"] > small["up"] / big["up"]
