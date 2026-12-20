"""Convert indexed local resources to data-only Studio payloads."""

import argparse, base64, json, math, re, xml.etree.ElementTree as ET
from pathlib import Path
import catalog
from placement import options, export

KINDS = {
    "material": "Materials",
    "sky": "Skies",
    "animation": "Animations",
    "vfx": "VFX",
}
# Explicit legacy presets. Custom recipes never infer behavior from texture names.
EFFECTS = {
    "CrescentDouble": (["flip_crescent_4x4", "flip_crescent_ink_4x4"], [183, 109, 255]),
    "IceBall": (["glow_soft", "frost_ring", "shard_A"], [103, 214, 255]),
    "SlashSweep": (["flip_crescent_4x4", "spark_streak"], [47, 255, 203]),
}


def preset(name):
    textures, color = EFFECTS[name]
    result = {}
    for tex in textures:
        burst = tex in ("shard_A", "spark_streak")
        result[tex] = dict(color=color, rate=24 if burst else 2, lifetime=0.5,
                           size=0.6 if burst else 5, speed=[3, 8] if burst else [0, 0],
                           spread=180, light=0.8, grid=4 if tex.endswith("_4x4") else 1)
    return result


def emitters(recipe):
    if not isinstance(recipe, dict) or not recipe:
        raise ValueError("Expected texture names mapped to emitter settings")
    limits = {"rate": 10000, "lifetime": 20, "size": 10000, "light": 1, "spread": 180}
    for name, spec in recipe.items():
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", name) or not isinstance(spec, dict):
            raise ValueError("Invalid emitter " + name)
        if set(spec) != set(limits) | {"color", "speed", "grid"}:
            raise ValueError("Expected color, speed, grid, rate, lifetime, size, light, spread")
        for key, upper in limits.items():
            value = spec[key]
            if type(value) not in (float, int) or not 0 <= value <= upper:
                raise ValueError("Invalid " + key)
        rgb, speed = spec["color"], spec["speed"]
        if (not isinstance(rgb, list) or len(rgb) != 3
                or any(type(v) is not int or not 0 <= v <= 255 for v in rgb)
                or not isinstance(speed, list) or len(speed) != 2
                or any(type(v) not in (int, float) or not math.isfinite(v) for v in speed)
                or speed[0] > speed[1] or type(spec["grid"]) is not int
                or spec["grid"] not in (1, 4, 8) or not spec["lifetime"] or not spec["size"]):
            raise ValueError("Invalid emitter settings for " + name)
    return recipe


def image(path, size):
    import png

    with path.open("rb") as source:
        w, h, rows, _ = png.Reader(file=source).asRGBA8()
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


def prepare(kind, row, folder, size, files=None):
    folder = folder.resolve()

    def texture(path, size):
        if files is None:
            return image(path, size)
        if not path.resolve().is_relative_to(folder / KINDS[kind]):
            raise ValueError(path)
        files[path.stem] = path
        return path.stem

    def safe(relative):
        p = (folder / relative).resolve()
        if not p.is_relative_to(folder / KINDS[kind]):
            raise ValueError(relative)
        return p

    if kind == "animation":
        path = safe(row["rbxmx"])
        if files is not None:
            files["Animation"] = path
            return {}
        return dict(nodes=animation(path))
    if kind == "vfx":
        settings = emitters(row["recipe"] if "recipe" in row else preset(row["preset"]))
        maps = {}
        for name in settings:
            path = safe("VFX/Textures/" + name + ".png")
            if not path.is_file():
                raise ValueError("Missing texture " + name)
            maps[name] = texture(path, size)
        return dict(emitters=settings, maps=maps)
    root = safe(row["path"])
    if kind == "material":
        settings = json.loads((root / "meta.json").read_text(encoding="utf-8"))[
            "roblox"
        ]["MaterialVariant"]
        return dict(
            base=settings["BaseMaterial"],
            tile=settings["StudsPerTile"],
            maps={
                n: texture(root / (n + ".png"), size)
                for n in ["Color", "Normal", "Metalness", "Roughness"]
            },
        )
    sky = json.loads((root / "lighting.json").read_text(encoding="utf-8"))["Sky"]
    return dict(
        sky=sky,
        maps={
            key: texture(root / ("Sky" + v + ".png"), size)
            for key, v in zip(
                ["Back", "Down", "Front", "Left", "Right", "Up"],
                ["Bk", "Dn", "Ft", "Lf", "Rt", "Up"],
            )
        },
    )


def bind_ids(data, ids):
    if "maps" in data:
        ids = {key: ids[value] for key, value in data["maps"].items()}
    if not ids or not all(re.fullmatch("[1-9][0-9]*", v) for v in ids.values()):
        raise ValueError("Invalid asset IDs")
    data["ids"] = ids
    print("Asset IDs:", json.dumps(ids))


def main(args, folder, version, png_module):
    p = argparse.ArgumentParser(
        prog="robloxset import",
        description="Prepare local resources for Codex.",
    )
    p.add_argument("kind", choices=KINDS)
    p.add_argument("query", nargs="+", help="Exact catalogue name or custom effect label")
    p.add_argument("--recipe", type=Path, help="Custom VFX JSON keyed by texture name")
    p.add_argument("--at", nargs=3, type=float, default=[0, 3, 0])
    p.add_argument("--slot", help="Unique identifier, defaults to resource name")
    p.add_argument(
        "--play", action="store_true", help="Play animation on the local test character"
    )
    p.add_argument("--client", action="store_true", help="Apply to running test client")
    p.add_argument("--size", type=int, choices=[64, 128, 256], default=128)
    options(p)
    a = p.parse_args(args)
    if a.play and (a.kind != "animation" or not a.client):
        p.error("--play requires animation --client")
    if not all(map(math.isfinite, a.at)):
        p.error("Invalid position")
    if not (folder / "INDEX.md").exists():
        p.error("Run install without --lite")
    label = " ".join(a.query)
    if a.recipe:
        if a.kind != "vfx":
            p.error("--recipe requires vfx")
        row = {"recipe": json.loads(a.recipe.read_text(encoding="utf-8"))}
    else:
        label, row = catalog.exact(catalog.index(folder, version), KINDS[a.kind], label)
    slot = a.slot or ("sky" if a.kind == "sky" else label)
    if not re.fullmatch("[a-zA-Z0-9_-]{1,60}", slot):
        p.error("Invalid slot")
    if not (a.files or a.ids) and a.kind != "animation":
        png_module()
    if not a.files:
        print("Selected", label, flush=True)
    files = {} if a.files or a.ids else None
    data = prepare(a.kind, row, folder, a.size, files)
    data.update(play=a.play, kind=a.kind, slot=slot, label=label, size=a.size, at=a.at)
    code = Path(__file__).with_suffix(".luau").read_text(encoding="utf-8")
    if a.files:
        return print(json.dumps(files, default=str))
    if a.ids:
        ids = json.loads(a.ids.read_text(encoding="utf-8"))
        if not isinstance(ids, dict) or set(ids) != set(files):
            raise ValueError(f"Expected IDs for {list(files)}")
        bind_ids(data, {k: str(v) for k, v in ids.items()})
    payload = json.dumps(data, allow_nan=False, separators=(",", ":"))
    encoded = base64.b64encode(payload.encode()).decode()
    export(a, 'local payload="' + encoded + '"\n' + code)
