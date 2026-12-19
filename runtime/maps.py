"""Project-local Obsidian memory, map pipeline and review tools."""

import argparse
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
import worldgen as gen
import workflow

DOC = Path("docs/roblox")
STEPS = [
    (
        "Замысел",
        "rs-art",
        "Выбери эмоцию, первое действие и ориентир. Запиши стиль и источники в Art Direction.",
    ),
    (
        "Схема",
        "rs-world",
        "Покажи сверху спавн, пути, перепады высот, награду и возврат.",
    ),
    (
        "Блокинг",
        "rs-procedural",
        "Собери масштабы и проходы. Сохрани seed и ссылку на модель.",
    ),
    (
        "Проходимость",
        "rs-qa",
        "Пройди с игровой камеры в обе стороны. Запиши время, тупики и точку возрождения.",
    ),
    (
        "Архитектура и рельеф",
        "rs-world",
        "Проверь уклоны, опоры, входы и силуэты с развилок.",
    ),
    (
        "Материалы и свет",
        "rs-art",
        "Сверь палитру и читаемость цели в самом тёмном месте.",
    ),
    (
        "Декор",
        "rs-world",
        "Проверь просветы, коллизии и повторяемость на одном законченном участке.",
    ),
    (
        "Визуальная проверка",
        "rs-visual",
        "Сравни три одинаковых ракурса до и после. Приложи отчёт и открытые риски.",
    ),
    (
        "Оптимизация и Playtest",
        "rs-performance",
        "На целевом устройстве повтори маршрут. Запиши кадры, память, Output и результат.",
    ),
]
VIEWS = {
    "spawn": [0, 6, 56, 0, 4, 0],
    "path": [0, 6, 16, 0, 4, -32],
    "overview": [75, 125, 95, 0, 0, 0],
}
GATES = ["Опора и пересечения", "Путь и спавн", "Коллизии", "Бюджет устройства"]
LABELS = ["Композиция", "Навигация", "Стиль", "Свет", "Плотность", "Масштаб"]


def local(path):
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError(f"Символическая ссылка в пути {path}")
    return path


def create(path, text):
    local(path).parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open("x", encoding="utf-8") as f:
            f.write(text + "\n")


def memory(style="alpine"):
    colors = gen.palette(style)
    notes = {
        "Game Design": "## Обещание игроку\n\n## Первые 30 секунд\n\n## Действие → награда → новая цель\n\n## Критерий успеха",
        "Art Direction": f"Стартовая палитра {style}. Изменяй HEX после названия роли. Новые сборки прочитают эти цвета.\n\n"
        + "\n".join(f"- {k} #{v}" for k, v in colors.items())
        + "\n\n## Референсы и ограничения\n\n## Силуэты, пропорции, материалы\n\n## Время суток и контраст цели\n\n## Подтверждённый кадр",
        "World Design": "## Районы и ориентиры\n\n## Маршрут и масштаб\n\n## Карты\n\nДля новой зоны выполни robloxset map start NAME.",
        "Technical Decisions": "## Журнал решений\n\nДля каждой записи укажи дату, задачу, ограничения, выбор, затронутые пути и способ отката.",
        "Playtest Reports": "## Наблюдения\n\nУкажи версию, устройство, исходные данные, шаги, ожидание, факт, ссылку на кадры и повторный тест.",
    }
    notes.update(
        {
            "Change Log": "Дата · версия · изменение · причина · проверка · откат",
            "Quality History": "Версия · объект · рубрика · доказательства · результат до и после · остаточный риск",
            "Systems": "Система · владелец · исходники · зависимости · сетевые события · схема данных",
            "Technical Debt": "Риск · влияние · воспроизведение · приоритет · условие закрытия",
            "Project Audit": "## Архитектура и Rojo\n\n## Клиент и сервер\n\n## События и данные\n\n## Стиль и ресурсы\n\n## Риски и проверки",
        }
    )
    for name, body in notes.items():
        create(DOC / (name + ".md"), f"# {name}\n\n[[Project Hub]]\n\n{body}")
    create(Path("ROADMAP.md"), workflow.roadmap())
    create(
        DOC / "CURRENT_STATE.md",
        "# Состояние игры\n\n## Проверено\n\n## Открытые вопросы\n\n## Следующий шаг",
    )
    from urllib.parse import quote

    refs = "\n".join(
        f"- [{title}](obsidian://open?vault=LihFolk%20Vault%20V2&file={quote(workflow.topics()[key][0], safe='')})"
        for key, title in [
            ("art", "Стиль района"),
            ("world", "Навигация"),
            ("procedural", "Генерация"),
            ("qa", "Приёмка"),
        ]
    )
    create(
        DOC / "Project Hub.md",
        "# Проект · "
        + Path.cwd().name
        + "\n\n"
        + "\n".join(f"- [[{n}]]" for n in [*notes, "CURRENT_STATE"])
        + "\n- [ROADMAP](../../ROADMAP.md)\n\n## Работа с картой\n\n"
        + steps()
        + "\n\n## LihFolk Vault V2\n\n"
        + refs,
    )

    for name in notes:
        hub = DOC / "Project Hub.md"
        if f"[[{name}]]" not in hub.read_text(encoding="utf-8"):
            link("Project Hub", f"- [[{name}]]")


def steps():
    return "\n".join(
        f"{i}. **{title}** · {skill} — {goal}"
        for i, (title, skill, goal) in enumerate(STEPS, 1)
    )


def link(note, text):
    path = local(DOC / (note + ".md"))
    if text not in path.read_text(encoding="utf-8"):
        with path.open("a", encoding="utf-8") as f:
            f.write("\n" + text + "\n")


def start(folder):
    create(
        folder / "Stages.md",
        f"# {folder.name} · [[World Design]]\n\nОтметь выполненный этап [x] и добавь наблюдение под ним.\n\n"
        + "\n\n".join(
            f"- [ ] {i}. {title} · {skill} — {goal}"
            for i, (title, skill, goal) in enumerate(STEPS, 1)
        ),
    )
    create(folder / "Views.json", json.dumps(VIEWS, indent=2))
    link("World Design", f"- [{folder.name}](maps/{folder.name}/Stages.md)")


def pending(folder):
    for line in (folder / "Stages.md").read_text(encoding="utf-8").splitlines():
        if line.startswith(("- [ ]", "- [~]")):
            return line[6:]
    return "Проверь итоговый отчёт и критерий этапа в ROADMAP.md."


def build(folder, a):
    text = (DOC / "Art Direction.md").read_text(encoding="utf-8")
    colors = dict(re.findall(r"^- (\w+) #([0-9a-fA-F]{6})\s*$", text, re.M))
    if a.style:
        colors = gen.palette(a.style)
    if set(gen.ROLES) - colors.keys():
        raise ValueError("Заполни роли HEX в Art Direction.md или выбери --style")
    if a.curve and max(map(abs, a.curve)) > 10000:
        raise ValueError("Координаты кривой за пределами ±10000")
    if a.curve and a.kind not in ("river", "road"):
        raise ValueError("--curve только для road и river")
    curve = list(zip(a.curve[::2], a.curve[1::2])) if a.curve else None
    parts = gen.generate(a.kind, a.seed, curve)
    config = dict(kind=a.kind, seed=a.seed, curve=curve, palette=colors)
    key = hashlib.sha256(
        json.dumps([config, parts], sort_keys=True).encode()
    ).hexdigest()[:12]
    dest = local(folder / f"{a.kind}-{key}")
    if not dest.exists():
        dest.mkdir()
        gen.export(parts, colors, dest, folder.name)
        create(dest / "Recipe.json", json.dumps(config, indent=2))
        create(
            dest / "preview.project.json",
            json.dumps(
                {
                    "name": "Preview",
                    "tree": {
                        "$className": "DataModel",
                        "Workspace": {
                            "$className": "Workspace",
                            "Zone": {"$path": "Map.rbxmx"},
                        },
                    },
                },
                indent=2,
            ),
        )
        create(
            dest / "Preview.md",
            f"# {folder.name} · {a.kind} · seed {a.seed}\n\n![Вид сверху](Plan.svg)\n\n[Модель](Map.rbxmx) · [Рецепт](Recipe.json)",
        )
    if not (dest / "Preview.md").is_file():
        raise ValueError("Неполная сборка " + str(dest))
    line = f"- [{dest.name}](./{dest.name}/Preview.md)"
    path = folder / "Stages.md"
    if line not in path.read_text(encoding="utf-8"):
        with path.open("a", encoding="utf-8") as f:
            f.write("\n" + line + "\n")
    print(dest / "Map.rbxmx")
    return dest


def audit(path, budget):
    root = ET.parse(path)
    errors = []
    parts = root.findall(".//Item[@class='Part']")
    seen = set()
    if not parts:
        errors.append("Нет Part")
    if len(parts) > budget:
        errors.append(f"Превышен лимит {budget}")
    for i, part in enumerate(parts):
        p = {x.get("name"): x for x in part.find("Properties")}
        name = p["Name"].text
        if p["Anchored"].text != "true":
            errors.append(f"{i} {name} не закреплён")
        coords = tuple(float(e.text) for k in ("size", "CFrame") for e in p[k])
        if (
            len(coords) != 15
            or not all(map(math.isfinite, coords))
            or min(coords[:3]) <= 0
            or max(coords[:3]) > 2048
        ):
            errors.append(f"{i} {name} некорректная геометрия")
        if coords in seen:
            errors.append(f"{i} {name} полное совпадение деталей")
        seen.add(coords)
        if (
            name in {"Crown", "Channel", "Sign", "Shutter"}
            and p["CanCollide"].text != "false"
        ):
            errors.append(f"{i} {name} блокирует движение")
    return len(parts), errors


def capture(views, dest, frames):
    for name in VIEWS:
        values = views[name]
        if (
            len(values) != 6
            or not all(map(math.isfinite, values))
            or values[:3] == values[3:]
        ):
            raise ValueError("Нужны xyz камеры и xyz цели для " + name)
        matches = [
            frames / (name + "." + ext)
            for ext in ("png", "jpg", "jpeg")
            if (frames / (name + "." + ext)).is_file()
        ]
        if len(matches) != 1:
            raise ValueError("Нужен один PNG или JPEG для " + name)
        data = matches[0].read_bytes()
        suffix = (
            "png"
            if data.startswith(b"\x89PNG")
            else "jpg"
            if data.startswith(b"\xff\xd8")
            else None
        )
        if not suffix:
            raise ValueError("Неизвестный формат кадра")
        (dest / f"{name}.{suffix}").write_bytes(data)


def review(folder, a):
    before = folder / "before"
    dest = local(folder / a.phase)
    views = json.loads((folder / "Views.json").read_text())
    if a.phase == "after":
        prior = json.loads((before / "Evidence.json").read_text())
        if (prior["views"], prior["studio"], prior["client"]) != (
            views,
            a.studio,
            a.client,
        ):
            raise ValueError(
                "Изменились камеры, Studio или режим. Начни новую пару кадров."
            )
    if dest.exists():
        raise ValueError("Эта съёмка уже сохранена. Выбери новый --review.")
    import tempfile

    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        capture(views, Path(tmp), a.frames)
        dest.mkdir()
        for f in Path(tmp).iterdir():
            f.rename(dest / f.name)
    create(
        dest / "Evidence.json",
        json.dumps(dict(views=views, studio=a.studio, client=a.client)),
    )
    report = dest / "Report.md"
    lines = [f"# {folder.parent.name} · {folder.name} · {a.phase}"]
    for name in VIEWS:
        image = next(dest.glob(name + ".*"))
        lines.append(f"![{name}]({image.name})")
    lines += [
        "## Оценка W1–W6",
        "Для каждого пункта укажи 0, 1 или 2 вместо ? и добавь наблюдение после оценки.",
    ]
    lines += [f"- {label} = ?" for label in LABELS]
    lines += ["## Проверки в игре", *[f"- [ ] {g}" for g in GATES]]
    create(report, "\n\n".join(lines))
    link(
        "Playtest Reports",
        f"- [{folder.parent.name} {folder.name} {a.phase}]({report.relative_to(DOC).as_posix()})",
    )
    print(report)


def score(folder):
    scores = []
    details = []
    for phase in ("before", "after"):
        text = (folder / phase / "Report.md").read_text(encoding="utf-8")
        values = []
        for label in LABELS:
            match = re.search(rf"^- {label} = ([012])\b", text, re.M)
            if not match:
                raise ValueError(f"Заполни {phase} · {label}")
            values.append(int(match[1]))
        value = sum(x * w for x, w in zip(values, [3, 3, 2, 2, 1, 1])) * 10 / 24
        scores.append(value)
        details.append(values)
        print(phase, round(value, 2), "/ 10")
    print("Изменение", round(scores[1] - scores[0], 2))
    remaining = [g for g in GATES if not re.search(rf"^- \[[xX]\] {g}\b", text, re.M)]
    diffs = [f"- {label} · {old} → {new}" for label, old, new in zip(LABELS, *details)]
    summary = (
        f"## {folder.parent.name} · {folder.name} · {scores[0]:.2f} → {scores[1]:.2f}\n\n"
        + "\n".join(diffs)
    )
    if remaining:
        summary += "\n\nОсталось проверить — " + ", ".join(remaining)
    link("Playtest Reports", summary)
    link("Quality History", summary)
    if remaining:
        raise SystemExit("Остались проверки в игре. Оценка предварительная.")


def slug(value):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,60}", value):
        raise argparse.ArgumentTypeError("Используй буквы A-Z, цифры, _ и -")
    return value


def main(args):
    p = argparse.ArgumentParser(prog="robloxset map")
    sub = p.add_subparsers(dest="action", required=True)
    for action in ("memory", "start", "next", "build", "audit", "capture", "score"):
        c = sub.add_parser(action)
        if action == "memory":
            c.add_argument("--style", choices=gen.STYLES, default="alpine")
            continue
        c.add_argument("name", type=slug)
        if action in ("build", "audit"):
            c.add_argument("--budget", type=int, default=600)
        if action == "build":
            c.add_argument("kind", choices=gen.KINDS)
            c.add_argument("--seed", type=int, default=42)
            c.add_argument("--curve", nargs=6, type=int)
            c.add_argument("--style", choices=gen.STYLES)
        if action == "audit":
            c.add_argument("version", type=slug)
        if action in ("capture", "score"):
            c.add_argument("--review", type=slug, default="01")
        if action == "capture":
            c.add_argument("phase", choices=["before", "after"])
            c.add_argument("--studio", required=True)
            c.add_argument(
                "--frames",
                required=True,
                type=Path,
                help="Directory with spawn, path and overview PNG/JPG captured by Codex",
            )
            c.add_argument("--client", action="store_true")
    a = p.parse_args(args)
    if a.action == "memory":
        memory(a.style)
        print(DOC / "Project Hub.md")
        return
    folder = local(DOC / "maps" / a.name)
    if a.action in ("start", "build"):
        memory()
        start(folder)
    if a.action in ("build", "audit"):
        dest = build(folder, a) if a.action == "build" else local(folder / a.version)
        count, errors = audit(local(dest / "Map.rbxmx"), a.budget)
        print(f"Part {count}/{a.budget}. Проверка файла, без Playtest.")
        if errors:
            raise SystemExit("\n".join(errors))
    if a.action in ("capture", "score"):
        pair = local(folder / ("review-" + a.review))
        if a.action == "score":
            return score(pair)
        create(
            pair / "Views.json",
            local(folder / "Views.json").read_text(encoding="utf-8"),
        )
        review(pair, a)
        return
    print("Дальше —", pending(folder))
