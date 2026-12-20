"""One Obsidian workspace. Never checkout upstream over a working vault."""

import hashlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
import workflow

NAME = "LihFolk Vault V2"
HOME = "Robloxset"


def safe(path):
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError(f"Ссылка в пути {path}")
    return path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    safe(path).parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, path)


def load(path):
    return json.loads(safe(path).read_bytes()) if path.exists() else {}


def save(path, obj):
    write(path, json.dumps(obj, ensure_ascii=False, indent=2).encode())


def archive(repo, rev):
    raw = subprocess.check_output(
        ["git", "-C", repo, "archive", "--format=zip", rev, "--", NAME + "/"]
    )
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for item in z.infolist():
            if item.is_dir():
                continue
            rel = Path(item.filename).relative_to(NAME)
            if (
                ".." in rel.parts
                or rel.parts[0].lower() == HOME.lower()
                or (item.external_attr >> 16) & 0o170000 == 0o120000
            ):
                raise ValueError(f"Зарезервированный путь {rel}")
            yield rel, z.read(item)


def merge(vault, state, entries, old, initial=False):
    hashes = {}
    conflicts = []
    for rel, data in entries:
        path = safe(vault / rel)
        key = rel.as_posix()
        hashes[key] = digest(data)
        current = digest(path.read_bytes()) if path.is_file() else None
        if current == hashes[key] or (current is None and key in old):
            continue
        if current is None or (
            not initial and current == old.get(key) and rel.parts[0] != ".obsidian"
        ):
            write(path, data)
        elif hashes[key] != old.get(key):
            write(state / "incoming" / hashes[key][:16] / rel, data)
            conflicts.append(key)
    return hashes, conflicts


def update(kit, rev, repo_url):
    repo = kit / "lih"
    vault = repo / NAME
    state = kit / "robloxset-state"
    manifest = state / "upstream.json"
    previous = load(manifest)
    if previous.get("revision") == rev:
        if not (vault / "_tools/vault.py").is_file():
            raise ValueError("Отсутствует рабочий Vault, проверь резервные копии")
        return
    if not (repo / ".git").is_dir():
        if repo.exists() and any(repo.iterdir()):
            raise ValueError(f"Неизвестная папка {repo}")
        subprocess.run(["git", "init", "-q", repo], check=True)
    if subprocess.call(
        ["git", "-C", repo, "cat-file", "-e", rev + "^{commit}"],
        stderr=subprocess.DEVNULL,
    ):
        subprocess.run(
            ["git", "-C", repo, "fetch", "--depth=1", repo_url, rev], check=True
        )
    if vault.exists():
        target = kit / "robloxset-backups"
        target.mkdir(exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix="before-update-", dir=target))
        shutil.copytree(safe(vault), backup / NAME, symlinks=True)
        if previous:
            save(backup / "upstream.json", previous)
        print("Копия до обновления", backup)
    hashes, conflicts = merge(
        vault, state, archive(repo, rev), previous.get("files", {}), not previous
    )
    save(manifest, dict(revision=rev, files=hashes, conflicts=conflicts))
    if conflicts:
        print(
            "Сохранены локальные версии. Оригиналы",
            state / "incoming",
            *conflicts,
            sep="\n",
        )


def sources(kit, rev, install=False):
    """Reuse the pinned checkout or extract only skills from the existing git objects."""
    repo = kit / "lih"
    if (repo / "skills").is_dir() and (repo / ".git").is_dir():
        git = ["git", "-C", str(repo)]
        head = subprocess.run(
            [*git, "rev-parse", "--verify", "-q", "HEAD"],
            capture_output=True,
            text=True,
        )
        if head.stdout.strip() == rev and not subprocess.call(
            [*git, "diff", "--quiet", rev, "--", "skills"]
        ):
            return repo / "skills"
    dest = kit / "robloxset-state" / "sources" / rev
    if install and not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        raw = subprocess.check_output(
            ["git", "-C", repo, "archive", "--format=zip", rev, "--", "skills/"]
        )
        with (
            tempfile.TemporaryDirectory(dir=dest.parent) as tmp,
            zipfile.ZipFile(io.BytesIO(raw)) as z,
        ):
            z.extractall(tmp)
            (Path(tmp) / "skills").rename(dest)
    return dest


def portal(vault, root):
    base = vault / HOME
    state = vault.parents[1] / "robloxset-state"
    index = state / "portal.json"
    old = load(index)
    entries = []

    def add(name, text):
        entries.append((Path(name), text.encode()))

    lines = [
        "# Robloxset",
        "[[000 Home|Справочник LihFolk]] · [[Robloxset/Пайплайн|Разработка]] · [[Robloxset/Навыки/Индекс|Навыки]]",
        "## Работа с игрой",
        "Открой docs/roblox/Project Hub.md и ROADMAP.md в папке игры. Все записи о проекте хранятся там. Для карты открой World Design и этапы зоны.",
        "## Материалы",
        "[[Robloxset/Библиотека|Ресурсы]] · [[Robloxset/Шаблоны/Решение|Шаблон решения]] · [[Robloxset/Архив/Индекс|Архив]]",
    ]
    add("Старт.md", "\n\n".join(lines))
    import maps

    add(
        "Пайплайн.md",
        "# Примеры этапов разработки. Выбери подходящие для проекта\n\n"
        + "\n\n".join(
            f"## {i}. {name}\n\n{goal}\n\n{workflow.GATES[i - 1]}\n\n"
            + " · ".join(f"[[Robloxset/Навыки/rs-{k}]]" for k in keys.split())
            for i, (name, goal, keys) in enumerate(workflow.PHASES, 1)
        )
        + "\n\n## Интерфейс и игровые сигналы\n\n[[Robloxset/Навыки/rs-figma|Макет]] → [[Robloxset/Навыки/rs-ui|Интерфейс]]\n\n[[Robloxset/Навыки/rs-animation|Движение]] · [[Robloxset/Навыки/rs-vfx|Эффекты]] · [[Robloxset/Навыки/rs-sfx|Звук]] → [[Robloxset/Навыки/rs-feedback|Синхронизация]]"
        + "\n\n## Создание карты\n\n"
        + maps.steps()
        + "\n\n"
        + "\n".join(
            f"- [[{Path(note).with_suffix('').as_posix()}|{title}]] — {check}"
            for title, _, note, check in workflow.WORLD
        ),
    )
    skills = ["# Навыки"]
    for key, (note, _) in workflow.topics().items():
        name = "rs-" + key
        text = (
            (root / "skills" / name / "SKILL.md")
            .read_text(encoding="utf-8")
            .split("---", 2)[-1]
            .strip()
        )
        links = " · ".join(
            f"[[Robloxset/Навыки/rs-{k}]]" for k in workflow.SKILLS[key][2].split()
        )
        add(
            "Навыки/" + name + ".md",
            text
            + f"\n\n[[{Path(note).with_suffix('').as_posix()}|Материалы LihFolk]] · [[Robloxset/Старт]]\n\n{links}",
        )
        skills.append(
            f"- [[Robloxset/Навыки/{name}|{name}]] · {text.splitlines()[0].strip('# ')}"
        )
    add("Навыки/Индекс.md", "\n".join(skills))
    add(
        "Библиотека.md",
        "# Ресурсы\n\nОткрой каталог командой robloxset gallery. Модели и текстуры остаются в RobloxStudioKit/assets.\n\n[[Robloxset/Навыки/rs-assets]] · [[Robloxset/Навыки/rs-procedural]]",
    )
    hashes, conflicts = merge(base, state / "portal", entries, old)
    if hashes != old:
        save(index, hashes)
    if conflicts:
        print("Сохранены правки портала", *conflicts)
    for name, body in [
        ("Архив/Индекс", "# Архив"),
        (
            "Шаблоны/Решение",
            "# Решение\n\n## Задача\n\n## Выбор\n\n## Проверка\n\n## Откат",
        ),
    ]:
        p = safe(base / (name + ".md"))
        if not p.exists():
            write(p, (body + "\n").encode())


def broken_links(root):
    import re
    from urllib.parse import unquote

    for note in (root / "docs/roblox").rglob("*.md"):
        text = note.read_text(encoding="utf-8")
        for ref in re.findall(r"\]\(([^)]+)\)", text):
            path = unquote(ref.split("#")[0])
            if path and ":" not in path and not (note.parent / path).exists():
                yield f"{note} → {path}"
