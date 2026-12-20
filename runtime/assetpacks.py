"""Install data packs outside the checkout. Never execute pack contents."""

import hashlib
import json
import re
import stat
import struct
import tempfile
import zipfile
from pathlib import Path


def unpack(src, root):
    size = 0

    def copy(name, stream):
        nonlocal size
        parts = name.replace("\\", "/").split("/")
        if any(p in ("", ".", "..") or ":" in p for p in parts):
            raise ValueError(f"Unsafe path: {name}")
        target = root.joinpath(*parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as out:
            while chunk := stream.read(1024**2):
                size += len(chunk)
                if size > 4 * 1024**3:
                    raise ValueError("Pack exceeds 4 GiB")
                out.write(chunk)

    if src.is_dir():
        if root.resolve().is_relative_to(src.resolve()):
            raise ValueError("Choose a separate source folder")
        for path in src.rglob("*"):
            if path.is_symlink():
                raise ValueError(f"Symlink: {path}")
            if path.is_file():
                with path.open("rb") as stream:
                    copy(path.relative_to(src).as_posix(), stream)
    else:
        with zipfile.ZipFile(src) as z:
            for info in z.infolist():
                if stat.S_ISLNK(info.external_attr >> 16):
                    raise ValueError(f"Symlink: {info.filename}")
                if not info.is_dir():
                    with z.open(info) as stream:
                        copy(info.filename, stream)


def transform(node, point):
    if "matrix" in node:
        m = node["matrix"]
        return tuple(
            sum(m[4 * j + i] * v for j, v in enumerate((*point, 1))) for i in range(3)
        )
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    a, b, c = (v * s for v, s in zip(point, node.get("scale", (1, 1, 1))))
    u, v, t = 2 * (y * c - z * b), 2 * (z * a - x * c), 2 * (x * b - y * a)
    i, j, k = node.get("translation", (0, 0, 0))
    return (
        a + w * u + y * t - z * v + i,
        b + w * v + z * u - x * t + j,
        c + w * t + x * v - y * u + k,
    )


def model(path, thumb):
    raw = path.read_bytes()
    magic, version, length, size, kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, length, kind) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError(f"Invalid GLB: {path}")
    doc = json.loads(raw[20 : 20 + size])
    acc = doc["accessors"]

    def read(i):
        a = acc[i]
        v = doc["bufferViews"][a["bufferView"]]
        fmt = struct.Struct(
            "<" + {5121: "B", 5123: "H", 5125: "I", 5126: "fff"}[a["componentType"]]
        )
        start = 28 + size + v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return [
            fmt.unpack_from(raw, start + j * v.get("byteStride", fmt.size))
            for j in range(a["count"])
        ]

    faces = []
    count = 0
    bounds = []
    visited = set()

    # Orthographic contact sheet fallback for untextured inspection only.
    def visit(i, stack):
        nonlocal count
        if i in visited or len(stack) > 80:
            raise ValueError("Invalid scene hierarchy")
        node = doc["nodes"][i]
        visited.add(i)

        def world(point):
            for idx in (i, *reversed(stack)):
                point = transform(doc["nodes"][idx], point)
            return point

        for j in node.get("children", []):
            visit(j, stack + [i])
        if "mesh" not in node:
            return
        for p in doc["meshes"][node["mesh"]]["primitives"]:
            pos = p["attributes"]["POSITION"]
            count += acc[p.get("indices", pos)]["count"] // 3
            if "min" in acc[pos] and "max" in acc[pos]:
                from itertools import product

                bounds.extend(
                    world(pt) for pt in product(*zip(acc[pos]["min"], acc[pos]["max"]))
                )
            if thumb is None or count > 20000 or p.get("mode", 4) != 4:
                continue
            pts = [world(pt) for pt in read(pos)]
            ids = (
                [v[0] for v in read(p["indices"])]
                if "indices" in p
                else range(len(pts))
            )
            for k in range(0, len(ids) - 2, 3):
                faces.append([pts[j] for j in ids[k : k + 3]])

    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(i, [])
    xs, ys, zs = zip(*bounds) if bounds else ([0], [0], [0])
    dims = " × ".join(f"{max(a) - min(a):.3g}" for a in (xs, ys, zs))
    if not faces or count > 20000:
        return count, dims if bounds else None

    def project(p):
        x, y, z = p
        return x - z, (x + z) * 0.48 - y * 1.35

    u, v = zip(*(project(p) for face in faces for p in face))
    scale = 210 / max(max(u) - min(u), max(v) - min(v), 1e-8)

    def pt(p):
        x, y = project(p)
        return f"{120 + (x - (minu + maxu) / 2) * scale:.1f},{120 + (y - (minv + maxv) / 2) * scale:.1f}"

    minu, maxu, minv, maxv = min(u), max(u), min(v), max(v)
    with thumb.open("w") as out:
        out.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240">')
        for face in sorted(faces, key=lambda f: sum(x + y * 0.72 + z for x, y, z in f)):
            a, b, c = face
            x, y, z = [i - j for i, j in zip(b, a)]
            h, j, k = [i - r for i, r in zip(c, a)]
            nx, ny, nz = y * k - z * j, z * h - x * k, x * j - y * h
            tone = int(
                152
                + 75
                * (ny + 0.4 * nz - 0.3 * nx)
                / max(1e-10, (nx * nx + ny * ny + nz * nz) ** 0.5)
            )
            out.write(
                f'<polygon fill="rgb({tone - 18},{tone},{tone + 14})" points="{" ".join(map(pt, face))}"/>'
            )
        out.write("</svg>")
    return count, dims


def slug(value):
    return re.sub(r"[^\w-]+", "-", value).strip("-").casefold()


def install(kit, source):
    src = Path(source).expanduser().resolve()
    name = slug(src.name if src.is_dir() else src.stem)
    base = kit / "AssetPacks"
    dest = base / name
    if not name or dest.exists():
        raise ValueError(f"Pack already exists or invalid name: {name}")
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        stage = Path(tmp) / "stage"
        root = stage / "files"
        unpack(src, root)
        images = stage / "thumbs"
        images.mkdir(parents=True)
        paths = sorted(
            p
            for p in root.rglob("*")
            if p.is_file()
            and not any(
                t.startswith(".") or t == "__MACOSX" for t in p.relative_to(root).parts
            )
        )
        byname = {p.name.lower(): p for p in paths}
        rows = []
        used = set()
        seen = {}

        def target(p):
            return str(dest / p.relative_to(stage))

        for p in paths:
            ext = p.suffix.lower()
            rel = p.relative_to(root).as_posix()
            stem = p.stem.removesuffix(".gltf")
            row = {"pack": name, "path": target(p), "tags": rel}
            if ext == ".glb":
                cat = "Models"
                preview = next(
                    (
                        byname[k]
                        for k in (
                            stem.lower() + s
                            for s in ("_ne.png", "_preview.jpg", ".png", ".jpg")
                        )
                        if k in byname
                    ),
                    None,
                )
                thumb = images / f"{len(rows)}.svg"
                tris, dims = model(p, None if preview else thumb)
                row["tris"] = str(tris)
                if dims:
                    row.update(size_units=dims)
                if thumb.exists():
                    row["geometry_preview"] = True
                    preview = thumb
                if preview:
                    row["preview"] = target(preview)
            elif ext in {".fbx", ".obj", ".gltf"}:
                if any(stem.lower() + s in byname for s in (".glb", ".gltf.glb")):
                    continue
                cat = "Sources"
            elif ext in {".ogg", ".wav", ".mp3", ".flac"}:
                cat = "Audio"
            elif ext in {".png", ".jpg", ".jpeg", ".webp"}:
                if rel.split("/")[0] in ("Previews", "Isometric", "Side") or rel in (
                    "Preview.png",
                    "Sample.png",
                ):
                    continue
                if (
                    name == "ui-pack"
                    and "/Default/" in rel
                    or name == "particle-pack"
                    and "Black background" in rel
                ):
                    continue
                cat = (
                    "UI"
                    if "ui" in name.split("-")
                    else "Particles"
                    if "particle" in name
                    else "Images"
                )
                if cat == "UI":
                    stem = rel.replace("/Double/", "/").rsplit(".", 1)[0]
            else:
                continue
            label = name + "--" + slug(stem)
            if cat in ("Images", "UI"):
                key = (cat, hashlib.sha256(p.read_bytes()).digest())
                if key in seen:
                    seen[key]["tags"] += " " + label
                    continue
                seen[key] = row
            if label in used:
                label += "-" + hashlib.sha256(rel.encode()).hexdigest()[:10]
            used.add(label)
            rows.append([cat, label, row])
        if not rows:
            raise ValueError(f"No supported assets: {src}")
        (stage / "index.json").write_text(
            json.dumps(rows, ensure_ascii=False), encoding="utf-8"
        )
        stage.rename(dest)
        print(name, len(rows))
