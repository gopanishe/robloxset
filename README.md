# Robloxset Lite

**Открой папку игры в Codex, Claude Code, OpenCode или Antigravity и вставь промпт.** Замени путь на расположение скачанной сборки.

> Установи Robloxset Lite из ~/Documents/robloxset-lite. Прочитай INSTALL.md и помоги выбрать компоненты. Используй мой текущий CLI.

Или сразу укажи, что нужно.

> Установи Robloxset Lite из ~/Documents/robloxset-lite по INSTALL.md глобально для Claude Code и Codex. Только навыки и Vault.

| Комплект | Что получишь |
| --- | --- |
| Minimal | LihFolk Skills + Ash |
| Standard | Minimal + LihFolk Vault для Obsidian |
| Full | Standard + оба Blender-пакета и пять категорий ассетов |
| Custom | Любое сочетание компонентов |

Во всех вариантах подключаются два навыка — для разработки и управления комплектом. Пайплайн выбирает профильные навыки из библиотек. Свои пакеты добавляй в `.agents/skills/<имя>/SKILL.md` внутри установленного комплекта.

| CLI | Правила проекта | Навыки проекта | Личные правила и навыки |
| --- | --- | --- | --- |
| Codex | AGENTS.md | .agents/skills | ~/.codex/AGENTS.md и ~/.agents/skills |
| Claude Code | CLAUDE.md | .claude/skills | ~/.claude/CLAUDE.md и ~/.claude/skills |
| OpenCode | AGENTS.md | .opencode/skills | ~/.config/opencode/AGENTS.md и ~/.config/opencode/skills |
| Antigravity | GEMINI.md | .agents/skills | ~/.gemini/GEMINI.md и ~/.gemini/config/skills |

## Из терминала

Python 3.10+. Для сетевой загрузки используется системный curl, при его отсутствии — urllib. В папке сборки выполни предварительный просмотр. Добавь `--apply` для записи.

```sh
python3 install.py --project "../MyGame" --agent claude --preset standard
python3 install.py --global --agent all --preset minimal --apply
python3 install.py --project "../MyGame" --agent claude --add map models --apply
```

[Выбор пакетов и пути](INSTALL.md) · [Шаблон игры](ROADMAP.md) · [Пайплайн](.agents/skills/roblox-pipeline/SKILL.md)

Пакеты библиотек и Blender копируются из этой сборки. Ассеты извлекаются из локального архива или загружаются по категориям из [релиза LihFolk](https://github.com/lihfolk-cy/v2-vault/releases/tag/v2.5.0). Храни Assets локально согласно лицензии. Путь комплекта в инструкциях абсолютный. После переноса повтори подключение. При установке в проект учитывай локальные файлы перед коммитом.
