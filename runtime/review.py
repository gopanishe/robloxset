"""Project-local record of CLI output and the author's observations."""
import argparse
import json
import workflow
import localpacks
from pathlib import Path

LOG = Path("docs/roblox/Review.jsonl")


def active():
    return Path(".robloxset.json").is_file() and Path("docs/roblox").is_dir()


def record(event, value):
    if not active():
        return
    if LOG.is_symlink() or LOG.resolve().parent != Path.cwd() / "docs/roblox":
        raise ValueError("Unsafe review path")
    with LOG.open("a", encoding="utf-8") as out:
        print(json.dumps([event, value], ensure_ascii=False), file=out)


def study(keys, root, vault, topics, kit=None):
    if not keys:
        raise ValueError("study KEY [KEY ...]")
    for key in dict.fromkeys(raw.removeprefix("rs-") for raw in keys):
        if key not in topics:
            raise ValueError("Unknown skill " + key)
        materials = [
            ("skill", root / "skills" / ("rs-" + key) / "SKILL.md"),
            ("vault", vault / topics[key][0]),
        ]
        if kit is not None and (pack := workflow.pack_name(key)):
            if problem := localpacks.check(kit, pack):
                print(problem)
                record("unavailable", key)
            else:
                materials.insert(1, ("pack", kit / "local-packs" / pack / "SKILL.md"))
        for event, path in materials:
            print(path, path.read_text(encoding="utf-8"), sep="\n", flush=True)
            record(event, key)


def main(args):
    p = argparse.ArgumentParser(prog="robloxset review")
    p.add_argument("stage", nargs="?", choices=["start", "plan", "check"])
    p.add_argument("note", nargs="*")
    a = p.parse_args(args)
    if not active():
        p.error("Run init and work from the game root")
    if a.stage == "start":
        if a.note:
            p.error("review start takes no arguments")
        record("start", None)
    elif a.stage:
        note = " ".join(a.note).strip()
        if not note:
            p.error("Describe a decision or observation")
        record(a.stage, note)
    entries = {}
    if LOG.exists() and not LOG.is_symlink():
        for line in LOG.read_text(encoding="utf-8").splitlines():
            event, value = json.loads(line)
            if event in ("start", "brief"):  # Legacy journal boundary
                entries.clear()
            if event == "unavailable":
                entries["pack"] = [k for k in entries.get("pack", []) if k != value]
            entries.setdefault(event, []).append(value)
    print("Текущая задача. Вывод CLI не подтверждает применение материалов.")
    keys = list(dict.fromkeys(entries.get("skill", [])))
    missing = []
    for key in keys:
        events = ["skill", "vault"]
        if key in workflow.SKILLS and workflow.pack_name(key):
            events.insert(1, "pack")
        if any(key not in entries.get(e, []) for e in events):
            missing.append(key)
        print("rs-" + key, *[e + (" ✓" if key in entries.get(e, []) else " —")
                             for e in events])
    if missing:
        print("Пропущено. Выполни robloxset study", *missing)
    if entries.get("zone"):
        import maps

        zones = entries.get("zone", [])
        for zone in dict.fromkeys(zones):
            folder = maps.local(maps.DOC / "maps" / maps.slug(zone))
            if not (folder / "Stages.md").is_file():
                print("Нет Stages.md для", zone)
                continue
            print(zone, maps.pending(folder))
            assets = maps.local(folder / "Assets.json")
            if assets.is_file():
                print("Выбор моделей:", json.loads(assets.read_text()).get("decision"))
            for gap in maps.gaps(folder):
                print("Пропущено:", gap)
        if not entries.get("check"):
            print("Нет наблюдения Playtest. Выполни review check после проверки.")
    if not keys:
        print("Нет записей study")
    for event in ("plan", "check"):
        print(event, *entries.get(event, ["—"]), sep="\n  ")
