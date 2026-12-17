# Общая библиотека навыков

Все 62 исходных навыка хранятся здесь вместе с их шаблонами и вспомогательными файлами. В Codex регистрируется только [roblox-director](../director.md). [Маршрутизатор](../ROUTER.md) и [таблица связей](../routes.txt) определяют, какие разделы использовать.

- [AshExplained](https://github.com/AshExplained/roblox-skills/tree/a3a7b940f0899d4a69c1a7df625996bdfc917388) · 40 навыков · [MIT](ash/LICENSE).
- [LihFolk Vault V2](https://github.com/lihfolk-cy/v2-vault/tree/666ae79627d888d11d96f8fd0c2925c35eb51c4f/skills) · 22 навыка · © LihFolk 2026 · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [условия](lihfolk/LICENSE.md). Скопирован каталог skills, интеграция Codex реализована отдельно. База Obsidian и игровые ассеты устанавливаются отдельно.

## Переходы между задачами

Выполни `python3 robloxset guide world assets visual` из корня пакета. Для каждого этапа команда выводит источники и связанные направления. Для всех исходников используй `python3 robloxset skills`. Фильтр по имени, например `python3 robloxset skills ui`, работает и без установленной библиотеки.

50 источников входят в основные маршруты. Остальные 12 доступны вручную. Для альтернативных рекомендаций выбирай только одну из двух методик.

| Резервный навык | Основной маршрут |
|---|---|
| roblox-datastore-persistence | data |
| roblox-debugging-bugfix | debug |
| roblox-game-development-lifecycle | plan |
| roblox-ui-implementation | ui |
| roblox-asset-pipeline | assets |
| roblox-performance-optimization | performance |
| lihfolk, setup-roblox-skills | Встроенная маршрутизация и install |
| handoff, zoom-out, council-method, write-a-skill | Дополнительные методики по явному запросу |

Не запускай установку Claude внутри игры. Внешние ссылки на VAULT разрешай относительно RobloxStudioKit/lih/LihFolk Vault V2. Для самой игры используй корень проекта, а для файлов навыка — каталог соответствующего SKILL.md.
