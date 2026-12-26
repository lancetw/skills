#!/usr/bin/env python3
"""Reduced chest-sway model: one damped mass per side, driven by the ribcage.

Track CSV, one row per frame, header required (metres, seconds, world space):
    t, px,py,pz, sx,sy,sz, fx,fy,fz, ux,uy,uz
p is where the tip would be if it were rigid with the ribcage. s, f and u are the ribcage's unit
axes: to the character's left, forward and up.
Tip CSV: t, x,y,z, the real tip in world space on the same frames.
Sway CSV (what bake prints): t, side,forward,up, the offset along those axes.
"""

import argparse
import csv
import math
import sys

# Ring frequencies in Hz. side: the source's 3D model. up: fitted here so that the bench shake gives
# the source's tip travel in a 10 km/h run. forward: no source, set equal to up.
GARMENTS = {
    "none": {"side": 2.7, "up": 3.60},
    "bikini": {"side": 3.7, "up": 3.86},
    "bra": {"side": 3.9, "up": 4.20},
    "sports": {"side": 4.7, "up": 4.56},
}
DAMPING = 0.18  # fitted here, the source publishes none
REF_ML = 740  # the source's one body, per side
G = 9.81
AXES = ("side", "forward", "up")
TRACK = "t px py pz sx sy sz fx fy fz ux uy uz".split()

# The bench: the source's torso travel at 10 km/h, then a small jump along each axis.
SHAKE_HZ, SHAKE_M, SHAKE_END = 2.7, 0.078, 6.0
STEP_M = 0.02
STEPS = {"up": 8.0, "side": 10.0, "forward": 12.0}
BENCH_END = 14.0


def frequencies(garment, ml=REF_ML):
    """Bigger is slower, and more so sideways. Exponents: the source's fits for depth plus radius."""
    base, size = GARMENTS[garment], ml / REF_ML
    up = base["up"] * size**-0.18
    return {"side": base["side"] * size**-0.38, "forward": up, "up": up}


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def spline(a, b, c, d, k):
    """Catmull-Rom: straight lines between frames would jerk the mass at every frame."""
    return tuple(
        q + 0.5 * k * (r - p + k * (2 * p - 5 * q + 4 * r - s + k * (3 * (q - r) + s - p)))
        for p, q, r, s in zip(a, b, c, d)
    )


def bake(track, freq, world_up=(0, 0, 1), dt=1 / 1920):
    """Offsets along the ribcage axes. The modelled shape already hangs in gravity, so only the
    change of gravity against the upright ribcage pushes the mass."""
    w = [2 * math.pi * freq[a] for a in AXES]
    pos = [r[1:4] for r in track]
    axes = [(r[4:7], r[7:10], r[10:13]) for r in track]
    x, out, last = list(pos[0]), [(track[0][0], 0.0, 0.0, 0.0)], len(track) - 1
    v = [(b - a) / (track[1][0] - track[0][0]) for a, b in zip(pos[0], pos[1])]
    for i in range(last):
        span = track[i + 1][0] - track[i][0]
        n = max(1, math.ceil(span / dt))
        h = span / n
        ends = pos[max(i - 1, 0)], pos[i], pos[i + 1], pos[min(i + 2, last)]
        base = pos[i]
        for j in range(1, n + 1):
            k = j / n
            new = spline(*ends, k)
            bv = [(b - a) / h for a, b in zip(base, new)]
            base = new
            frame = [[a + k * (b - a) for a, b in zip(p, q)] for p, q in zip(axes[i], axes[i + 1])]
            force = [0.0, 0.0, 0.0]
            for a, axis in enumerate(frame):
                off = dot([p - q for p, q in zip(x, base)], axis)
                vel = dot([p - q for p, q in zip(v, bv)], axis)
                gravity = G * ((a == 2) - dot(world_up, axis))
                acc = gravity - w[a] ** 2 * off - 2 * DAMPING * w[a] * vel
                force = [f + acc * c for f, c in zip(force, axis)]
            v = [p + f * h for p, f in zip(v, force)]
            x = [p + q * h for p, q in zip(x, v)]
        out.append((track[i + 1][0], *offset(track[i + 1], x)))
    return out


def offset(row, tip):
    d = [p - q for p, q in zip(tip, row[1:4])]
    return tuple(dot(d, row[k : k + 3]) for k in (4, 7, 10))


def looped(track, freq, world_up):
    """Repeat a cycle, closing frame included, until the start-up ring has died out."""
    m = len(track) - 1
    period = track[-1][0] - track[0][0]
    shift = [b - a for a, b in zip(track[0][1:4], track[-1][1:4])]
    reps = math.ceil(4 / period) + 1
    rows = [
        (r[0] + n * period, *(p + n * s for p, s in zip(r[1:4], shift)), *r[4:])
        for n in range(reps + 1)
        for r in track[:-1]
    ]
    # One cycle runs on after the one that is kept, so the seam has a next frame to curve toward.
    kept = bake(rows, freq, world_up)[(reps - 1) * m : reps * m + 1]
    return [(r[0], *o[1:]) for r, o in zip(track, kept)]


def bench(fps):
    """Shake up and down, stop, then jump once along each axis and hold. Left +x, forward +y, up +z."""
    rows = []
    for i in range(round(BENCH_END * fps) + 1):
        t = i / fps
        p = {a: STEP_M * (t >= at) for a, at in STEPS.items()}
        if t < SHAKE_END:
            p["up"] += SHAKE_M / 2 * math.sin(2 * math.pi * SHAKE_HZ * t)
        rows.append((t, p["side"], p["forward"], p["up"], 1, 0, 0, 0, 1, 0, 0, 0, 1))
    return rows


def ring(sway, axis, start):
    """Frequency and damping ratio of the swing after a jump, from its first zero crossings."""
    k = AXES.index(axis) + 1
    rows = [(r[0], r[k]) for r in sway if start <= r[0] < start + 1.9]
    cross, peaks, peak = [], [], 0.0
    for (t0, a), (t1, b) in zip(rows, rows[1:]):
        peak = max(peak, abs(a))
        if a * b < 0:
            cross.append(t0 + (t1 - t0) * a / (a - b))
            peaks.append(peak)
            peak = 0.0
        if len(cross) == 4:
            break
    if len(cross) < 3 or peaks[-1] < STEP_M / 200:
        return None  # it creeps back without swinging
    damped = (len(cross) - 1) / (2 * (cross[-1] - cross[0]))
    # The first peak is the jump itself, which one frame of delay can blunt.
    decay = math.log(peaks[1] / peaks[-1]) / (len(peaks) - 2)
    ratio = decay / math.hypot(math.pi, decay)
    return damped / math.sqrt(1 - ratio**2), ratio


def travel(sway, axis, start=-math.inf, end=math.inf):
    k = AXES.index(axis) + 1
    values = [r[k] for r in sway if start <= r[0] < end]
    return max(values) - min(values)


def bench_numbers(sway):
    out = {"shake travel mm": 1000 * travel(sway, "up", SHAKE_END - 2, SHAKE_END)}
    for axis, start in STEPS.items():
        found = ring(sway, axis, start)
        out[f"{axis} ring Hz"], out[f"{axis} damping"] = found or (math.nan, math.nan)
    return out


def judge(sway, freq, fps):
    """(name, got, wanted, ok): the measured rig against this model on the same bench."""
    model = bake(bench(fps), freq)
    # The bench starts at rest, so a constant offset is only where the measured point sits.
    sway = [(r[0], *(v - rest for v, rest in zip(r[1:], sway[0][1:]))) for r in sway]
    want, got = bench_numbers(model), bench_numbers(sway)
    for k, axis in enumerate(AXES, 1):  # travel and ring look the same on a reversed axis
        want[f"{axis} likeness"] = 1.0
        got[f"{axis} likeness"] = correlation([r[k] for r in sway], [r[k] for r in model])
    # A bone that only turns cannot move its tip forward, so the forward jump leaves it at rest.
    if travel(sway, "forward", STEPS["forward"]) < STEP_M / 20:
        want = {k: v for k, v in want.items() if "forward" not in k}

    def slack(name):
        return 0.06 if "damping" in name else 0.2 if "likeness" in name else 0.1 * want[name]

    return [(k, got[k], want[k], abs(got[k] - want[k]) <= slack(k)) for k in want]


def correlation(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    a, b = [x - ma for x in a], [x - mb for x in b]
    size = math.sqrt(dot(a, a) * dot(b, b))
    return dot(a, b) / size if size else 0.0


def lag(track, sway):
    """Seconds the up-down sway trails the ribcage's own up-down, best match within 0.2 s."""
    fps = (len(track) - 1) / (track[-1][0] - track[0][0])
    body, tip = [r[3] for r in track], [r[3] for r in sway]
    reach = min(round(0.2 * fps), len(track) // 2)
    best = max(range(reach + 1), key=lambda n: correlation(body[: len(body) - n], tip[n:]))
    return best / fps


def read(path, columns):
    with open(path, newline="", encoding="utf-8") as f:
        rows = [tuple(float(r[c]) for c in columns) for r in csv.DictReader(f)]
    if len(rows) < 3 or any(b[0] <= a[0] for a, b in zip(rows, rows[1:])):
        sys.exit(f"{path}: needs at least 3 rows with rising t")
    return rows


def show(columns, rows):
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(columns)
    out.writerows([f"{v:.6f}" for v in r] for r in rows)


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    c = {
        "bench": sub.add_parser("bench", help="print the test track"),
        "bake": sub.add_parser("bake", help="track -> sway"),
        "judge": sub.add_parser("judge", help="bench tip against the model, exit 1 on a miss"),
        "measure": sub.add_parser(
            "measure", help="track + tip of a real animation -> travel and lag"
        ),
    }
    c["bench"].add_argument("--fps", type=float, default=60)
    for name in ("bake", "judge", "measure"):
        c[name].add_argument("track")
        c[name].add_argument("--world-up", choices="yz", default="z")
    for name in ("judge", "measure"):
        c[name].add_argument("tip")
    for name in ("bake", "judge"):
        c[name].add_argument("--garment", choices=GARMENTS, required=True)
        c[name].add_argument("--ml", type=float, default=REF_ML, help="volume per side")
    c["bake"].add_argument(
        "--loop", action="store_true", help="track is one cycle, closing frame included"
    )
    a = p.parse_args()

    if a.cmd == "bench":
        return show(TRACK, bench(a.fps))
    track = read(a.track, TRACK)
    world_up = (0, 1, 0) if a.world_up == "y" else (0, 0, 1)
    if a.cmd == "bake":
        run = looped if a.loop else bake
        return show(("t", *AXES), run(track, frequencies(a.garment, a.ml), world_up))
    tip = read(a.tip, ("t", "x", "y", "z"))
    if len(tip) != len(track):
        sys.exit(f"{len(track)} track rows but {len(tip)} tip rows")
    sway = [(r[0], *offset(r, q[1:])) for r, q in zip(track, tip)]
    if a.cmd == "judge":
        rows = judge(
            sway, frequencies(a.garment, a.ml), (len(track) - 1) / (track[-1][0] - track[0][0])
        )
        for name, got, want, ok in rows:
            print(f"{'ok  ' if ok else 'MISS'} {name}: {got:.2f}, wanted {want:.2f}")
        if not any("forward" in r[0] for r in rows):
            print("skip forward: the tip never moves that way")
        return 0 if all(r[3] for r in rows) else 1
    if a.world_up == "y":
        track = [(*r[:3], r[2], *r[4:]) for r in track]
    for axis in AXES:
        print(f"{axis} travel mm: {1000 * travel(sway, axis):.0f}")
    print(f"up-down lag behind the ribcage ms: {1000 * lag(track, sway):.0f}")
    print(
        f"side against up, likeness 0 to 1: {abs(correlation(*[[r[k] for r in sway] for k in (1, 3)])):.2f}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
