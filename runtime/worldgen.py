"""Deterministic, editable Roblox models. Coordinates are in studs, Y is up."""

import math
import random
import xml.etree.ElementTree as ET

STYLES = {
    "alpine": "668660 B9A579 406D79 785744 D9BC86 315E46 C15936 FFD678 716F69",
    "coastal": "91AE72 E6CB99 398C9E 886246 F4DFB2 317F73 B85442 FFD263 858688",
    "twilight": "525977 93859D 395477 604659 BFA3AC 394764 914F64 FFBD67 514E62",
}
ROLES = "ground path water wood wall leaf roof accent stone".split()
KINDS = "road river mountain island house forest district dungeon".split()


def palette(style):
    return dict(zip(ROLES, STYLES[style].split(), strict=True))


def generate(kind, seed, curve=None):
    rng = random.Random(seed)
    parts = []

    def box(name, role, x, y, z, w, h, d, angle=0, solid=True):
        parts.append((name, role, x, y, z, w, h, d, angle, solid))

    def house(x, z):
        w, d, h = rng.choice([16, 20, 24]), 16, rng.choice([10, 12, 14])
        box("Floor", "wood", x, 0.25, z, w, 0.5, d)
        for side in (-1, 1):
            box("Side", "wall", x + side * (w - 1) / 2, h / 2, z, 1, h, d)
            box(
                "Facade",
                "wall",
                x + side * (w + 6) / 4,
                h / 2,
                z + 7.5,
                (w - 6) / 2,
                h,
                1,
            )
            box(
                "Shutter",
                "wood",
                x + side * (w + 6) / 4,
                5,
                z + 8.1,
                3,
                4,
                0.2,
                solid=False,
            )
        box("Lintel", "wall", x, (h + 8) / 2, z + 7.5, 6, h - 8, 1)
        box("Back", "wall", x, h / 2, z - 7.5, w - 2, h, 1)
        for i in range(5):
            box("Roof", "roof", x, h + i + 0.5, z, w + 3, 1, 19 - i * 4)
        box("Sign", "accent", x, 9, z + 8.25, 4, 1, 0.5, solid=False)

    if kind in ("road", "river"):
        a, b, c = curve or ((-60, 0), (0, 56), (60, 0))

        def point(t):
            return tuple(
                (1 - t) ** 2 * u + 2 * t * (1 - t) * v + t * t * j
                for u, v, j in zip(a, b, c)
            )

        for i in range(24):
            x, z = point(i / 24)
            u, v = point((i + 1) / 24)
            dx, dz = u - x, v - z
            length = math.hypot(dx, dz)
            if length < 0.1:
                raise ValueError("Слишком короткий участок кривой")
            river = kind == "river"
            box(
                "Channel" if river else "Road",
                "water" if river else "path",
                (x + u) / 2,
                -0.25 if river else 0.125,
                (z + v) / 2,
                14 if river else 10,
                0.5 if river else 0.25,
                length + 0.8,
                math.atan2(dx, dz),
                not river,
            )
    if kind in ("mountain", "island"):
        for i in range(-9, 10):
            for j in range(-9, 10):
                r = math.hypot(i, j) + rng.uniform(-0.6, 0.6)
                if r > 8.5:
                    continue
                h = (
                    round((9 - r) ** 1.55) * 2
                    if kind == "mountain"
                    else max(1, round((9 - r) * 0.65))
                )
                h = max(h, 1)
                role = (
                    ("wall" if h > 45 else "stone")
                    if kind == "mountain"
                    else ("path" if r > 6 else "ground")
                )
                box("Terrace", role, i * 6, h / 2, j * 6, 6, h, 6)
    if kind == "house":
        house(0, 0)
    if kind == "district":
        box("Base", "ground", 0, -1, 0, 124, 2, 100)
        for z in (-34, 0, 34):
            box("Street", "path", 0, 0.1, z + 14, 124, 0.2, 8)
            for x in (-44, -15, 15, 44):
                house(x, z)
        box("Avenue", "path", 0, 0.15, 0, 6, 0.2, 100)
    if kind == "forest":
        box("Base", "ground", 0, -1, 0, 128, 2, 128)
        box("Trail", "path", 0, 0.1, 0, 10, 0.2, 128)
        trees = []
        for _ in range(12):
            cx, cz = rng.choice([-1, 1]) * rng.uniform(18, 50), rng.uniform(-48, 48)
            for _ in range(20):
                x, z = rng.gauss(cx, 10), rng.gauss(cz, 10)
                if (
                    not 12 < abs(x) < 58
                    or abs(z) > 58
                    or any(math.hypot(x - u, z - v) < 10 for u, v in trees)
                ):
                    continue
                trees.append((x, z))
                h = rng.uniform(9, 17)
                box("Trunk", "wood", x, h / 2, z, 2, h, 2)
                for i in range(3):
                    box(
                        "Crown",
                        "leaf",
                        x,
                        h - 1 + i * 3,
                        z,
                        10 - i * 3,
                        4,
                        10 - i * 3,
                        rng.uniform(0, 0.5),
                        False,
                    )
    if kind == "dungeon":
        # A spanning tree over rooms. Each link removes both sides of one wall.
        cells = {(x, z) for x in range(5) for z in range(5)}
        seen = {(0, 0)}
        links = set()
        while seen != cells:
            a, b = rng.choice(
                [
                    (a, b)
                    for a in sorted(seen)
                    for b in sorted(cells - seen)
                    if abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
                ]
            )
            links.add(frozenset((a, b)))
            seen.add(b)
        for i, j in sorted(cells):
            x, z = (i - 2) * 24, (j - 2) * 24
            box("Room", "stone", x, -0.5, z, 24, 1, 24)
            for u, v in [(1, 0), (0, 1), (-1, 0), (0, -1)]:
                other = (i + u, j + v)
                if other in cells and other < (i, j):
                    continue
                door = frozenset(((i, j), other)) in links
                for off in [-8, 8] if door else [0]:
                    length = 8 if door else 24
                    box(
                        "Wall",
                        "wall",
                        x + 12 * u + off * v,
                        5,
                        z + 12 * v + off * u,
                        1 if u else length,
                        10,
                        length if u else 1,
                    )
        for k, pos in [("Start", -48), ("Exit", 48)]:
            box(k, "accent", pos, 0.1, pos, 5, 0.2, 5, solid=False)
    return parts


def export(parts, colors, folder, name):
    root = ET.Element("roblox", version="4")

    def item(parent, kind, key):
        node = ET.SubElement(parent, "Item", {"class": kind})
        props = ET.SubElement(node, "Properties")
        ET.SubElement(props, "string", name="Name").text = key
        return node, props

    model, _ = item(root, "Model", name)

    def bounds(index):
        return (
            min(b[index] - math.hypot(b[5], b[7]) / 2 for b in parts),
            max(b[index] + math.hypot(b[5], b[7]) / 2 for b in parts),
        )

    left, right = bounds(2)
    top, bottom = bounds(4)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left} {top} {right - left} {bottom - top}" width="800" height="800">'
    ]
    for key, role, x, y, z, w, h, d, a, solid in parts:
        _, p = item(model, "Part", key)
        for prop, value in [("Anchored", True), ("CanCollide", solid)]:
            ET.SubElement(p, "bool", name=prop).text = str(value).lower()
        ET.SubElement(p, "Color3uint8", name="Color3uint8").text = str(
            0xFF000000 + int(colors[role], 16)
        )
        ET.SubElement(p, "token", name="shape").text = "1"
        size = ET.SubElement(p, "Vector3", name="size")
        cf = ET.SubElement(p, "CoordinateFrame", name="CFrame")
        for axis, s, t in zip("XYZ", (w, h, d), (x, y, z)):
            ET.SubElement(size, axis).text = str(s)
            ET.SubElement(cf, axis).text = str(t)
        c, s = math.cos(a), math.sin(a)
        for i, n in enumerate([c, 0, s, 0, 1, 0, -s, 0, c]):
            ET.SubElement(cf, f"R{i // 3}{i % 3}").text = str(n)
    for _, role, x, y, z, w, h, d, a, _ in sorted(parts, key=lambda b: b[3] + b[6] / 2):
        svg.append(
            f'<rect fill="#{colors[role]}" x="{-w / 2}" y="{-d / 2}" width="{w}" height="{d}" transform="translate({x} {z}) rotate({-math.degrees(a)})"/>'
        )
    ET.ElementTree(root).write(folder / "Map.rbxmx", encoding="utf-8")
    (folder / "Plan.svg").write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
