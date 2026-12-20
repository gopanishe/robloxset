"""Optional, user-supplied Blender packs. Never execute package code."""
import shutil
import tempfile
from pathlib import Path

PACKS = {
    "roblox-map-builder": ("scripts/roblox_export.py", "scripts/pro_lib.py"),
    "lihfolk-stud-voxel": ("assets/roblox_square_studs.png", "scripts/studlib.py", "scripts/brick_rig.py"),
}


def install(kit, source):
    source = Path(source).expanduser().resolve()
    for name in PACKS:
        if (source / "SKILL.md").is_file():
            if f"name: {name}" in (source / "SKILL.md").read_text().splitlines():
                break
        elif (source / (name + "\\SKILL.md")).is_file():
            break
    else:
        raise ValueError("Unknown Blender pack")
    dest = kit / "local-packs" / name
    if dest.exists() or dest.is_symlink() or dest.resolve().is_relative_to(source):
        raise ValueError(f"Check existing or nested destination {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / name
        for item in source.rglob("*"):
            if item.is_symlink():
                raise ValueError(f"Unexpected link {item}")
            if not item.is_file():
                continue
            parts = item.relative_to(source).as_posix().replace("\\", "/").split("/")
            if parts[0] == name:
                parts.pop(0)
            if len(parts) > 1 and not parts[-1] and item.stat().st_size == 0:
                continue
            if any(p in ("", ".", "..") for p in parts):
                raise ValueError(f"Unsafe path {item}")
            target = stage.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with item.open("rb") as src, target.open("xb") as out:
                shutil.copyfileobj(src, out)
        for required in ("SKILL.md", *PACKS[name]):
            if not (stage / required).is_file():
                raise ValueError(f"Missing {required}")
        stage.rename(dest)
    return dest


def available(kit):
    for name in PACKS:
        path = kit / "local-packs" / name / "SKILL.md"
        if path.is_file():
            yield name, path


def check(kit, name):
    folder = kit / "local-packs" / name
    missing = [file for file in ("SKILL.md", *PACKS[name]) if not (folder / file).is_file()]
    if missing:
        return f"{name}: нет {', '.join(missing)} в {folder}. Установка: robloxset packs PATH"
    return None
