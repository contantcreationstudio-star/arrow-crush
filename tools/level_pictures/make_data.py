"""Turns the 700 chosen pictures (final.json, in level order) into data/level_art.txt.

  python tools/level_pictures/make_data.py [folder with the pictures as <name>.png]

Per level: n title, w/h board size, g cells ('.' = empty, else the part's digit), c the parts'
own colours, p the arrow colours, s which arrow colours each part uses (light -> dark: the
darkest goes to the part's edge), e eyes [x, y, radius] in cells.
The first levels (SMALL) and the easy ones get a smaller version of their picture: fewer,
bigger arrows. That needs
the source pictures; without the folder the small versions of the current data file are kept.
"""
import json, os, sys, colorsys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "data", "level_art.txt")
SMALL = {1: 12, 2: 13, 3: 15, 4: 13, 5: 13, **{l: 15 for l in range(6, 10)},
         **{l: 17 for l in range(10, 15)}, **{l: 19 for l in range(15, 20)}}
NO_EYES = {"butterfly"}
APART = 17.0        # two arrow colours are never closer than this (CIE Lab): same colour = crush
DIRS = ((0, 1), (1, 0), (0, -1), (-1, 0))


def tier(l):        # GameData.level_tier: 0 easy .. 3 super hard
    if l <= 10:
        return 1 if l in (5, 10) else 0
    if l % 2 == 1:
        return 1 if l > 100 else 0
    return 3 if l % 10 == 0 and l >= 30 else 2


def lab(c):
    return cv2.cvtColor(np.float32([[[v / 255 for v in c]]]), cv2.COLOR_RGB2LAB)[0, 0]


def hsv(c):
    return colorsys.rgb_to_hsv(*[v / 255 for v in c])


def rgb(h, s, v):
    return [round(255 * x) for x in colorsys.hsv_to_rgb(h % 1, min(1, max(0, s)), min(1, max(0, v)))]


def base(c):        # white and black parts need a colour an arrow can be read in
    h, s, v = hsv(c)
    lum = (.2126 * c[0] + .7152 * c[1] + .0722 * c[2]) / 255
    if lum > .72 and s < .14:
        return [169, 182, 211]
    return [58, 53, 80] if v < .25 else list(c)


def shades(c):
    """Other tones of the same colour, best looking first."""
    h, s, v = hsv(c)
    warm = h < .2 and s > .3
    out, dark = [], []
    if .05 < h < .18 and s > .5 and v > .7:      # yellow and orange deepen to orange and red, not to brown
        out = [rgb(h - a, s * 1.08, v * k) for a, k in ((.035, .97), (.05, .95), (.065, .92), (.08, .88))
               if h - a > .005]
    if v > .5:
        dark = [rgb(h - (min(.03, .19 * (1 - k)) if warm else 0), s * 1.1 + .05, v * k) for k in (.86, .82, .78, .72, .66, .6)]
        out += dark[:4]  # deeper ones turn yellow into brown: only after the light tones
    for k in (1.0, 1.15, 1.35, 1.6, 1.9):
        for q in (.75, .6, .45):
            t = rgb(h + (.012 if warm else 0), s * q, v * k + .06)
            if (.2126 * t[0] + .7152 * t[1] + .0722 * t[2]) / 255 < .84:
                out.append(t)
    return out + dark[4:]


def palette(g, cs, t):
    """Arrow colours: every part its own, the big parts split in 2-3 tones."""
    size = {}
    for v in g.values():
        size[v] = size.get(v, 0) + 1
    order = sorted(size, key=lambda z: -size[z])
    pal, sets = [], {}

    def gap(c):
        return min([float(np.linalg.norm(lab(c) - lab(p))) for p in pal] or [999])
    for z in order:
        k = base(cs[z])
        if gap(k) < APART:
            opts = shades(k)
            k = next((o for o in opts if gap(o) >= APART), max(opts + [k], key=gap))
        sets[z] = [len(pal)]
        pal.append(k)
    want = {0: 3, 1: 4, 2: 6, 3: 6}[t]
    room = {z: size[z] for z in order}
    while len(pal) < want:
        # the part with the most cells per tone gets the next one
        z = max(room, key=lambda q: room[q] / len(sets[q]))
        if room[z] / len(sets[z]) < 20:
            break
        k = next((o for o in shades(pal[sets[z][0]]) if gap(o) >= APART), None) if len(sets[z]) < 3 else None
        if k is None:
            room[z] = 0
            continue
        sets[z].append(len(pal))
        pal.append(k)
    for z in sets:
        sets[z].sort(key=lambda i: -float(lab(pal[i])[0]))
    return pal, sets


def clean(p):
    g = {(x, y): v for y, r in enumerate(p["grid"]) for x, v in enumerate(r) if v >= 0}
    eyes = []
    for ex, ey, d in p["e"]:
        if d > 4.7 or p["name"] in NO_EYES:
            continue
        x, y, r = ex * p["cols"], ey * p["rows"], min(1.7, max(.62, d * .5))
        x, y = (int(x) + .5, int(y) + .5) if r < .75 else (round(x), round(y))
        eyes.append([x, y, round(r, 2)])
        for c in [c for c in g if ((c[0] + .5 - x) ** 2 + (c[1] + .5 - y) ** 2) ** .5 < r + .12]:
            del g[c]
    for _ in range(3):      # crumbs join the part beside them: an arrow needs room
        seen = set()
        for c0 in list(g):
            if c0 in seen or c0 not in g:
                continue
            piece, near = [c0], {}
            seen.add(c0)
            for c in piece:
                for d in DIRS:
                    n = (c[0] + d[0], c[1] + d[1])
                    if n not in g:
                        continue
                    if g[n] != g[c0]:
                        near[g[n]] = near.get(g[n], 0) + 1
                    elif n not in seen:
                        seen.add(n)
                        piece.append(n)
            if len(piece) < 3:
                for c in piece:
                    if near:
                        g[c] = max(near, key=near.get)
                    else:
                        del g[c]
    return g, eyes


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else ""
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    if src:
        sys.argv = ["quant2", "", "22"]
        sys.path.insert(0, HERE)
        import quant2
    out, worst = {}, []
    for i, p in enumerate(json.load(open(os.path.join(HERE, "final.json")))):
        l = i + 1
        n = SMALL.get(l, {0: 19, 1: 20}.get(tier(l), 22) if p["cells"] >= 230 else 22)
        if "small" in p:    # levels 501+ (add_500_700.py) bring their smaller version along
            p = {**p, **(p["small"] if n != 22 else {})}
        elif n != 22:
            if not src:
                out[str(l)] = old[str(l)]
                continue
            quant2.N = n
            grid, cen, keep, eyes = quant2.conv(os.path.join(src, p["name"] + ".png"))
            p = {"name": p["name"], "title": p["title"], "cols": grid.shape[1], "rows": grid.shape[0],
                 "grid": [[keep.index(v) if v >= 0 else -1 for v in r] for r in grid.tolist()],
                 "c": [cen[k] for k in keep], "e": [e for e in eyes if any(abs(e[0] - o[0]) + abs(e[1] - o[1]) < .1 for o in p["e"])]}
        g, eyes = clean(p)
        used = sorted(set(g.values()))
        g = {c: used.index(v) for c, v in g.items()}
        cs = [p["c"][v] for v in used]
        pal, sets = palette(g, cs, tier(l))
        d = [float(np.linalg.norm(lab(a) - lab(b))) for k, a in enumerate(pal) for b in pal[:k]]
        worst.append((min(d or [99]), l, p["title"], len(pal)))
        out[str(l)] = {"n": p["title"], "w": p["cols"], "h": p["rows"],
                       "g": "".join(str(g.get((x, y), ".")) for y in range(p["rows"]) for x in range(p["cols"])),
                       "c": ["%02x%02x%02x" % tuple(c) for c in cs], "p": ["%02x%02x%02x" % tuple(c) for c in pal],
                       "s": [sets[z] for z in range(len(cs))], "e": eyes}
    with open(OUT, "w", newline="\n") as f:
        f.write("{\n" + ",\n".join('"%s":%s' % (k, json.dumps(v, separators=(",", ":"))) for k, v in out.items()) + "\n}\n")
    worst.sort()
    print(len(out), "levels,", os.path.getsize(OUT) // 1024, "KB; closest arrow colours:", [(round(a, 1), l, t) for a, l, t, _ in worst[:8]])
    for t in range(4):
        n = [w[3] for w in worst if tier(w[1]) == t]
        print("tier", t, "arrow colours", {k: n.count(k) for k in sorted(set(n))})
    print("different pictures:", len({v["g"] for v in out.values()}), "titles:", len({v["n"] for v in out.values()}))


if __name__ == "__main__":
    main()
