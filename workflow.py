"""One project roadmap and a shared next-action policy for CLI and Codex."""

from pathlib import Path
import re
import hashlib
import sys

PHASES = [
    (
        "Исследование",
        "Определи аудиторию, жанр, отличие игры и один измеримый признак интереса.",
        "idea analytics",
    ),
    (
        "Концепция",
        "Опиши первые 30 секунд и цикл «действие → награда → новая цель» в коротком PRD.",
        "prd ux",
    ),
    (
        "Прототип",
        "Собери и пройди один цикл в Studio на черновой геометрии.",
        "systems studio",
    ),
    (
        "Вертикальный срез",
        "Доведи один маршрут от спавна до награды до целевого качества и проверь на телефоне.",
        "slice mobile",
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
        "Проверь git diff --submodule и повтори ключевой игровой сценарий.",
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
    if path.is_file():
        tasks = re.findall(
            r"^\s*[-*] \[([ ~xX])\]\s+(.+)$", path.read_text(encoding="utf-8"), re.M
        )
        for status, title in tasks:
            if status.lower() == "x":
                continue
            if status == "~":
                return (
                    "Сверь с игроком результат и критерий приёмки — " + title,
                    "director qa",
                )
            return title, "" if "rs-" in title else "director plan"
        if tasks:
            return PHASES[-1][1:]
        return (
            "Сопоставь текущий план с результатами последнего теста и уточни ближайшую задачу.",
            "director plan",
        )
    return PHASES[0][1:]


def hint(command, args=(), failed=False):
    if failed:
        if command in ("install", "init", "doctor", "update"):
            return "Исправь первый сбой настройки и повтори doctor.", "studio director"
        return "Разбери первую ошибку и повтори тот же сценарий.", "debug qa"
    if command == "brief" and args:
        import brief

        selected = [args[i + 1] for i, x in enumerate(args[:-1]) if x == "--topic"]
        topics = brief.choose(" ".join(args), selected)
        if topics:
            return brief.WORK[topics[0]], " ".join(topics[:3])
    if command == "guide" and args:
        key = args[-1].removeprefix("rs-")
        for line in (
            Path(__file__)
            .with_name("routes.txt")
            .read_text(encoding="utf-8")
            .splitlines()
        ):
            name, title, _, links, rule = line.split("|")
            if key == name:
                return rule, links
    if command == "assets" and any(
        w in ("sky", "skies", "vfx", "animations", "materials") for w in args
    ):
        return (
            "Выбери ресурс через import и проверь результат на клиенте.",
            "assets feedback",
        )
    if command == "import" and "--upload" in args:
        return (
            "Сверь ссылки в свойствах объектов и проверь загрузку после сохранения.",
            "assets qa",
        )
    if command == "import" and "animation" in args:
        return "Проверь воспроизведение и маркеры на R15 в Playtest.", "feedback qa"
    if command in ("place", "import") and "--upload" in args:
        return (
            "Проверь доступность ссылок после сохранения и повторного открытия.",
            "assets qa",
        )
    if command in ("place", "import") and "--client" in args:
        return "Сверь вид и поведение в игре и проверь Output.", "visual qa"
    return HINTS[command] if command in HINTS else current()


def show(command, args=(), failed=False):
    action, skills = hint(command, args, failed)
    sys.stdout.flush()
    print("Дальше —", action, tags(skills), file=sys.stderr)


def digest(text):
    return hashlib.sha256(text.replace("\r\n", "\n").encode()).hexdigest()


def sync(module):
    base = Path(".agents/skills")
    for d in [Path(".agents"), base]:
        if d.is_symlink():
            raise SystemExit(f"Unsafe path {d}")
    for source in sorted((module / "skills").glob("rs-*/SKILL.md")):
        target = base / source.parent.name / "SKILL.md"
        if target.is_symlink() or target.parent.is_symlink():
            raise SystemExit(f"Unsafe path {target}")
        text = source.read_text(encoding="utf-8")
        text += "<!-- robloxset:" + digest(text) + " -->\n"
        if target.exists():
            old = target.read_text(encoding="utf-8")
            if old == text:
                continue
            body, _, marker = old.rpartition("<!-- robloxset:")
            if marker.strip() != digest(body) + " -->":
                print("Сохранён пользовательский навык", target, file=sys.stderr)
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    legacy = base / "roblox-director/SKILL.md"
    if (
        not legacy.parent.is_symlink()
        and not legacy.is_symlink()
        and legacy.is_file()
        and digest(legacy.read_text(encoding="utf-8"))
        == "88aff8afa70e1d177ad91e581f53602b19e92d915104323f4d0edce7201d86c7"
    ):
        backup = legacy.with_name("director.legacy.md")
        if not backup.exists():
            legacy.rename(backup)
    plan = Path("ROADMAP.md")
    if not plan.exists() and not plan.is_symlink():
        plan.write_text(roadmap(), encoding="utf-8")
