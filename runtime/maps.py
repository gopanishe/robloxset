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
import selection
import review as journal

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


def memory(style=None):
    colors = gen.palette(style) if style else dict.fromkeys(gen.ROLES, "??????")
    notes = {
        "Game Design": "## Обещание игроку\n\n## Первые 30 секунд\n\n## Действие → награда → новая цель\n\n## Критерий успеха",
        "Art Direction": f"Палитра {style or 'проекта'}. Изменяй HEX после названия роли. Новые сборки прочитают эти цвета.\n\n"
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
    return "Примеры этапов. Адаптируй под задачу.\n" + "\n".join(
        f"{i}. **{title}** · {skill} — {goal}"
        for i, (title, skill, goal) in enumerate(STEPS, 1)
    )


def link(note, text):
    path = local(DOC / (note + ".md"))
    if text not in path.read_text(encoding="utf-8"):
        with path.open("a", encoding="utf-8") as f:
            f.write("\n" + text + "\n")


def start(folder):
    create(folder / "Stages.md", f"# {folder.name} · [[World Design]]\n\n"
           "Добавь этапы зоны строками `- [ ] Название` и приложи наблюдения.")
    create(folder / "Views.json", json.dumps(dict.fromkeys(["spawn", "path", "base"], []), indent=2))
    create(folder / "Rubric.json", "{}")
    link("World Design", f"- [{folder.name}](maps/{folder.name}/Stages.md)")


def digest(pair):
    h = hashlib.sha256()
    for path in sorted(pair.glob("*/*")):
        if path.is_file() and path.suffix in (".png", ".jpg", ".md", ".json"):
            h.update(path.relative_to(pair).as_posix().encode())
            h.update(local(path).read_bytes())
    h.update(local(pair / "Views.json").read_bytes())
    rubric = local(pair / "Rubric.json")
    if rubric.is_file():
        h.update(rubric.read_bytes())
    return h.hexdigest()


def verified(pair):
    marker = local(pair / "Score.sha256")
    return (marker.is_file() and (pair / "Views.json").is_file()
            and marker.read_text() == digest(pair))


def gaps(folder):
    if not selection.ready(local(folder / "Assets.json")):
        yield f"rs-assets · map shortlist {folder.name} TAG ... → map select {folder.name} NAME или --skip 'причина'"
    if not any(verified(pair) for pair in folder.glob("review-*")):
        yield f"rs-visual · нужны spawn/path/base до и после, отчёты и успешный map score {folder.name}"


def pending(folder):
    stages = local(folder / "Stages.md").read_text(encoding="utf-8").splitlines()
    open_items = [line for line in stages if line.startswith(("- [ ]", "- [~]"))]
    return "\n".join([*open_items, *gaps(folder)]) or "Нет открытых пунктов"


def layout(path, colors):
    parts = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(parts, list) or not parts:
        raise ValueError("Expected non-empty JSON part list")
    for part in parts:
        if (not isinstance(part, list) or len(part) != 10
                or not isinstance(part[0], str) or not part[0].isprintable()
                or not isinstance(part[1], str) or part[1] not in colors
                or not all(type(v) in (float, int) and math.isfinite(v) for v in part[2:9])
                or not all(0 < v <= 2048 for v in part[5:8])
                or type(part[9]) is not bool):
            raise ValueError("Expected [name, role, x, y, z, w, h, d, yawRadians, solid]")
    return parts


def build(folder, a):
    text = (DOC / "Art Direction.md").read_text(encoding="utf-8")
    colors = dict(re.findall(r"^- (\w+) #([0-9a-fA-F]{6})\s*$", text, re.M))
    if a.style:
        colors = gen.palette(a.style)
    if a.kind != "custom" and set(gen.ROLES) - colors.keys():
        raise ValueError("Заполни роли HEX в Art Direction.md или выбери --style")
    if a.curve and max(map(abs, a.curve)) > 10000:
        raise ValueError("Координаты кривой за пределами ±10000")
    if a.curve and a.kind not in ("river", "road"):
        raise ValueError("--curve только для road и river")
    curve = list(zip(a.curve[::2], a.curve[1::2])) if a.curve else None
    if (a.kind == "custom") != bool(a.layout):
        raise ValueError("Use custom with --layout FILE")
    parts = layout(a.layout, colors) if a.layout else gen.generate(a.kind, a.seed, curve)
    config = dict(kind=a.kind, seed=a.seed, curve=curve, palette=colors)
    if a.layout:
        config["parts"] = parts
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


def camera_names(views):
    # Older projects used overview instead of the base camera.
    if not isinstance(views, dict):
        raise ValueError("Expected camera object")
    names = ("spawn", "path", "base" if "base" in views else "overview")
    if set(views) != set(names):
        raise ValueError("Expected spawn, path and base cameras")
    for name in names:
        values = views[name]
        if (
            not isinstance(values, list) or len(values) != 6
            or not all(type(v) in (int, float) and math.isfinite(v) for v in values)
            or values[:3] == values[3:]
        ):
            raise ValueError("Нужны xyz камеры и xyz цели для " + name)
    if len({tuple(views[n][:3]) for n in names}) != 3:
        raise ValueError("Нужны три разные позиции камер")
    return names


def frame_data(views, frames):
    seen = set()
    for name in camera_names(views):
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
        fingerprint = hashlib.sha256(data).digest()
        if fingerprint in seen:
            raise ValueError("Кадры разных камер совпадают")
        seen.add(fingerprint)
        yield f"{name}.{suffix}", data


def capture(views, dest, frames):
    for filename, data in frame_data(views, frames):
        (dest / filename).write_bytes(data)


def rubric(folder):
    path = local(folder / "Rubric.json")
    if not path.exists() and (folder / "before/Evidence.json").is_file():
        return dict(zip(LABELS, [3, 3, 2, 2, 1, 1]))
    if not path.is_file():
        raise ValueError("Создай Rubric.json в папке зоны")
    weights = json.loads(path.read_text())
    if (not isinstance(weights, dict) or not weights
            or any(not re.fullmatch(r"[\w][\w .()-]*", k) or k != k.strip()
                   or type(v) not in (int, float) or not math.isfinite(v) or v <= 0
                   for k, v in weights.items()) or not math.isfinite(sum(weights.values()))):
        raise ValueError("Заполни Rubric.json положительными весами критериев")
    return weights


def review(folder, a):
    before = folder / "before"
    dest = local(folder / a.phase)
    weights = rubric(folder)
    views = json.loads((folder / "Views.json").read_text())
    if a.phase == "after":
        prior = json.loads((before / "Evidence.json").read_text())
        if prior.get("weights", weights) != weights:
            raise ValueError("Изменились веса")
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
    evidence = dict(views=views, studio=a.studio, client=a.client)
    if (folder / "Rubric.json").exists():
        evidence["weights"] = weights
    create(dest / "Evidence.json", json.dumps(evidence))
    report = dest / "Report.md"
    lines = [f"# {folder.parent.name} · {folder.name} · {a.phase}"]
    for name in camera_names(views):
        image = next(dest.glob(name + ".*"))
        lines.append(f"![{name}]({image.name})")
    lines += [
        "## Оценка по Rubric.json",
        "Для каждого пункта укажи 0, 1 или 2 вместо ? и добавь наблюдение после оценки.",
    ]
    lines += [f"- {label} = ?" for label in weights]
    lines += ["## Проверки в игре", *[f"- [ ] {g}" for g in GATES]]
    create(report, "\n\n".join(lines))
    link(
        "Playtest Reports",
        f"- [{folder.parent.name} {folder.name} {a.phase}]({report.relative_to(DOC).as_posix()})",
    )
    print(report)


def score(folder):
    weights = rubric(folder)
    views = json.loads(local(folder / "Views.json").read_text())
    previous = None
    for phase in ("before", "after"):
        evidence = json.loads(local(folder / phase / "Evidence.json").read_text())
        frames = {data for _, data in frame_data(views, folder / phase)}
        if evidence.get("weights", weights) != weights:
            raise ValueError("Изменились веса")
        if evidence["views"] != views or (previous and previous != evidence):
            raise ValueError("Камеры, Studio или режим не совпадают")
        if previous and frames == prior_frames:
            raise ValueError("Обе серии кадров совпадают")
        previous, prior_frames = evidence, frames
    total = sum(weights.values())
    scores = []
    details = []
    for phase in ("before", "after"):
        text = (folder / phase / "Report.md").read_text(encoding="utf-8")
        values = []
        for label in weights:
            match = re.search(rf"^- {re.escape(label)} = ([012])\b", text, re.M)
            if not match:
                raise ValueError(f"Заполни {phase} · {label}")
            values.append(int(match[1]))
        value = sum(x * (w / total) for x, w in zip(values, weights.values())) * 5
        scores.append(value)
        details.append(values)
        print(phase, round(value, 2), "/ 10")
    print("Изменение", round(scores[1] - scores[0], 2))
    remaining = [g for g in GATES if not re.search(rf"^- \[[xX]\] {g}\b", text, re.M)]
    diffs = [f"- {label} (вес {weights[label]}) · {old} → {new}" for label, old, new in zip(weights, *details)]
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
    local(folder / "Score.sha256").write_text(digest(folder))


def slug(value):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,60}", value):
        raise argparse.ArgumentTypeError("Используй буквы A-Z, цифры, _ и -")
    return value


def main(args, db=None):
    p = argparse.ArgumentParser(prog="robloxset map")
    sub = p.add_subparsers(dest="action", required=True)
    for action in ("memory", "start", "next", "shortlist", "select", "build", "audit", "capture", "score"):
        c = sub.add_parser(action)
        if action == "memory":
            c.add_argument("--style", choices=gen.STYLES)
            continue
        c.add_argument("name", type=slug)
        if action == "shortlist":
            c.add_argument("terms", nargs="+")
        if action == "select":
            c.add_argument("models", nargs="*")
            c.add_argument("--skip")
        if action in ("build", "audit"):
            c.add_argument("--budget", type=int, default=600)
        if action == "build":
            c.add_argument("kind", choices=[*gen.KINDS, "custom"])
            c.add_argument("--layout", type=Path)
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
                help="Directory with spawn, path and base PNG/JPG captured by Codex",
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
        journal.record("zone", a.name)
    if a.action in ("shortlist", "select"):
        if not (folder / "Stages.md").is_file():
            raise ValueError("Сначала выполни map start " + a.name)
        path = local(folder / "Assets.json")
        if a.action == "shortlist":
            data = {"queries": selection.shortlist(db, a.terms)}
        else:
            data = json.loads(path.read_text(encoding="utf-8"))
            data["decision"] = selection.select(data["queries"], a.models, a.skip)
            print(data["decision"])
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        journal.record("zone", a.name)
        return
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
        if not (pair / "Views.json").exists():
            if a.phase != "before":
                raise ValueError("Сначала выполни capture before")
            views = json.loads(local(folder / "Views.json").read_text())
            camera_names(views)
            weights = rubric(folder)
            create(pair / "Rubric.json", json.dumps(weights, ensure_ascii=False))
            create(pair / "Views.json", json.dumps(views))
        review(pair, a)
        return
    print(pending(folder))
