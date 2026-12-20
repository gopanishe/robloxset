"""Offline asset preparation and local receipts for Codex."""

from contextlib import closing
import argparse, base64, hashlib, json, math, re, sqlite3, struct
from pathlib import Path
import catalog


def geometry(path):
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    meta = json.loads(data[20 : 20 + size])
    (primitive,) = meta["meshes"][0]["primitives"]
    (node,) = meta["nodes"]
    if set(node) - {"mesh", "name"} or primitive.get("mode", 4) != 4:
        raise ValueError("Unsupported GLB transform or topology")

    def read(i):
        a = meta["accessors"][i]
        view = meta["bufferViews"][a["bufferView"]]
        fmt = struct.Struct(
            "<"
            + {5123: "H", 5125: "I", 5126: "f"}[a["componentType"]]
            * {"SCALAR": 1, "VEC3": 3}[a["type"]]
        )
        start = 28 + size + view.get("byteOffset", 0) + a.get("byteOffset", 0)
        return [
            fmt.unpack_from(data, start + j * view.get("byteStride", fmt.size))
            for j in range(a["count"])
        ]

    points, colors = [read(primitive["attributes"][k]) for k in ("POSITION", "COLOR_0")]
    indices = read(primitive["indices"])
    if len(points) != len(colors) or len(indices) % 3 or max(indices)[0] >= len(points):
        raise ValueError("Bad mesh")
    payload = bytearray(struct.pack("<I", len(points)))
    for p, c in zip(points, colors):
        payload.extend(
            struct.pack(
                "<fffBBB", *p, *(round(max(0, min(1, x)) ** (1 / 2.2) * 255) for x in c)
            )
        )
    for (i,) in indices:
        payload.extend(struct.pack("<H", i))
    return base64.b64encode(payload).decode()


def receipt(args, database):
    """Record only what Codex has verified. Preserve existing imports.db keys."""
    parser = argparse.ArgumentParser(prog="robloxset receipt")
    parser.add_argument("owner")
    parser.add_argument("file", type=Path)
    parser.add_argument("--reserve", action="store_true")
    parser.add_argument("--operation")
    parser.add_argument("--approved")
    a = parser.parse_args(args)
    if not re.fullmatch("(userId|groupId):[1-9][0-9]*", a.owner):
        parser.error("Invalid owner")
    if a.operation is not None and not re.fullmatch("[a-zA-Z0-9_-]+", a.operation):
        parser.error("Invalid operation")
    if a.approved is not None and not re.fullmatch("[1-9][0-9]*", a.approved):
        parser.error("Invalid ID")
    if a.reserve and (a.operation or a.approved):
        parser.error("Reserve before upload")
    key = a.owner + ":" + hashlib.sha256(a.file.read_bytes()).hexdigest()
    with closing(sqlite3.connect(database)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS imports (key TEXT PRIMARY KEY, op TEXT, asset TEXT)"
        )
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT op,asset FROM imports WHERE key=?", (key,)).fetchone()
        if a.reserve:
            if row:
                raise ValueError("Already reserved. Check receipt before retrying.")
            db.execute("INSERT INTO imports VALUES (?,NULL,NULL)", (key,))
            print("reserved")
            return
        op, asset = row or (None, None)
        if a.operation or a.approved:
            if (
                not row
                or (op and a.operation and op != a.operation)
                or (asset and asset != a.approved)
            ):
                raise ValueError("Missing reservation or conflicting receipt")
            op, asset = a.operation or op, a.approved or asset
            db.execute("UPDATE imports SET op=?,asset=? WHERE key=?", (op, asset, key))
        print(
            json.dumps(
                dict(
                    operation=op,
                    asset=asset,
                    state="approved"
                    if asset
                    else "pending"
                    if op
                    else "uncertain"
                    if row
                    else "new",
                )
            )
        )


def options(parser):
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--export", type=Path, help="Write Luau for Codex execute_luau")
    mode.add_argument(
        "--files", action="store_true", help="List local file keys for native uploads"
    )
    parser.add_argument("--ids", type=Path, help="Verified IDs by file key")


def export(a, code):
    with a.export.open("x", encoding="utf-8") as f:
        f.write(code)
    print("Для execute_luau", a.export, "Client" if a.client else "Edit")


def main(args, folder, version):
    parser = argparse.ArgumentParser()
    parser.add_argument("query", nargs="+", help="Exact model name from assets")
    parser.add_argument(
        "--at", nargs=3, type=float, required=True, metavar=("X", "Y", "Z")
    )
    parser.add_argument("--yaw", type=float, default=0)
    parser.add_argument("--slot", required=True)
    parser.add_argument("--budget", type=int, default=20000)
    parser.add_argument("--client", action="store_true")
    options(parser)
    a = parser.parse_args(args)
    if not re.fullmatch("[A-Za-z0-9_-]{1,60}", a.slot) or not all(
        math.isfinite(x) for x in [*a.at, a.yaw]
    ):
        parser.error("Invalid slot or coordinates")
    db = catalog.index(folder, version)
    label, row = catalog.exact(db, "Models", " ".join(a.query))
    if int(row["tris"]) > a.budget:
        parser.error("Selected model exceeds triangle budget")
    path = (folder / row["path"]).resolve()
    root = folder.parent / "AssetPacks" if row.get("pack") else folder / "Models"
    if not path.is_relative_to(root) or path.suffix.lower() != ".glb":
        raise ValueError(path)
    if a.files:
        return print(json.dumps({"Model": str(path)}))
    print(path, row["tris"], "tris")
    aid = None
    if a.ids:
        aid = str(json.loads(a.ids.read_text(encoding="utf-8")).get("Model", ""))
        if not re.fullmatch("[1-9][0-9]*", aid):
            raise ValueError("Invalid Model ID")
    if row.get("pack") and not aid:
        parser.error("Use --files for native GLB import, then --ids with the imported Model ID")
    params = dict(
        slot=a.slot,
        name=label,
        x=a.at[0],
        y=a.at[1],
        z=a.at[2],
        yaw=a.yaw,
        id=aid,
        mesh=None if aid else geometry(path),
    )
    code = Path(__file__).with_name("place.luau").read_text()
    export(
        a,
        'local cfg=game:GetService("HttpService"):JSONDecode([['
        + json.dumps(params)
        + "]])\n"
        + code,
    )
