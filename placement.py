"""Model placement through the user's local Studio MCP connection."""

from contextlib import closing
import argparse, base64, hashlib, json, math, re, sqlite3, struct, subprocess, time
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


class Studio:
    def __init__(self, exe):
        self.p = subprocess.Popen(
            (
                ["cmd.exe", "/d", "/c", str(exe)]
                if Path(exe).suffix.lower() == ".bat"
                else [exe]
            ),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        self.seq = 0
        self.id = None

    def rpc(self, method, params, notify=False):
        self.seq += 1
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            msg["id"] = self.seq
        print(json.dumps(msg), file=self.p.stdin, flush=True)
        while not notify:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("Studio MCP disconnected")
            result = json.loads(line)
            if result.get("id") == self.seq:
                if "error" in result:
                    raise RuntimeError(result["error"])
                return result["result"]

    def tool(self, name, **args):
        if self.id:
            args["studio_id"] = self.id
        r = self.rpc("tools/call", dict(name=name, arguments=args))
        text = r["content"][0]["text"]
        if r.get("isError"):
            raise RuntimeError(text)
        try:
            return json.loads(text)
        except ValueError:
            return text

    def connect(self, target, client):
        self.side = "Client" if client else "Edit"
        self.rpc(
            "initialize",
            dict(
                protocolVersion="2025-06-18",
                capabilities={},
                clientInfo=dict(name="robloxset", version="1"),
            ),
        )
        self.rpc("notifications/initialized", {}, True)
        self.rpc("tools/list", {})
        for _ in range(10):
            sessions = self.tool("list_roblox_studios")["studios"]
            found = (
                [s for s in sessions if target in (s.get("id"), s.get("file"))]
                if target
                else sessions
            )
            if found:
                break
            time.sleep(1)
        if len(found) != 1 or found[0]["mode"] != ("Play" if client else "Edit"):
            raise RuntimeError(f"Select one Studio in the requested mode: {sessions}")
        self.id = found[0]["id"]

    def lua(self, code):
        return self.tool("execute_luau", datamodel_type=self.side, code=code)


def upload(studio, db, path, owner):
    asset_type, mime = {
        ".glb": ("Model", "model/gltf-binary"),
        ".png": ("Image", "image/png"),
        ".rbxmx": ("Animation", "model/x-rbxm"),
    }[path.suffix.lower()]
    if path.stat().st_size > 20_000_000:
        raise ValueError(f"File too large: {path.name}")
    ctx = studio.lua(
        'return {user=game:GetService("StudioService"):GetUserId(), creator=game.CreatorId, universe=game.GameId, group=game.CreatorType==Enum.CreatorType.Group}'
    )
    if not ctx["universe"]:
        raise RuntimeError("Open a published test place with asset permissions")
    kind = "groupId" if ctx["group"] else "userId"
    if owner != f"{kind}:{ctx['creator']}" or (
        not ctx["group"] and ctx["user"] != ctx["creator"]
    ):
        raise RuntimeError("Creator mismatch. Check Studio owner.")
    key = owner + ":" + hashlib.sha256(path.read_bytes()).hexdigest()
    db.execute(
        "CREATE TABLE IF NOT EXISTS imports (key TEXT PRIMARY KEY, op TEXT, asset TEXT)"
    )
    row = db.execute("SELECT op,asset FROM imports WHERE key=?", (key,)).fetchone()
    if row and row[1]:
        return row[1]

    def cloud(endpoint, **kw):
        r = studio.tool(
            "open_cloud_invoke",
            method="POST" if kw else "GET",
            endpoint="/assets/v1/" + endpoint,
            scopes=["asset:read", "asset:write"],
            **kw,
        )
        if isinstance(r, dict) and "body" in r:
            r = r["body"]
            if isinstance(r, str):
                r = json.loads(r)
        if not isinstance(r, dict) or r.get("error"):
            raise RuntimeError(str(r)[:500])
        return r

    perms = studio.tool("get_permissions")
    if not row:
        keys = {p.get("key") for p in perms.get("permissions", []) if p.get("allowed")}
        if not {"open-cloud:asset:read", "open-cloud:asset:write"} <= keys:
            raise RuntimeError(
                "Grant asset:read and asset:write in Studio MCP permissions"
            )
        roots = perms.get("upload_directories", [])
        if not any(
            path.is_relative_to(Path(p).resolve()) for p in roots if isinstance(p, str)
        ):
            raise RuntimeError(f"Approve {path.parent} in Studio upload directories")
        payload = dict(
            assetType=asset_type,
            displayName=path.stem,
            description="Private game resource",
            creationContext={"creator": {kind: str(ctx["creator"])}},
        )
        db.execute("INSERT INTO imports VALUES (?,NULL,NULL)", (key,))
        db.commit()
        result = cloud(
            "assets",
            body=json.dumps({"request": payload}),
            bodyEncoding="multipart",
            files=[dict(name="fileContent", path=str(path), contentType=mime)],
        )
        op = str(result.get("operationId") or result.get("path", "").split("/")[-1])
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", op):
            raise RuntimeError("Missing operation ID")
        db.execute("UPDATE imports SET op=? WHERE key=?", (op, key))
        db.commit()
    else:
        op = row[0]
    if not op:
        raise RuntimeError(
            "Previous upload uncertain. Check Creator Dashboard before retrying."
        )
    for _ in range(30):
        result = cloud("operations/" + op)
        if result.get("done"):
            break
        time.sleep(3)
    else:
        raise RuntimeError("Pending operation " + op)
    asset = result["response"]
    aid = str(asset["assetId"])
    if not aid.isdecimal() or int(aid) < 1:
        raise ValueError("Invalid asset id")
    print(path.name, "Roblox Asset ID", aid)
    if asset.get("moderationResult", {}).get("moderationState") != "Approved":
        asset = cloud("assets/" + aid)
        if asset.get("moderationResult", {}).get("moderationState") != "Approved":
            raise RuntimeError("Not approved. Check moderation before resuming.")
    db.execute("UPDATE imports SET asset=? WHERE key=?", (aid, key))
    db.commit()
    return aid


def main(args, folder, version, exe):
    parser = argparse.ArgumentParser()
    parser.add_argument("query", nargs="+")
    parser.add_argument(
        "--studio",
        help="File name or Studio ID. Auto-select only for one open session.",
    )
    parser.add_argument(
        "--at", nargs=3, type=float, required=True, metavar=("X", "Y", "Z")
    )
    parser.add_argument("--yaw", type=float, default=0)
    parser.add_argument("--slot", required=True)
    parser.add_argument("--budget", type=int, default=20000)
    parser.add_argument(
        "--save", action="store_true", help="Save the entire open place after upload"
    )
    parser.add_argument("--client", action="store_true")
    parser.add_argument("--upload", metavar="userId:ID|groupId:ID")
    a = parser.parse_args(args)
    if a.save and not a.upload:
        parser.error("--save requires --upload")
    if not re.fullmatch("[A-Za-z0-9_-]{1,60}", a.slot) or not all(
        math.isfinite(x) for x in [*a.at, a.yaw]
    ):
        parser.error("Invalid slot or coordinates")
    db = catalog.index(folder, version)
    candidates = [
        r
        for cat, name, r in catalog.query(db, a.query, -1)
        if cat == "Models" and int(r["tris"]) <= a.budget
    ]
    if not candidates:
        parser.error("No matching models")
    row = max(candidates, key=lambda r: (float(r["score"]), -int(r["tris"])))
    path = (folder / row["path"]).resolve()
    if not path.is_relative_to(folder / "Models") or path.suffix != ".glb":
        raise ValueError(path)
    print(path, row["tris"], "tris")
    studio = Studio(exe)
    try:
        if a.upload and not a.studio:
            parser.error("Choose --studio for permanent uploads")
        if a.client and a.upload:
            parser.error("Use Edit for uploads")
        studio.connect(a.studio, a.client)
        aid = None
        if a.upload:
            with closing(sqlite3.connect(folder.parent / "imports.db")) as con, con:
                aid = upload(studio, con, path, a.upload)
        params = dict(
            slot=a.slot,
            name=path.stem,
            x=a.at[0],
            y=a.at[1],
            z=a.at[2],
            yaw=a.yaw,
            id=aid,
            mesh=None if aid else geometry(path),
        )
        code = Path(__file__).with_name("place.luau").read_text()
        result = studio.lua(
            'local cfg=game:GetService("HttpService"):JSONDecode([['
            + json.dumps(params)
            + "]])\n"
            + code
        )
        if not isinstance(result, dict) or "name" not in result:
            raise RuntimeError(str(result)[:400])
        print(result)
        if aid:
            print("Placed Asset ID", aid)
            if a.save:
                print(studio.tool("save_place"))
    finally:
        studio.p.terminate()
