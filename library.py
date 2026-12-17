"""Convert indexed local resources to data-only Studio payloads."""

import argparse, base64, json, math, re, xml.etree.ElementTree as ET
from pathlib import Path
import catalog
from placement import Studio

KINDS = {
    "material": "Materials",
    "sky": "Skies",
    "animation": "Animations",
    "vfx": "VFX",
}
EFFECTS = {
    "CrescentDouble": (["flip_crescent_4x4", "flip_crescent_ink_4x4"], [183, 109, 255]),
    "IceBall": (["glow_soft", "frost_ring", "shard_A"], [103, 214, 255]),
    "SlashSweep": (["flip_crescent_4x4", "spark_streak"], [47, 255, 203]),
}


def image(path, size):
    import png

    w, h, rows, _ = png.Reader(filename=str(path)).asRGBA8()
    # Sample the original without changing any files in the asset library.
    x = [min(w - 1, (2 * i + 1) * w // (size * 2)) * 4 for i in range(size)]
    pixels = bytearray()
    dest = 0
    for y, row in enumerate(rows):
        while dest < size and (2 * dest + 1) * h // (size * 2) == y:
            for i in x:
                pixels.extend(row[i : i + 4])
            dest += 1
    if len(pixels) != size * size * 4:
        raise ValueError(path)
    return base64.b64encode(pixels).decode()


def animation(path):
    nodes = []

    def visit(item, parent):
        cls = item.get("class")
        if cls not in ("Pose", "Keyframe", "KeyframeSequence", "KeyframeMarker"):
            raise ValueError(cls)
        props = {}
        for field in item.find("Properties"):
            value = field.text or ""
            if field.tag == "CoordinateFrame":
                value = [float(v.text) for v in field]
            elif field.tag == "token":
                value = int(value)
            elif field.tag == "float":
                value = float(value)
            elif field.tag == "bool":
                value = value == "true"
            elif field.tag != "string":
                raise ValueError(field.tag)
            props[field.get("name")] = value
        nodes.append([cls, parent, props])
        index = len(nodes)
        for child in item.findall("Item"):
            visit(child, index)

    visit(ET.parse(path).find("Item"), 0)
    return nodes


def prepare(kind, row, folder, size):
    def safe(relative):
        p = (folder / relative).resolve()
        if not p.is_relative_to(folder / KINDS[kind]):
            raise ValueError(relative)
        return p

    if kind == "animation":
        return dict(nodes=animation(safe(row["rbxmx"])))
    if kind == "vfx":
        names, color = EFFECTS[row["preset"]]
        return dict(
            color=color,
            maps={n: image(safe("VFX/Textures/" + n + ".png"), size) for n in names},
        )
    root = safe(row["path"])
    if kind == "material":
        settings = json.loads((root / "meta.json").read_text(encoding="utf-8"))["roblox"][
            "MaterialVariant"
        ]
        return dict(
            base=settings["BaseMaterial"],
            tile=settings["StudsPerTile"],
            maps={
                n: image(root / (n + ".png"), size)
                for n in ["Color", "Normal", "Metalness", "Roughness"]
            },
        )
    sky = json.loads((root / "lighting.json").read_text(encoding="utf-8"))["Sky"]
    return dict(
        sky=sky,
        maps={
            key: image(root / ("Sky" + v + ".png"), size)
            for key, v in zip(
                ["Back", "Down", "Front", "Left", "Right", "Up"],
                ["Bk", "Dn", "Ft", "Lf", "Rt", "Up"],
            )
        },
    )


def main(args, folder, version, exe, png_module):
    p = argparse.ArgumentParser(
        prog="robloxset import", description="Local Studio preview. No cloud uploads."
    )
    p.add_argument("kind", choices=KINDS)
    p.add_argument("query", nargs="+", help="English tags or exact catalogue name")
    p.add_argument("--studio", help="Studio ID or file. Optional with one session")
    p.add_argument("--at", nargs=3, type=float, default=[0, 3, 0])
    p.add_argument("--slot", help="Unique identifier, defaults to resource name")
    p.add_argument(
        "--play", action="store_true", help="Play animation on the local test character"
    )
    p.add_argument("--client", action="store_true", help="Apply to running test client")
    p.add_argument("--size", type=int, choices=[64, 128, 256], default=128)
    a = p.parse_args(args)
    if a.play and (a.kind != "animation" or not a.client):
        p.error("--play requires animation --client")
    if not all(map(math.isfinite, a.at)):
        p.error("Invalid position")
    if not (folder / "INDEX.md").exists():
        p.error("Run install without --lite")
    matches = [
        (label, r)
        for cat, label, r in catalog.query(catalog.index(folder, version), a.query, -1)
        if cat == KINDS[a.kind]
    ]
    if not matches:
        p.error("No match. Search with assets first.")
    label, row = max(
        matches,
        key=lambda pair: (
            pair[0].casefold() == " ".join(a.query).casefold(),
            float(pair[1].get("score") or 0),
        ),
    )
    slot = a.slot or ("sky" if a.kind == "sky" else label)
    if not re.fullmatch("[a-zA-Z0-9_-]{1,60}", slot):
        p.error("Invalid slot")
    if a.kind != "animation":
        png_module()
    print("Selected", label, flush=True)
    data = prepare(a.kind, row, folder, a.size)
    data.update(play=a.play, kind=a.kind, slot=slot, label=label, size=a.size, at=a.at)
    code = Path(__file__).with_suffix(".luau").read_text(encoding="utf-8")
    payload = json.dumps(data, allow_nan=False, separators=(",", ":"))
    encoded = base64.b64encode(payload.encode()).decode()
    s = Studio(exe)
    try:
        s.connect(a.studio, a.client)
        result = s.lua('local payload="' + encoded + '"\n' + code)
        if not isinstance(result, dict) or not result.get("name"):
            raise RuntimeError(str(result)[:320])
        print(result)
    finally:
        s.p.terminate()
