#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numba", "numpy"]
# ///
"""Simulate a garment coming off an animated body, and say how each opening left its limb.

    uv run --script takeoff.py scene.json            only the checks that need no simulation
    uv run --script takeoff.py scene.json out.pc2

scene.json, in metres and seconds, world space, Z up:
  fps       frames per second of the animation
  verts     [[x, y, z], ...]      the garment as it is worn on frame 0
  faces     [[i, j, k(, l)], ...]
  capsules  [{name, r: [r0, r1], ends: [[[x, y, z], [x, y, z]], ... one per frame],
             rot: [3x3 matrix, ... one per frame]}, ...]
            the body. End 0 is the one nearer the trunk. rot, the bone's world rotation with its
            axes as columns, is needed on hands that grab.
  limbs     {name: [capsule names from the trunk outwards]}
  openings  {name: {vertex: any vertex on that border, relaxed: its length in m when nothing
             pulls on it, limb: the limb it goes around}}
  grabs     [{capsule, from, to, opening (optional: hold only that rim)}, ...]
  cloth     optional, overrides the settings at the end of this help

out.pc2 has one sample per frame, with the vertices in the order of verts. Exit 1 when an opening
is still around a limb at the end or cut through one, or a hand had no cloth within reach.
"""

import argparse
import json
import math
import struct
import sys
from collections import Counter, defaultdict

import numpy as np
from numba import njit

CLOTH = {
    "stiffness": 100.0,  # N per metre of width at 100% stretch
    "stretch": 1.5,  # longest an edge may get, times its length as worn
    "rim_stiffness": 200.0,
    "rim_stretch": 1.8,  # the same for the openings, times their relaxed length
    "rim_rows": 4,  # rows of edges that belong to an opening's rib
    "weight": 0.35,  # kg per square metre
    "friction": 0.2,
    "grip": 60.0,  # N per hand. A hand that needs more falls behind and lets the cloth slide
    "grip_radius": 0.04,
    "thickness": 0.004,
    "floor": 0.0,
}
STEPS_PER_SECOND = 1200
G = 9.81
GRASP = 0.06  # a hand further than this from the cloth holds nothing


# Plain numbers in the loops below: a slice such as x[i] - x[j] makes numba 20 times slower.
@njit(cache=True, fastmath=True)
def between(x, i, y, j):
    a, b, c = x[i, 0] - y[j, 0], x[i, 1] - y[j, 1], x[i, 2] - y[j, 2]
    return a, b, c, math.sqrt(a * a + b * b + c * c) + 1e-12


@njit(cache=True, fastmath=True)
def shift(x, i, s, a, b, c):
    x[i, 0] += s * a
    x[i, 1] += s * b
    x[i, 2] += s * c


@njit(cache=True, fastmath=True)
def pull(x, w, e, rest, k_pull, k_push, h):
    for q in range(len(e)):
        i, j = e[q, 0], e[q, 1]
        a, b, c, length = between(x, i, x, j)
        k = k_pull[q] if length > rest[q] else k_push[q]
        if k > 0:
            s = (rest[q] - length) / (w[i] + w[j] + 1 / (k * h * h)) / length
            shift(x, i, w[i] * s, a, b, c)
            shift(x, j, -w[j] * s, a, b, c)


@njit(cache=True, fastmath=True)
def limit(x, w, e, top, passes):
    for _ in range(passes):
        for q in range(len(e)):
            i, j = e[q, 0], e[q, 1]
            a, b, c, length = between(x, i, x, j)
            if length > top[q]:
                s = (top[q] - length) / (w[i] + w[j]) / length
                shift(x, i, w[i] * s, a, b, c)
                shift(x, j, -w[j] * s, a, b, c)


@njit(cache=True, fastmath=True)
def grip(x, w, ids, goal, newtons, h):
    top = newtons / len(ids) * h * h
    for q in range(len(ids)):
        i = ids[q]
        a, b, c, length = between(goal, q, x, i)
        shift(x, i, min(length / w[i], top) * w[i] / length, a, b, c)


@njit(cache=True, fastmath=True)
def foot(px, py, pz, ends, c, r):
    """Nearest point of a tapered capsule's axis, as a share of its length, and the way there."""
    ax, ay, az = ends[c, 0, 0], ends[c, 0, 1], ends[c, 0, 2]
    dx, dy, dz = ends[c, 1, 0] - ax, ends[c, 1, 1] - ay, ends[c, 1, 2] - az
    px, py, pz = px - ax, py - ay, pz - az
    n = dx * dx + dy * dy + dz * dz + 1e-12
    t = (px * dx + py * dy + pz * dz) / n
    slope = (r[c, 0] - r[c, 1]) / math.sqrt(n)
    if abs(slope) < 1:
        ox, oy, oz = px - t * dx, py - t * dy, pz - t * dz
        off = math.sqrt(ox * ox + oy * oy + oz * oz)
        t -= off * slope / math.sqrt(1 - slope * slope) / math.sqrt(n)
    t = min(1.0, max(0.0, t))
    ox, oy, oz = px - t * dx, py - t * dy, pz - t * dz
    return t, ox, oy, oz, math.sqrt(ox * ox + oy * oy + oz * oz)


@njit(cache=True, fastmath=True)
def push_out(x, old, w, was, now, r, thick, mu, floor):
    for i in range(len(x)):
        for c in range(len(r)):
            t, a, b, g, dist = foot(x[i, 0], x[i, 1], x[i, 2], now, c, r)
            deep = r[c, 0] + t * (r[c, 1] - r[c, 0]) + thick - dist
            if deep <= 0 or dist < 1e-9:
                continue
            a, b, g = a / dist, b / dist, g / dist
            shift(x, i, deep, a, b, g)
            # Friction against the skin, which itself moves.
            sx, sy, sz, _ = between(x, i, old, i)
            sx -= (1 - t) * (now[c, 0, 0] - was[c, 0, 0]) + t * (now[c, 1, 0] - was[c, 1, 0])
            sy -= (1 - t) * (now[c, 0, 1] - was[c, 0, 1]) + t * (now[c, 1, 1] - was[c, 1, 1])
            sz -= (1 - t) * (now[c, 0, 2] - was[c, 0, 2]) + t * (now[c, 1, 2] - was[c, 1, 2])
            out = sx * a + sy * b + sz * g
            sx, sy, sz = sx - out * a, sy - out * b, sz - out * g
            size = math.sqrt(sx * sx + sy * sy + sz * sz)
            if size > 1e-12:
                shift(x, i, -min(1.0, mu * deep / size), sx, sy, sz)
        deep = floor + thick - x[i, 2]
        if deep > 0:
            x[i, 2] += deep
            sx, sy = x[i, 0] - old[i, 0], x[i, 1] - old[i, 1]
            size = math.sqrt(sx * sx + sy * sy)
            if size > 1e-12:
                shift(x, i, -min(1.0, 0.5 * deep / size), sx, sy, 0.0)


@njit(cache=True)
def deepest(x, ends, r):
    """Per point, how far it is inside the body, negative outside."""
    out = np.full(len(x), -np.inf)
    for i in range(len(x)):
        for c in range(len(r)):
            t, _, _, _, dist = foot(x[i, 0], x[i, 1], x[i, 2], ends, c, r)
            out[i] = max(out[i], r[c, 0] + t * (r[c, 1] - r[c, 0]) - dist)
    return out


@njit(cache=True)
def near(x, start, d, out):
    """Pairs of points closer than d that were not that close when worn."""
    size = 1 << 15
    head, after = np.full(size, -1), np.full(len(x), -1)
    cell = np.floor(x / d).astype(np.int64)
    m = 0
    for i in range(len(x)):
        for a in range(-1, 2):
            for b in range(-1, 2):
                for c in range(-1, 2):
                    p, q, r = cell[i, 0] + a, cell[i, 1] + b, cell[i, 2] + c
                    j = head[(p * 73856093 ^ q * 19349663 ^ r * 83492791) & (size - 1)]
                    while j >= 0:
                        if cell[j, 0] == p and cell[j, 1] == q and cell[j, 2] == r:
                            now, worn = 0.0, 0.0
                            for k in range(3):
                                now += (x[i, k] - x[j, k]) ** 2
                                worn += (start[i, k] - start[j, k]) ** 2
                            if now < d * d < worn and m < len(out):
                                out[m] = i, j
                                m += 1
                        j = after[j]
        p, q, r = cell[i]
        k = (p * 73856093 ^ q * 19349663 ^ r * 83492791) & (size - 1)
        after[i], head[k] = head[k], i
    return m


@njit(cache=True, fastmath=True)
def apart(x, old, w, pairs, m, d):
    for q in range(m):
        i, j = pairs[q, 0], pairs[q, 1]
        a, b, c, length = between(x, i, x, j)
        if length < d:
            both = w[i] + w[j]
            s = (d - length) / both / length
            shift(x, i, w[i] * s, a, b, c)
            shift(x, j, -w[j] * s, a, b, c)
            ia, ib, ic, _ = between(x, i, old, i)
            ja, jb, jc, _ = between(x, j, old, j)
            rub = 0.1 / both
            shift(x, i, -w[i] * rub, ia - ja, ib - jb, ic - jc)
            shift(x, j, w[j] * rub, ia - ja, ib - jb, ic - jc)


@njit(cache=True)
def crossings(loop, path):
    """Where the path runs through the surface spanned by the loop: lengths along the path."""
    # Off the exact middle, where the path of a symmetric character would hit every triangle at once.
    c = np.array(
        [loop[:, 0].mean() + 1.7e-3, loop[:, 1].mean() + 2.3e-3, loop[:, 2].mean() + 1.1e-3]
    )
    out, along = [], 0.0
    for a, b in zip(path[:-1], path[1:]):
        d = b - a
        size = np.sqrt((d**2).sum())
        for q in range(len(loop)):
            e1, e2 = loop[q] - c, loop[(q + 1) % len(loop)] - c
            h = np.cross(d, e2)
            det = (e1 * h).sum()
            if abs(det) < 1e-14:
                continue
            s = a - c
            u = (s * h).sum() / det
            k = np.cross(s, e1)
            v = (d * k).sum() / det
            t = (e2 * k).sum() / det
            if u >= 0 and v >= 0 and u + v <= 1 and 0 <= t < 1:
                out.append(along + t * size)
        along += size
    return out


def borders(faces):
    """Open borders as ordered loops."""
    count = Counter(frozenset(p) for f in faces for p in zip(f, f[1:] + f[:1]))
    side = defaultdict(list)
    for pair, n in count.items():
        if n == 1:
            a, b = pair
            side[a].append(b)
            side[b].append(a)
    loops, seen = [], set()
    for first in side:
        if first in seen:
            continue
        loop = [first]
        while loop:
            seen.add(loop[-1])
            ahead = [v for v in side[loop[-1]] if v not in seen]
            if not ahead:
                break
            loop.append(ahead[0])
        loops.append(loop)
    return loops


class Garment:
    def __init__(self, scene, cloth):
        self.start = np.array(scene["verts"], float)
        faces = [list(f) for f in scene["faces"]]
        x, springs = self.start, {}
        beside, sharing = defaultdict(set), defaultdict(set)
        area = np.zeros(len(x))

        def length(a, b):
            return float(np.linalg.norm(x[a] - x[b]))

        def spring(a, b, *values):
            springs.setdefault(frozenset((a, b)), [length(a, b), *values])

        k, far = cloth["stiffness"], cloth["stretch"]
        for f in faces:
            for a, b in zip(f, f[1:] + f[:1]):
                spring(a, b, k, 0.3 * k, far)
                beside[a].add(b)
                beside[b].add(a)
            for a in f:
                sharing[a].update(f)
            if len(f) == 4:
                spring(f[0], f[2], k / 5, k / 15, 1.2 * far)
                spring(f[1], f[3], k / 5, k / 15, 1.2 * far)
            fan = np.cross(x[f[1:-1]] - x[f[0]], x[f[2:]] - x[f[0]])
            area[f] += np.linalg.norm(fan, axis=1).sum() / 2 / len(f)
        edge = float(np.median([s[0] for s in springs.values()]))
        # Bending: the two neighbours that lie straight across a vertex push each other apart.
        for v, ring in beside.items():
            ring = sorted(ring)
            for n, a in enumerate(ring):
                for b in ring[:n]:
                    if b not in sharing[a] and length(a, b) > 0.9 * (length(a, v) + length(v, b)):
                        spring(a, b, 0.0, 0.6, math.inf)

        self.loops, self.rims = {}, {}
        found = borders(faces)
        for name, o in scene["openings"].items():
            loop = next((p for p in found if o["vertex"] in p), None)
            if loop is None:
                sys.exit(f"{name}: vertex {o['vertex']} is not on an open border")
            self.loops[name] = np.array(loop)
            row, rim = loop, set(loop)
            worn = sum(length(a, b) for a, b in zip(loop, loop[1:] + loop[:1]))
            for _ in range(cloth["rim_rows"]):
                members = set(row)
                for pair, s in springs.items():
                    if pair <= members and s[1] == k:
                        s[:] = [
                            s[0] * o["relaxed"] / worn,
                            cloth["rim_stiffness"],
                            0.3 * cloth["rim_stiffness"],
                            cloth["rim_stretch"],
                        ]
                row = sorted({b for a in row for b in beside[a]} - rim)
                rim.update(row)
            self.rims[name] = np.array(sorted(rim - set(row)))

        order = np.random.default_rng(0).permutation(len(springs))  # no direction goes first
        self.edges = np.array([sorted(p) for p in springs])[order]
        self.rest, self.k_pull, self.k_push, far = np.array(list(springs.values()))[order].T
        self.longest = self.rest * far
        self.light = 1 / (cloth["weight"] * area)
        self.gap = 0.75 * edge
        self.woven = self.k_pull >= k


def simulate(garment, ends, r, grabs, fps, cloth):
    x, v = garment.start.copy(), np.zeros_like(garment.start)
    w, e = garment.light, garment.edges
    sub = math.ceil(STEPS_PER_SECOND / fps)
    h = 1 / fps / sub
    limited = np.isfinite(garment.longest)
    e_lim, top = e[limited], garment.longest[limited]
    pairs = np.empty((100 * len(x), 2), np.int64)
    out = [x.copy()]
    for f in range(1, len(ends)):
        active = [g for g in grabs if g["first"] <= f < g["last"]]
        for g in active:
            if "ids" not in g:
                c, among = g["index"], g["among"]
                hand = ends[f - 1, c]
                tip = np.linalg.norm(x[among] - hand[1], axis=1)
                g["reach"] = -float(
                    deepest(x[among[tip.argmin()], None], hand[None], r[c, None])[0]
                )
                close = np.linalg.norm(x[among] - x[among[tip.argmin()]], axis=1)
                g["ids"] = among[close <= cloth["grip_radius"]]
                g["held"] = (x[g["ids"]] - hand[1]) @ g["rot"][f - 1]
        for s in range(sub):
            was = ends[f - 1] + (ends[f] - ends[f - 1]) * s / sub
            now = ends[f - 1] + (ends[f] - ends[f - 1]) * (s + 1) / sub
            old = x.copy()
            v[:, 2] -= G * h
            v *= 1 - 1.5 * h
            speed = np.linalg.norm(v, axis=1, keepdims=True)
            x = x + h * v * np.minimum(1, 8 / np.maximum(speed, 1e-9))
            for g in active:
                turn = g["rot"][f - 1] + (g["rot"][f] - g["rot"][f - 1]) * (s + 1) / sub
                goal = now[g["index"], 1] + g["held"] @ turn.T
                grip(x, w, g["ids"], goal, cloth["grip"], h)
            pull(x, w, e, garment.rest, garment.k_pull, garment.k_push, h)
            limit(x, w, e_lim, top, 4)
            if s % 4 == 0:
                m = near(x, garment.start, 1.5 * garment.gap, pairs)
            apart(x, old, w, pairs, m, garment.gap)
            push_out(x, old, w, was, now, r, cloth["thickness"], cloth["friction"], cloth["floor"])
            v = (x - old) / h
        for g in active:
            goal = ends[f, g["index"], 1] + g["held"] @ g["rot"][f].T
            lag = float(np.linalg.norm(x[g["ids"]] - goal, axis=1).mean())
            g["lag"] = max(g.get("lag", (0, 0)), (lag, f / fps))
        if not np.isfinite(x).all():
            sys.exit(f"the cloth blew up at {f / fps:.2f} s")
        out.append(x.copy())
    return np.array(out)


def limb_path(ends, chain):
    """Down the middle of the limb, from its root to its tip."""
    return np.array([p for c in chain for p in ends[c]])


def around(loop, path):
    return len(crossings(loop, path)) % 2 == 1


def exit_point(loops, paths):
    """Between two frames an opening lost its limb. How far short of the tip did its rim cut through
    the middle of the limb? Negative or -inf: it passed over the end."""
    lo, hi = 0.0, 1.0
    for _ in range(20):
        t = (lo + hi) / 2
        loop, path = (p[0] + (p[1] - p[0]) * t for p in (loops, paths))
        lo, hi = (t, hi) if around(loop, path) else (lo, t)
    share = np.linspace(0, 1, 8, endpoint=False)[:, None, None]
    rim = (loop + (np.roll(loop, -1, 0) - loop) * share).reshape(-1, 3)
    steps = np.linalg.norm(np.diff(path, axis=0), axis=1)
    along = np.append(0, np.cumsum(steps))
    s = np.arange(0, along[-1], 0.004)
    middle = np.stack([np.interp(s, along, path[:, a]) for a in range(3)], 1)
    gap = np.linalg.norm(middle[:, None] - rim, axis=-1).min(1)
    return along[-1] - s[gap.argmin()] if gap.min() < 0.01 else -math.inf


def tight_spots(ends, r, names, limbs, thick):
    """Body parts that leave no room for the cloth between them. Joints that always touch don't count."""
    t = np.linspace(0, 1, 7)[:, None]
    points = [e[:, None, 0] * (1 - t) + e[:, None, 1] * t for e in ends.swapaxes(0, 1)]
    radii = [a * (1 - t[:, 0]) + b * t[:, 0] for a, b in r]
    arms = {c for chain in limbs.values() for c in chain[1:]}
    out = []
    for i in range(len(names)):
        for j in range(i):
            if not {i, j} & arms:
                continue
            between = np.linalg.norm(points[i][:, :, None] - points[j][:, None], axis=-1)
            gap = (between - radii[i][:, None] - radii[j]).min((1, 2))
            if gap[0] > 2 * thick > gap.min():
                out.append((float(gap.min()), int(gap.argmin()), f"{names[j]} and {names[i]}"))
    for chain in limbs.values():
        for a, b in zip(chain, chain[1:]):
            u, v = ends[:, a, 0] - ends[:, a, 1], ends[:, b, 1] - ends[:, b, 0]
            cos = (u * v).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1)
            if cos.max() > math.cos(math.radians(35)):
                out.append((-1.0, int(cos.argmax()), f"{names[b]} folded onto {names[a]}"))
    return sorted(out, key=lambda spot: spot[1])


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        epilog="cloth settings: " + json.dumps(CLOTH, indent=2),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("scene")
    p.add_argument("out", nargs="?")
    a = p.parse_args()
    with open(a.scene, encoding="utf-8") as f:
        scene = json.load(f)
    unknown = set(scene.get("cloth", {})) - set(CLOTH)
    if unknown:
        sys.exit(f"unknown cloth settings: {', '.join(sorted(unknown))}")
    cloth, fps = {**CLOTH, **scene.get("cloth", {})}, scene["fps"]
    names = [c["name"] for c in scene["capsules"]]
    ends = np.array([c["ends"] for c in scene["capsules"]], float).swapaxes(0, 1)
    r = np.array([c["r"] for c in scene["capsules"]], float)
    limbs = {k: [names.index(c) for c in chain] for k, chain in scene["limbs"].items()}
    garment = Garment(scene, cloth)

    bad = False
    chains = {name: limbs[o["limb"]] for name, o in scene["openings"].items()}
    for name, loop in garment.loops.items():
        if not around(garment.start[loop], limb_path(ends[0], chains[name])):
            print(f"MISS {name} is not around {scene['openings'][name]['limb']} on frame 0")
            bad = True
    if bad:
        return 1
    for gap, f, what in tight_spots(ends, r, names, limbs, cloth["thickness"]):
        room = "" if gap == -1 else f", {1000 * gap:.0f} mm apart"
        print(f"tight at {f / fps:.2f} s: {what}{room}")

    if not a.out:
        return 0

    grabs = []
    for g in scene["grabs"]:
        i = names.index(g["capsule"])
        among = garment.rims[g["opening"]] if g.get("opening") else np.arange(len(garment.start))
        rot = np.array(scene["capsules"][i]["rot"], float)
        first, last = round(g["from"] * fps), round(g["to"] * fps)
        grabs.append({"index": i, "among": among, "rot": rot, "first": first, "last": last})
    x = simulate(garment, ends, r, grabs, fps, cloth)
    with open(a.out, "wb") as f:
        f.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, x.shape[1], 0, 1, len(x)))
        f.write(x.astype("<f4").tobytes())

    for g in grabs:
        if "ids" in g:
            lag, at = g["lag"]
            missed = g["reach"] > GRASP
            bad |= missed
            print(
                f"{'MISS' if missed else 'ok  '} grab {names[g['index']]} at {g['first'] / fps:.2f} s: cloth {100 * max(0, g['reach']):.0f} cm"
                f" from the hand, fell behind by up to {100 * lag:.0f} cm at {at:.2f} s"
            )
    for name, loop in garment.loops.items():
        paths = {k: np.array([limb_path(now, c) for now in ends]) for k, c in limbs.items()}
        on = {k: [f for f in range(len(x)) if around(x[f, loop], p[f])] for k, p in paths.items()}
        last = {k: frames[-1] for k, frames in on.items() if len(frames) > 0.1 * fps}
        still = [k for k, f in last.items() if f == len(x) - 1]
        size = np.linalg.norm(x[:, loop] - np.roll(x[:, loop], -1, 1), axis=-1).sum(1)
        relaxed = scene["openings"][name]["relaxed"]
        rim = f"{size.max():.2f} m at its widest, {size[-1]:.2f} at the end, {relaxed:.2f} relaxed"
        limb = scene["openings"][name]["limb"]
        end, cut = last.get(limb, 0), -math.inf
        if limb not in still:
            cut = exit_point(x[end : end + 2, loop], paths[limb][end : end + 2])
        if cut > 0.03:
            line = f"cut through {limb} at {end / fps:.2f} s, {100 * cut:.0f} cm short of its tip"
        elif still:
            line = f"is still around {' and '.join(still)} at the end"
        else:
            times = sorted((f, k) for k, f in last.items())
            line = "came off " + ", ".join(f"{k} at {f / fps:.2f} s" for f, k in times)
        failed = cut > 0.03 or bool(still)
        bad |= failed
        print(f"{'MISS' if failed else 'ok  '} {name} {line}; {rim}")
    e = garment.edges[garment.woven]
    long = np.linalg.norm(x[:, e[:, 0]] - x[:, e[:, 1]], axis=-1) / garment.rest[garment.woven]
    long = np.percentile(long, 99, axis=1)
    print(
        f"stretch, 99th percentile: {long.max():.2f} at {long.argmax() / fps:.2f} s, set {cloth['stretch']}"
    )
    deep = np.array([deepest(now, ends[f], r).max() for f, now in enumerate(x)])
    print(
        f"cloth inside the body: {1000 * max(0, deep.max()):.0f} mm at {deep.argmax() / fps:.2f} s,"
        f" over 2 mm in {100 * (deep > 0.002).mean():.0f}% of frames"
    )
    return int(bad)


if __name__ == "__main__":
    sys.exit(main())
