"""Compose one local development brief from the bundled skill routes."""

import argparse
import re

import review
import catalog
import workflow


TOPICS = workflow.topics()
WORK = {key: skill[3] for key, skill in workflow.SKILLS.items()}

TAGS = {
    "pinetree": "лес(?!т)|сосн|деревь|forest|pine|trees?",
    "boulder": "пещер|cave|скал|камн|валун|rock|boulder",
    "lantern": "фонар|lantern",
    "chest": "сундук|chest",
    "crate": "ящик|crate",
    "fence": r"забор|fence|арен[ау]|\bкарт[ау]\b|\bmap\b",
    "gem": "кристалл|руда|руды|crystal|gem",
    "coin": "монет|coin",
    "sword": "меч|sword",
    "wood": "деревян|wood",
    "clear_day": "дневн|ясн|clear day",
    "sky": "небо|sky",
    "iceball": "ледян|льда|iceball",
    "slashsweep": "взмах|slash",
    "swordheavy": "тяж[её]л.*удар|heavy attack",
}


def world_profiles(task):
    return [
        (name, note, check)
        for name, pattern, note, check in workflow.WORLD
        if re.search(pattern, task, re.I)
    ]


def choose(task, explicit=()):
    keys = list(explicit or ())
    if world_profiles(task) or re.search(
        r"\b(?:карт(?:а|у|ы|е|ой)?|плейс\w*|сцен[ауые]|пещер\w*|map|level|cave|arena|obby|steal an egg)\b", task, re.I
    ):
        keys = workflow.expand([*keys, "world"])
    if explicit:
        return workflow.expand(keys)
    for key, pattern in [
        ("assets", "ассет|asset|импорт|import"),
        ("procedural", "процедурн|procedural"),
        ("ui", r"интерфейс|\bui\b"),
        ("shop", "магазин|shop"),
        ("rewards", "ежеднев|daily reward"),
        ("rounds", "раунд|round"),
        ("debug", "ошибк|debug|баг"),
        ("data", "datastore|сохранени"),
    ]:
        if re.search(pattern, task, re.I) and key not in keys:
            keys.append(key)
    return workflow.expand(keys or ["director"])


def dependencies(folder, requested, project):
    """Static imports used by the pinned LihFolk modules, without executing Luau."""
    modules = {p.stem: p for p in folder.glob("*/*.luau")}
    seen = set()

    def visit(name, stack):
        if name in stack:
            raise ValueError("Cycle: " + " → ".join(stack + [name]))
        if name in seen:
            return
        if name not in modules:
            raise ValueError("Missing: " + " → ".join(stack + [name]))
        path = modules[name]
        children = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("--") or "require(" not in line:
                continue
            match = re.search(
                r"""require\((?:script\.Parent|Shared|ReplicatedStorage)((?:(?:\.\w+)|(?::WaitForChild\(["']\w+["']\)))+)\)""",
                line,
            )
            if not match:
                print("Проверь вручную", path, line.strip())
                continue
            children.append(re.findall(r"\w+", match[1])[-1])
        for child in children:
            visit(child, stack + [name])
        seen.add(name)
        print(path.relative_to(folder), "→", ", ".join(children) or "—")
        for f in project.rglob(name + ".*"):
            if f.suffix in (".lua", ".luau"):
                print("Сверь существующий модуль", f)

    for name in requested:
        visit(name, [])
    return seen


def candidates(db, task):
    tags = [tag for tag, pattern in TAGS.items() if re.search(pattern, task.lower())]
    if "clear_day" in tags and "sky" in tags:
        tags.remove("sky")
    seen = set()
    for tag in tags[:6]:
        category = {
            "wood": "Materials",
            "sky": "Skies",
            "clear_day": "Skies",
            "swordheavy": "Animations",
            "iceball": "VFX",
            "slashsweep": "VFX",
        }.get(tag, "Models")
        rows = [
            (label, row)
            for cat, label, row in catalog.query(db, [tag], -1)
            if cat == category
        ]
        if not rows:
            continue
        name, row = max(
            rows,
            key=lambda pair: (
                float(pair[1].get("score") or 0),
                -int(pair[1].get("tris") or 0),
            ),
        )
        if name in seen:
            continue
        seen.add(name)
        yield category, name, row


def main(args, sources, kit, vault, routes):
    p = argparse.ArgumentParser(
        prog="robloxset brief",
        description="Локальный подбор инструкций, модулей, заметок и ресурсов",
    )
    p.add_argument("task", nargs="+")
    p.add_argument("--module", action="append", default=[])
    p.add_argument("--topic", action="append", choices=WORK)
    a = p.parse_args(args)
    task = " ".join(a.task)
    topics = choose(task, a.topic)
    print("До реализации выполни: robloxset study", *topics)
    added = [key for key in topics if key not in (a.topic or [])]
    if added:
        print("Автоматически добавлены:", workflow.tags(" ".join(added)))
    if "assets" in topics:
        print(WORK["assets"])
    if "world" in topics:
        extra = "egg nest" if re.search("egg|яйц", task, re.I) else ""
        print("R = robloxset. R map start Zone → R map shortlist Zone tree fence rock", extra)
        print("Открой превью. После блокинга примени модели и запиши R map select Zone NAME ... или --skip 'причина'.")
        print("Сними spawn/path/base → R map capture Zone before --studio ID --frames DIR")
        print("Исправь видимую проблему, повтори capture с after. Заполни оба Report.md.")
        print("R map score Zone → Playtest и повторный score → R review check 'результат' → R map next Zone → R review")
    for key in topics:
        print("-", WORK[key])
        print("  Навык: rs-" + key)
        note = TOPICS[key][0]
        print(
            "  Vault V2", vault / note if (vault / note).is_file() else "не установлен"
        )
    if "world" in topics:
        for name, note, check in world_profiles(task):
            print(name, "—", check)
            print("  Vault V2", vault / note if (vault / note).is_file() else note)
        print("Для новой зоны — map start NAME. Для продолжения — map next NAME.")
        print(
            "Стиль — rs-art · Геометрия — rs-procedural · Сравнение кадров — rs-visual"
        )
    if a.module:
        from pathlib import Path

        dependencies(sources / "lihfolk-systems/src", a.module, Path("src"))
    for pattern, title in [
        ("раунд|round", "Round-Based Minigame Loop"),
        ("питом|pet hatching", "Pet Hatching and Following"),
        ("ежеднев|daily reward", "Daily Rewards System"),
        ("game ?pass|робукс|robux", "Shop with Game Passes and Developer Products"),
    ]:
        example = vault / "24 Worked Builds" / (title + " End to End.md")
        if re.search(pattern, task.lower()) and example.is_file():
            print("Пример", example)
    db = kit / "catalog.db"
    if db.exists() and "assets" in topics:
        for cat, name, row in candidates(db, task):
            print(
                cat,
                name,
                row.get("dims_studs", ""),
                row.get("preview") or row.get("path") or "",
            )
    elif "assets" in topics:
        print("Каталог пока не установлен. Для ресурсов используй install.")
    if "world" in topics:
        print("Проверка: вид со спавна → проход до цели и назад → коллизии → кадр из Play.")
    print("Запиши применение через review plan и результаты через review check.")
    review.record("brief", topics)
