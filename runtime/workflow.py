"""One project roadmap and a shared next-action policy for CLI and Codex."""

import re
import sys
from pathlib import Path

PHASES = [
    (
        "Исследование",
        "Определи аудиторию, жанр, отличие игры и один измеримый признак интереса.",
        "idea analytics",
    ),
    (
        "Концепция",
        "Опиши первые 30 секунд и цикл «действие → награда → новая цель» в коротком PRD.",
        "prd slice triage",
    ),
    (
        "Прототип",
        "Собери и пройди один цикл в Studio на черновой геометрии.",
        "systems studio",
    ),
    (
        "Вертикальный срез",
        "Доведи один маршрут от спавна до награды до целевого качества и проверь на телефоне.",
        "ux feedback mobile",
    ),
    (
        "Производство",
        "Проверь ключевые механики, серверные правила и восстановление прогресса до расширения контента.",
        "plan systems data",
    ),
    (
        "Внутреннее тестирование",
        "Пройди регрессию, мобильный ввод, нагрузку, права и безопасность экономики.",
        "qa network performance",
    ),
    (
        "Закрытое тестирование",
        "Проверь события воронки, собери наблюдения тестеров и разбери причины выхода.",
        "analytics triage",
    ),
    (
        "Полировка и баланс",
        "Исправь главный провал в первом цикле и сравни результат с исходным замером.",
        "ux economy feedback",
    ),
    (
        "Подготовка и запуск",
        "Сверь страницу, правила, заметки версии и откат. Публикуй только по явной команде.",
        "policy release",
    ),
    (
        "Обновления",
        "Сопоставь результаты события с контрольной группой и выбери дату следующего обзора.",
        "live analytics",
    ),
    (
        "Поддержка и рост",
        "Проведи очередной разбор ошибок, отзывов и метрик. Выбери одно улучшение.",
        "triage debug live",
    ),
]
# The phase goal describes the work. The gate describes observable evidence.
GATES = [
    "Есть сравнение двух игровых циклов, целевой игрок и измеримый прогноз. Если отличие нельзя показать одним действием, сузь гипотезу.",
    "В PRD видны первые 30 секунд, награда и новая цель. Выделен первый независимо проверяемый сценарий.",
    "В Studio игрок сам завершил цикл и начал второй. При тупике исправь первую непонятную подсказку.",
    "Один маршрут работает с целевым оформлением, касаниями и понятным отказом. Запиши устройство и время до цели.",
    "Проверены владельцы состояния, повтор запроса и восстановление после выхода для применимых систем. Нет двойной выдачи.",
    "Есть результаты на двух клиентах и телефоне, замеры, Output и применимые проверки данных, покупок и импортов. Блокеры воспроизведены и закрыты.",
    "События тестовой группы сверены с наблюдениями игроков. Для главной точки выхода есть воспроизведение или план замера.",
    "До и после правки сравнили один сценарий в одинаковых условиях. Проверены соседние механики и темп прогрессии.",
    "Проверены страница игры, ограничения, сборка и откат. Отдельно запиши факт запуска, только если он действительно состоялся.",
    "Событие завершилось корректно, выдачи сверены, эффект сравнили с базой. Назначена дата следующего обзора.",
    "Разобраны ошибки и отзывы за период. Следующая гипотеза имеет метрику, ответственного и дату проверки.",
]

HINTS = {
    "place": (
        "Проверь модель с точки спавна, пройди вдоль неё и проверь коллизии.",
        "world visual",
    ),
    "import": (
        "Проверь ресурс в Playtest. Для временного превью повтори импорт с --client.",
        "studio qa",
    ),
    "assets": (
        "Сверь масштаб и стиль кандидата с картой и выбери место в сцене.",
        "assets world",
    ),
    "gallery": (
        "Выбери один комплект по палитре и проверь его в тестовой зоне.",
        "assets visual",
    ),
    "serve": (
        "Подключи Rojo к открытой игре и проверь соответствие дерева исходникам.",
        "studio",
    ),
    "check": (
        "Пройди изменённый сценарий в Studio и проверь Output и отказ.",
        "studio qa",
    ),
    "update": (
        "Выполни robloxset doctor и повтори ключевой игровой сценарий.",
        "qa",
    ),
    "install": ("Открой папку игры в Codex и выполни doctor.", "director studio"),
}


def tags(keys):
    return " ".join("rs-" + k.removeprefix("rs-") for k in keys.split())


def roadmap():
    lines = [
        "# План разработки",
        "",
        "[ ] предстоит · [~] проверено, ждёт решения · [x] принято",
        "",
        "## Этапы",
        "",
    ]
    for i, (name, goal, keys) in enumerate(PHASES, 1):
        lines.append(f"- [ ] {i}. {name} — {goal} ({tags(keys)})")
    return "\n".join(lines) + "\n\n## Игровые задачи\n"


def current(path=Path("ROADMAP.md")):
    if not path.is_file():
        return PHASES[0][1:]
    rows = re.findall(
        r"^[ \t]*[-*] \[([ ~xX])\][ \t]+(.+)$", path.read_text(encoding="utf-8"), re.M
    )
    if not rows:
        return (
            "Сопоставь план с последним тестом и уточни ближайшую задачу.",
            "director plan",
        )
    phases, jobs, states, other = [], [], {}, []
    for status, title in rows:
        phase = re.match(r"(\d+)\. (.+?) — ", title)
        job = re.fullmatch(r"P(\d+) ([\w-]+)(?: after=([\w,-]+))? (.+)", title)
        if phase and (int(phase[1]), phase[2]) in [
            (i, p[0]) for i, p in enumerate(PHASES, 1)
        ]:
            if status.lower() != "x":
                phases.append((int(phase[1]), status, title))
        elif job:
            if job[2] in states or not 1 <= int(job[1]) <= len(PHASES):
                return "Проверь номер этапа и уникальность ID " + job[2], "plan"
            states[job[2]] = status.lower()
            if status.lower() != "x":
                jobs.append((int(job[1]), status, job[2], job[3], job[4]))
        elif status.lower() != "x":
            other.append((status, title))

    def action(status, title, fallback):
        if status == "~":
            return "Сверь результат и критерий приёмки — " + title, "director qa"
        return title, "" if "rs-" in title else fallback

    number = min((item[0] for item in phases + jobs), default=0)
    active = [j for j in jobs if j[0] == number]
    if active:
        waiting = []
        for _, status, key, deps, title in active:
            missing = (
                [d for d in deps.split(",") if states.get(d) != "x"] if deps else []
            )
            if not missing:
                return action(
                    status,
                    f"{PHASES[number - 1][0]} · {key} — {title}",
                    PHASES[number - 1][2],
                )
            waiting.append(key + " ждёт " + ", ".join(missing))
        return "Проверь зависимости — " + " / ".join(waiting), "triage plan"
    if other:
        return action(*other[0], "director plan")
    if phases:
        stage, status, title = min(phases)
        return action(
            status, title + "\nПроверка перехода — " + GATES[stage - 1], "director plan"
        )
    return PHASES[-1][1:]


def read_skills():
    skills = {}
    for line in (
        Path(__file__).with_name("skills.tsv").read_text(encoding="utf-8").splitlines()
    ):
        key, title, refs, links, rule, note, parents = line.split("\t")
        if key in skills:
            raise ValueError("Duplicate skill " + key)
        skills[key] = (title, refs, links, rule, note, parents)
    return skills


SKILLS = read_skills()


def topics():
    return {key: (note, parents) for key, (*_, note, parents) in SKILLS.items()}


def note_link(vault, note):
    from urllib.parse import quote

    return (
        "obsidian://open?vault=" + quote(vault.name) + "&file=" + quote(note, safe="")
    )


WORLD = [
    row.split("\t")
    for row in Path(__file__)
    .with_name("world.tsv")
    .read_text(encoding="utf-8")
    .splitlines()
]


def board(vault, table):
    """Render on demand so project state has only one writable source."""
    action, keys = current()
    print("# Robloxset · Рабочий маршрут\n")
    if Path("ROADMAP.md").is_file():
        print("**Дальше**", action, tags(keys))
        print()
    root = Path(__file__).resolve().parents[1]
    base = "" if Path.cwd() == root else root.as_uri() + "/"
    notes = topics()
    for i, (name, goal, keys) in enumerate(PHASES, 1):
        print(f"## {i}. {name}\n\n{goal}\n")
        print("**Проверка перехода**", GATES[i - 1])
        print()
        for key in keys.split():
            print(f"- [rs-{key}]({base}skills/rs-{key}/SKILL.md) · {table[key][0]}")
        print()
    import maps

    print("## Создание карт\n")
    print(maps.steps(), "\n")
    print(
        f"[Порядок работы]({base}skills/rs-world/SKILL.md) · Критерии оценки — `guide visual`\n"
    )
    for name, _, note, check in WORLD:
        print(f"- [{name}]({note_link(vault, note)}) — {check}")
    print()
    print("## Справочник Obsidian\n")
    for key, (note, _) in notes.items():
        print(
            f"- [rs-{key}]({base}skills/rs-{key}/SKILL.md) · [{Path(note).stem}]({note_link(vault, note)})"
        )


def hint(command, args=(), failed=False):
    if failed:
        if command == "place":
            return "Запиши исходный GLB и точную ошибку. Не заменяй меш примитивами.", "assets debug"
        if command in ("install", "init", "doctor", "update"):
            return "Исправь первый сбой настройки и повтори doctor.", "studio director"
        return "Разбери первую ошибку и повтори тот же сценарий.", "debug qa"
    if command in ("import", "place") and "--files" in args:
        return "Проверь владельца и журнал загрузок через receipt.", "assets"
    if command == "place" and "--export" in args and "--ids" not in args:
        return (
            "Выполни Luau в Studio и проверь исходный меш и цвета. Это временное превью, "
            "сохранение модели не подтверждено.",
            "studio assets",
        )
    if command in ("import", "place") and "--export" in args:
        return (
            "Передай подготовленный Luau в execute_luau и проверь результат в Studio.",
            "studio assets",
        )
    if command == "brief" and args:
        import brief

        selected = [args[i + 1] for i, x in enumerate(args[:-1]) if x == "--topic"]
        topics = brief.choose(" ".join(args), selected)
        if not topics:
            return "Выбери навыки по цели игрока и текущему проекту.", ""
        if topics == ["director"]:
            return current()
        if topics:
            return brief.WORK[topics[0]], " ".join(topics[:3])
    if command == "guide" and args:
        key = args[0].removeprefix("rs-")
        if key in SKILLS:
            _, _, links, rule, _, _ = SKILLS[key]
            return rule, links
    if command == "assets" and any(
        w in ("sky", "skies", "vfx", "animations", "materials") for w in args
    ):
        return (
            "Выбери ресурс через import и проверь результат на клиенте.",
            "assets feedback",
        )
    return HINTS[command] if command in HINTS else current()


def show(command, args=(), failed=False):
    action, skills = hint(command, args, failed)
    sys.stdout.flush()
    print("Дальше —", action, tags(skills), file=sys.stderr)


REQUIRED = {
    "world": ("art", "assets", "visual"),
    "procedural": ("world", "assets", "visual"),
    "ui": ("ux", "mobile", "visual"),
    "systems": ("network", "qa"),
    "shop": ("economy", "ui", "qa"),
}


def expand(keys):
    """Stable transitive closure, even when two skills require each other."""
    result = list(dict.fromkeys(keys))
    for key in result:
        for dep in REQUIRED.get(key, ()):
            if dep not in result:
                result.append(dep)
    return result
