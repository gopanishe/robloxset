# Robloxset Lite

**Открой папку игры в Codex, Claude Code, OpenCode или Antigravity и вставь промпт.** Замени путь на расположение скачанной сборки.

> Установи https://github.com/gopanishe/robloxset в текущую игру. Скачай исходники во временную папку ОС. Прочитай INSTALL.md и помоги выбрать компоненты. Используй мой текущий CLI.

Или сразу укажи, что нужно.

> Установи https://github.com/gopanishe/robloxset по INSTALL.md в текущую игру для Claude Code и Codex. Только навыки и Vault.

| Комплект | Что получишь |
| --- | --- |
| Minimal | LihFolk Skills + Ash |
| Standard | Minimal + LihFolk Vault для Obsidian |
| Full | Standard + оба Blender-пакета и пять категорий ассетов |
| Custom | Любое сочетание компонентов |

## Что хранится в игре

По умолчанию установщик берёт текущую папку игры и Minimal. В игре остаются ROADMAP.md, правила CLI, roblox-pipeline, roblox-setup и все выбранные навыки с рабочими скриптами. Добавляй свои папки с SKILL.md рядом с ними. Существующие локальные правки сохраняются.

При выборе Vault установщик сам копирует его из сборки в `LihFolk Vault V2/` в корне игры.

В общей папке `~/Robloxset` каждая игра использует одни и те же ресурсы выбранных пакетов.

- `Assets/` — модели, материалы, небо, анимации и VFX.
- `Blender/<имя-навыка>/` — полные пакеты с примерами и справочными материалами. В игру попадают только инструкции, скрипты и небольшие рабочие файлы.

Путь общей папки можно изменить через `--dest`. В сессии с доступом только к игре можно указать `--dest "<игра>/.robloxset/resources"`. Установка только навыков обходится без записи общих ресурсов. Уже существующий LihFolk Vault подключается через `--vault-path "<путь к Vault>"`. После переноса игры запусти установщик с теми же пакетами на новом компьютере. Для старых проектов повтори установку с нужным набором. Старая папка `.robloxset` сохраняется, перенеси личные правки Vault отдельно.

| CLI | Правила проекта | Навыки проекта | Личные правила и навыки |
| --- | --- | --- | --- |
| Codex | AGENTS.md | .agents/skills | ~/.codex/AGENTS.md и ~/.agents/skills |
| Claude Code | CLAUDE.md | .claude/skills | ~/.claude/CLAUDE.md и ~/.claude/skills |
| OpenCode | AGENTS.md | .opencode/skills | ~/.config/opencode/AGENTS.md и ~/.config/opencode/skills |
| Antigravity | GEMINI.md | .agents/skills | ~/.gemini/GEMINI.md и ~/.gemini/config/skills |

## Из терминала

Python 3.10+. Для сетевой загрузки используется системный curl, при его отсутствии — urllib. Из папки игры можно вызвать `python3 ~/Documents/robloxset-lite/install.py --agent codex`. Ниже примеры запуска из папки сборки с явным выбором игры. Добавь `--apply` для записи.

```sh
python3 install.py --project "../MyGame" --agent claude --preset standard
python3 install.py --global --agent all --preset minimal --apply
python3 install.py --project "../MyGame" --agent claude --add map models --apply
```

[Выбор пакетов и пути](INSTALL.md) · [Шаблон игры](ROADMAP.md) · [Пайплайн](.agents/skills/roblox-pipeline/SKILL.md)

Пакеты библиотек и Blender копируются из этой сборки. Ассеты извлекаются из локального архива или загружаются по категориям из [релиза LihFolk](https://github.com/lihfolk-cy/v2-vault/releases/tag/v2.5.0). Храни Assets локально согласно лицензии. Глобальная установка навыков доступна по явному флагу --global.
