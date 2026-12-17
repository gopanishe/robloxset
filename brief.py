"""Compose one local development brief from the bundled skill routes."""

import argparse
import re
import subprocess
import sys
import catalog

# Patterns select capabilities, not commands. The agent can override any inference.
TOPICS = {
    "debug": ("ошиб|баг|не работа|исправ|bug|debug|broken|error", "debugging symptoms"),
    "world": (
        "плейс|карт[ауые]|уров|локац|лес(?!т)|деревн|остров|лобби|сцен|мир(?![а-я])|паркур|world|map|forest|obby|island|lobby",
        "level design flow sightlines landmarks",
    ),
    "combat": (
        "(?<![а-я])бой|боев|урон|атак|оруж|меч|combat|sword|damage",
        "combat hit validation",
    ),
    "progression": (
        "квест|задани|прогресс|quest|progression",
        "quest progression rewards",
    ),
    "economy": (
        "магазин|покуп|продаж|валют|монет|награ|shop|currency|reward|coins",
        "server authoritative currency shop transactions",
    ),
    "systems": (
        "инвентар|механик|добыч|inventory|mechanic|mining",
        "Luau game systems",
    ),
    "data": ("сохран|данных|datastore|persist|save data", "DataStore session locking"),
    "ui": (
        "интерфейс|меню|экран|кноп|окно|\\bui\\b|hud|menu|button",
        "responsive UI mobile",
    ),
    "feedback": (
        "эффект|анимац|звук|vfx|animation|sound",
        "animation markers visual feedback",
    ),
    "performance": (
        "(?<![а-я])лаг|оптимиз|тормоз|fps|performance",
        "performance profiling",
    ),
}
# Each item links game design to implementation and an observable acceptance check.
WORK = {
    "debug": "Зафиксируй минимальный сценарий и первый сбой в Output. Измени один источник ошибки, повтори сценарий и соседний рабочий путь.",
    "world": "Разметь спавн, ориентир и путь к первой цели. Пройди маршрут персонажем до декора. Ставь модели по поверхности с уникальными слотами. С камеры игрока проверь силуэт, коллизии и видимость цели.",
    "systems": "Сначала проверь сервисы игры и готовые модули. Собери один цикл от ввода до видимого результата. Определи владельца состояния и очистку подписок после респавна.",
    "combat": "Раздели клиентский замах и серверное попадание. Привяжи звук и эффект к маркеру. Проверь промах, повтор и смерть цели.",
    "progression": "Опиши начало, условие выполнения и выдачу награды. Повторный вход или событие не должны выдавать награду дважды.",
    "economy": "Возьми цены из единого серверного каталога. Клиент передаёт ключ товара. Проверь покупку, нехватку средств, повторный запрос и соответствие UI фактическому балансу.",
    "network": "Сервер проверяет тип, диапазон, частоту и права до изменения состояния. Клиент показывает результат подтверждённого действия.",
    "data": "Используй действующий профиль. Не затирай данные при ошибке чтения. Проверь переподключение на тестовых данных.",
    "ui": "Переиспользуй стиль и компоненты игры. Сделай состояния ожидания, успеха и отказа. Проверь касания и повторное открытие на узком экране.",
    "feedback": "Привяжи анимацию, звук или эффект к конкретному игровому событию. Проверь прерывание и очистку при повторе.",
    "performance": "Сравни один маршрут до и после изменения при одинаковой нагрузке. Отдельно измеряй кадры, память и соединения.",
}
TAGS = {
    "pinetree": "лес(?!т)|сосн|деревь|forest|pine|trees?",
    "boulder": "скал|камн|валун|rock|boulder",
    "lantern": "фонар|lantern",
    "chest": "сундук|chest",
    "crate": "ящик|crate",
    "fence": "забор|fence",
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
MODULES = {
    "economy": ["Shop", "Currency", "Inventory"],
    "progression": ["Quests", "Rewards"],
    "data": ["PlayerData"],
    "systems": ["Inventory"],
}


def choose(task, explicit=()):
    topics = list(explicit or ()) or [
        k for k, (pattern, _) in TOPICS.items() if re.search(pattern, task.lower())
    ]
    if not topics:
        topics = ["systems"]
    if any(t in topics for t in ("combat", "economy", "progression")):
        topics.append("network")
    order = "debug world systems combat progression economy network data ui feedback performance".split()
    return [t for t in order if t in topics]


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


def main(args, root, kit, vault, routes):
    p = argparse.ArgumentParser(
        prog="robloxset brief",
        description="Локальный подбор инструкций, модулей, заметок и ресурсов",
    )
    p.add_argument("task", nargs="+")
    p.add_argument("--topic", action="append", choices=WORK)
    a = p.parse_args(args)
    task = " ".join(a.task)
    topics = choose(task, a.topic)
    print(" → ".join(topics + ["qa"]))
    for key in topics:
        print("-", WORK[key])
        print(
            "  Подробнее:",
            ", ".join(str(f.parent.relative_to(root)) for f in routes[key][1][:2]),
        )
    print("Проверка.", routes["qa"][3])
    modules = root / "skills/lihfolk/lihfolk-systems/src/Server"
    names = list(dict.fromkeys(n for key in topics for n in MODULES.get(key, ())))
    if (
        "systems" in topics
        and not re.search("инвентар|inventory|магазин|shop", task.lower())
        and "Inventory" in names
    ):
        names.remove("Inventory")
    if names:
        print(
            "Кандидаты для повторного использования:",
            modules,
            *(n + ".luau" for n in names if (modules / (n + ".luau")).exists()),
        )
    db = kit / "catalog.db"
    if db.exists():
        for cat, name, row in candidates(db, task):
            print(
                cat,
                name,
                row.get("dims_studs", ""),
                row.get("preview") or row.get("path") or "",
            )
    else:
        print("Каталог пока не установлен. Для ресурсов используй install.")
    search = vault / "_tools/vault.py"
    if search.exists():
        query = " ".join(TOPICS[k][1] for k in topics if k in TOPICS)
        print("Vault", vault, flush=True)
        subprocess.run([sys.executable, search, query or task, "--paths"])
    else:
        print("Для поиска по Vault используй install.")
