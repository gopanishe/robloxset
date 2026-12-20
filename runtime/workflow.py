"""Project state and optional reference material for agents."""

import re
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

def tags(keys):
    return " ".join("rs-" + k.removeprefix("rs-") for k in keys.split())


def roadmap():
    return ("# План разработки\n\n[ ] предстоит · [~] проверено, ждёт решения · [x] принято\n\n"
            "Добавь свои задачи строками `- [ ] Название`. Для зависимостей используй "
            "`- [ ] P1 hud after=ore Баланс`. Примеры этапов доступны в robloxset board.\n")


def current(path=Path("ROADMAP.md")):
    if not path.is_file():
        return "Нет ROADMAP.md"
    rows = re.findall(r"^[ \t]*[-*] \[([ ~xX])\][ \t]+(.+)$", path.read_text(encoding="utf-8"), re.M)
    states, tasks = {}, []
    for status, title in rows:
        job = re.fullmatch(r"P(\d+) ([\w-]+)(?: after=([\w,-]+))? (.+)", title)
        if job:
            if job[2] in states or int(job[1]) < 1:
                raise ValueError("Invalid phase or duplicate ID " + job[2])
            states[job[2]] = status.lower()
        if status.lower() != "x":
            tasks.append((status, title, job[3] if job else None))
    lines = []
    for status, title, deps in tasks:
        waiting = [d for d in deps.split(",") if states.get(d) != "x"] if deps else []
        state = "ждёт " + ", ".join(waiting) if waiting else (
            "ожидает приёмки" if status == "~" else "открыто")
        lines.append(f"- {title} · {state}")
    return "\n".join(lines) or "Нет открытых задач"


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


def pack_name(key):
    refs = SKILLS[key][1]
    return refs[1:] if refs.startswith("~") else None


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
    print("# Robloxset · Справочные этапы и навыки\n")
    if Path("ROADMAP.md").is_file():
        print(current())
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
    print(maps.steps() + "\n")
    print(
        f"[Порядок работы]({base}skills/rs-world/SKILL.md) · Пример рубрики — `guide visual`\n"
    )
    for name, _, note, check in WORLD:
        print(f"- [{name}]({note_link(vault, note)}) — {check}")
    print()
    print("## Справочник Obsidian\n")
    for key, (note, _) in notes.items():
        print(
            f"- [rs-{key}]({base}skills/rs-{key}/SKILL.md) · [{Path(note).stem}]({note_link(vault, note)})"
        )
