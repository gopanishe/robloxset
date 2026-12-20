"""Fetch verified slices of the original release, never redistribute pack files."""

import csv
import hashlib
import json
import os
import re
import struct
import subprocess
import tempfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import assetpacks
import catalog

MANIFEST = json.loads(Path(__file__).with_suffix(".json").read_text())
RELEASE = "https://github.com/lihfolk-cy/v2-vault/releases/download/v2.5.0/LIH.FOLK.VAULT.V2.FULL.zip"
DUNGEON = "https://codeload.github.com/KayKit-Game-Assets/KayKit-Dungeon-Remastered-1.0/zip/b0ca9bd96a8072ab36a3a5464f00ed1e06a16d07"


def get(url, *args):
    # Keep temporary signed URLs out of error messages.
    if not re.fullmatch(r'https://[^"\\\s]+', url):
        raise ValueError("Invalid asset URL")
    return subprocess.run(
        [
            "curl",
            "-q",
            "-fsSL",
            "--proto",
            "=https",
            "--retry",
            "3",
            "--connect-timeout",
            "20",
            "--max-time",
            "240",
            "-A",
            "Mozilla/5.0",
            *map(str, args),
            "-K",
            "-",
        ],
        input=f'url = "{url}"\n'.encode(),
        stdout=subprocess.PIPE,
        check=True,
    ).stdout


def unpack_block(data, root):
    pos = 0
    while pos < len(data):
        sig, _, flags, method, _, _, _, size, raw, n, m = struct.unpack_from(
            "<4s5H3I2H", data, pos
        )
        if sig != b"PK\x03\x04" or flags & 8 or method not in (0, 8):
            raise ValueError("Unexpected ZIP record")
        pos += 30
        name = data[pos : pos + n].decode("utf-8")
        rel = Path(name).relative_to("LihFolk Asset Pack")
        path = root / rel
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(name)
        pos += n + m
        content = data[pos : pos + size]
        pos += size
        if method == 8:
            content = zlib.decompress(content, -15)
        if len(content) != raw:
            raise ValueError(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(content)


def reduce_catalogs(root):
    for file, ids in MANIFEST["selection"].items():
        path = root / file
        with path.open(encoding="utf-8-sig", newline="") as src:
            reader = csv.DictReader(src)
            rows = [r for r in reader if (r.get("asset") or r.get("id")) in ids]
        if len(rows) != len(ids) or not all((root / r["path"]).exists() for r in rows):
            raise ValueError(file)
        with path.open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=reader.fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    index = root / "INDEX.md"
    lines = (
        index.read_text(encoding="utf-8")
        .replace("Models (815)", "Models (106)")
        .replace("Materials (204)", "Materials (101)")
    )
    index.write_text(
        re.sub(r"`[^`\n]+/_sheets/`", "gallery.html", lines)
        .split("`Dataset/`")[0]
        .rstrip()
        + "\n",
        encoding="utf-8",
    )
    (root / ".curated").write_text("106 models, 101 materials\n")


def lihfolk(kit, version):
    dest = kit / "assets"
    if dest.exists():
        if (
            not (dest / "INDEX.md").is_file()
            or not (dest / ".version").is_file()
            or (dest / ".version").read_text() != version
        ):
            raise SystemExit(f"Unmanaged assets at {dest}")
        return
    archive = kit / "full.zip"
    url = (
        None
        if archive.is_file()
        else get(
            RELEASE,
            "-r",
            "0-0",
            "--max-filesize",
            1,
            "-o",
            os.devnull,
            "-w",
            "%{url_effective}",
        ).decode()
    )
    cache = kit / ".asset-blocks"
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=kit) as tmp:
        root = Path(tmp) / "assets"

        def extract(block):
            start, end, digest = block
            part = cache / digest
            if (
                part.exists()
                and hashlib.sha256(part.read_bytes()).hexdigest() == digest
            ):
                data = part.read_bytes()
            elif url is None:
                with archive.open("rb") as src:
                    src.seek(start)
                    data = src.read(end - start)
            else:
                data = get(
                    url, "--range", f"{start}-{end - 1}", "--max-filesize", end - start
                )
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Invalid LihFolk range {start}-{end - 1}")
            if url and not part.exists():
                part.write_bytes(data)
            unpack_block(data, root)

        with ThreadPoolExecutor(max_workers=4) as pool:
            for i, _ in enumerate(pool.map(extract, MANIFEST["blocks"]), 1):
                if i % 20 == 0:
                    print("LihFolk", i, "/", len(MANIFEST["blocks"]), flush=True)
        reduce_catalogs(root)
        (root / ".version").write_text(version)
        root.rename(dest)
    for _, _, digest in MANIFEST["blocks"]:
        (cache / digest).unlink(missing_ok=True)
    if not any(cache.iterdir()):
        cache.rmdir()


def pack(kit, name, digest):
    dest = kit / "AssetPacks" / name
    if (dest / "index.json").is_file():
        return
    print("Downloading", name, flush=True)
    with tempfile.TemporaryDirectory(dir=kit) as tmp:
        path = Path(tmp) / (name + ".zip")
        if name == "dungeon":
            get(DUNGEON, "-o", path)
        else:
            page = "https://kenney.nl/assets/" + name
            cookies = Path(tmp) / "cookies"
            args = ("-c", cookies, "-b", cookies)
            html = get(page, *args).decode()
            match = re.search(r"""data-download-id=['"]([a-f0-9]+)['"]""", html)
            if not match:
                raise ValueError(f"Missing download link at {page}")
            url = json.loads(
                get("https://kenney.nl/download-link/" + match[1], *args, "-e", page)
            )["url"]
            if not url.startswith("https://kenney.nl/download/"):
                raise ValueError(page)
            get(url, *args, "-e", page, "-o", path)
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Checksum mismatch: {name}")
        assetpacks.install(kit, path)


def install(kit, version):
    kit = kit.resolve()
    kit.mkdir(parents=True, exist_ok=True)
    lihfolk(kit, version)
    for name, digest in MANIFEST["packs"].items():
        pack(kit, name, digest)
    folder = kit / "assets"
    catalog.gallery(folder, catalog.index(folder, version))
