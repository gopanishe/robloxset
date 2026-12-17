# Robloxset

Инструменты для разработки Roblox-игр с Codex. Подключи проект через Git submodule, открой игру в Studio и попроси агента собрать сцену или проверить механику. Код игры остаётся в её репозитории. Общие инструменты, справочники и 1079 ресурсов скачиваются один раз на компьютер.

[Установка](#start) · [Первая сцена](#scene) · [Команды](#commands) · [Обновление](#update) · [Решение проблем](#help)

## Как работать с агентом

Один раз подключи пакет по инструкции ниже. Затем открой папку игры в Codex и опиши результат обычными словами. Не нужно перечислять навыки или выбирать их вручную.

> Сделай лесной плейс с камнями и сундуком. Игрок должен увидеть сундук со спавна и получить награду только один раз.

Агент начинает с проекта, объединяет планировку уровня, подбор моделей, серверную выдачу награды и проверку повторного открытия. Он читает только подходящие заметки из Obsidian Vault. Для локальной работы достаточно Studio и Rojo. Публикация игры и Open Cloud не нужны.

Посмотреть подбор самостоятельно можно через `python3 tools/robloxset/robloxset brief "Лесной плейс с камнями и сундуком"`. Это локальная подсказка, сама команда не меняет сцену. Подбор основан на ключевых словах, возможные темы перечислены в `brief --help`. Для точного выбора можно повторить `--topic world --topic economy`.

<a id="start"></a>
## Первый запуск

Нужны **Python 3.11+**, современный **Git с поддержкой SHA-256**, **curl** и доступ к приватному репозиторию. Для работы со сценой установи [Roblox Studio](https://create.roblox.com/) и войди в аккаунт. Для автоматической регистрации Studio в Codex нужна команда `codex` в PATH.

Открой терминал в папке, где хочешь хранить проекты. Команды создадут две соседние папки — `robloxset` и `MyGame`. Замени MyGame названием игры.

**Windows · PowerShell**
```powershell
git clone https://github.com/gopanishe/robloxset.git
py -3 robloxset/robloxset init MyGame
cd MyGame
py -3 tools/robloxset/robloxset doctor
```

**macOS или Linux · Terminal**
```bash
git clone https://github.com/gopanishe/robloxset.git
python3 robloxset/robloxset init MyGame
cd MyGame
python3 tools/robloxset/robloxset doctor
```

Для следующей игры достаточно одной команды из родительской папки — `python3 robloxset/robloxset init AnotherGame`. В Windows замени `python3` на `py -3` во всех примерах.

| Платформа | Что доступно |
|---|---|
| Windows x64 | CLI, Studio, Rojo и MCP. На Windows ARM выбираются x64-сборки под эмуляцию |
| macOS Intel и Apple Silicon | CLI, Studio, Rojo и MCP |
| Linux x86-64 | CLI, сборка, поиск, галерея, сервер Rojo. Для импорта нужен локальный Studio MCP |

Полный цикл проверен на macOS Apple Silicon. Для остальных целевых сборок проверены архивы инструментов и SHA-256. Нативные тесты на Windows, Intel Mac и Linux пока не проводились.

### Что произойдёт при установке

1. Все [62 навыка](skills/README.md) уже в репозитории. Установщик скачает базу Obsidian LihFolk, Rojo, StyLua, Selene, Luau LSP, определения Roblox и модуль PyPNG. Отдельно устанавливать пакеты через pip не нужно.
2. Загрузит архив LihFolk v2.5.0 размером 1,4 ГБ, проверит SHA-256 и создаст локальный индекс SQLite. Оставь около 4 ГБ свободного места. Общая папка — `RobloxStudioKit` в домашнем каталоге. Для другого диска заранее задай `ROBLOXSET_HOME` и используй его во всех сессиях.
3. При наличии Studio и Codex CLI зарегистрирует MCP и поставит плагин Rojo, если они отсутствуют. Можно пропустить настройку флагом `--no-studio`. Флаг `--lite` откладывает загрузку ассетов до первой команды каталога или импорта.
4. Создаст или подключит репозиторий игры, добавит `tools/robloxset`, инструкции в `AGENTS.md`, навык `roblox-director` и память `docs/roblox/CURRENT_STATE.md`. В пустой игре создаст карту Rojo и `src/client`, `src/server`, `src/shared`. Существующие карты не мигрируют автоматически.

Проверь `git status` в папке игры и добавь нужные изменения в коммит вместе с .gitmodules и подмодулем. Установщик сам игру не публикует.

<a id="scene"></a>
## Первая сцена

1. Открой папку **MyGame** в новой сессии Codex. Открой пустую тестовую игру в Studio. Если плагин не появился сразу после установки, перезапусти Studio.
2. Для синхронизации кода запусти из папки игры `python3 tools/robloxset/robloxset serve`. В плагине Rojo подключись к `localhost:34872`. Проверь предлагаемые изменения перед применением. Оставь сервер работающим.
3. Для импорта через MCP достаточно открытой Studio. Используй второе окно терминала или попроси Codex выполнить задачу.

> Подбери сосну и валун из локальной библиотеки. Расставь их по краям площадки, добавь дневное небо и ледяной эффект. Проверь результат в Studio и повтори превью на клиенте в Playtest. Ничего не загружай в облако.

### Попробовать вручную

В режиме Edit выполни команды из корня игры. При одной сессии Studio выбирается автоматически. Если окон несколько, добавь `--studio MyGame.rbxl` или ID сессии к каждой команде.

```bash
python3 tools/robloxset/robloxset assets models tree
python3 tools/robloxset/robloxset place pinetree --slot pine --at -4 0 1 --yaw 45
python3 tools/robloxset/robloxset place boulder --slot rock --at 3 0 0 --budget 400
python3 tools/robloxset/robloxset import material bark_cedar_003 --at 0 0 6
python3 tools/robloxset/robloxset import sky clear_day_azure_000
python3 tools/robloxset/robloxset import animation SwordHeavy
python3 tools/robloxset/robloxset import vfx IceBall --at 0 3 6
```

Запусти Playtest и проверь анимацию на локальном персонаже.

```bash
python3 tools/robloxset/robloxset import animation SwordHeavy --client --play
```

**Локальные превью временные.** EditableImage и EditableMesh не переносятся автоматически из редактора на игровой клиент. Для проверки в Playtest повтори нужные команды с `--client`. После Stop изменения клиента исчезают. Объекты Studio не записываются обратно в Rojo. Не публикуй превью как готовые ресурсы.

| Категория | Результат |
|---|---|
| 815 моделей | GLB с цветами вершин, без коллизий в превью. Координаты задают центр основания. Из подходящих моделей выбирается лучшая по рейтингу с учётом бюджета треугольников |
| 204 материала | MaterialVariant и образец 6×1×6. Используются Color, Normal, Metalness и Roughness. Emissive не применяется |
| 48 вариантов неба | Sky с шестью гранями, ориентацией и параметрами небесных тел. Чужой Sky сохраняется, импорт останавливается. Остальные настройки Lighting не меняются |
| 9 анимаций | KeyframeSequence в ReplicatedStorage с позами, маркерами, приоритетом и локальным ID. Для воспроизведения нужен совместимый R15 |
| 3 VFX | IceBall, CrescentDouble и SlashSweep. Эмиттеры собраны robloxset из текстур пакета, их внешний вид может отличаться от видеопревью автора |

Поиск принимает английские теги или точное имя. Повторный запуск с тем же `--slot` заменяет свой образец. Для нескольких копий используй разные слоты. У изображений размер превью по умолчанию 128×128, варианты `--size 64` и `--size 256`. Для материалов и эффектов `--at X Y Z` задаёт центр в studs.

<a id="commands"></a>
## Команды

После `python3 tools/robloxset/robloxset` добавь одну из команд.

| Команда | Для чего |
|---|---|
| `doctor` | Проверить файлы, инструменты, ссылки и регистрацию MCP. Проверка не открывает Studio |
| `brief "описание задачи"` | Объединённые шаги, модули, заметки и ресурсы |
| `skills` или `skills ui` | Все исходники или поиск по имени, включая резервные |
| `guide` или `guide world assets visual` | Показать 27 направлений или нужные связи между ними |
| `vault "DataStore session locking"` | Найти рекомендации в Obsidian Vault |
| `gallery` | Создать gallery.html в общей папке и вывести путь |
| `assets wood` | Найти до 10 ресурсов |
| `place --help` или `import --help` | Показать параметры размещения |
| `check` | Проверить стандартный src через Luau LSP, StyLua, Selene и собрать временный place через Rojo |
| `serve` | Запустить Rojo, остановка через Ctrl+C |
| `install` | Загрузить зависимости на новой машине |
| `update` | Обновить версию подмодуля и зависимости текущей игры |

<a id="update"></a>
## Перенос и обновление

Чтобы открыть существующую игру на другой машине, клонируй её с `git clone --recurse-submodules URL_ИГРЫ`. Из корня игры запусти `python3 tools/robloxset/robloxset install`. В том числе потребуется доступ к этому приватному репозиторию.

Для обновления выполни `python3 tools/robloxset/robloxset update`, проверь `git diff --submodule` и тесты. После проверки закоммить новую ссылку на tools/robloxset в игре. Остальные проекты сохранят прежнюю версию. Для проверки самого robloxset из его исходной папки запусти `python3 -B -m unittest`, а при наличии Bash — `./smoke.sh`.

<a id="help"></a>
## Если что-то пошло не так

- **Git не видит репозиторий.** Проверь приглашение и вход в GitHub. При использовании GitHub CLI выполни `gh auth login` и `gh auth setup-git`. Не добавляй токены в URL.
- **Несовместимый формат Git.** Для новой игры init определяет формат по источнику. У существующей игры и подмодуля он должен совпадать. Проверь `git rev-parse --show-object-format`. Сохрани историю и создай отдельный совместимый проект перед переносом исходников.
- **Studio не найдена.** Открой игру и проверь [настройку MCP](https://create.roblox.com/docs/studio/mcp). На Windows используется %LOCALAPPDATA%/Roblox/mcp.bat, на Mac — StudioMCP из приложения. Для нестандартной установки задай ROBLOXSET_MCP полным путём к запускателю.
- **Нехватка памяти изображений.** Закрой лишние превью и попробуй `--size 64`.
- **Своя версия пакета в общей папке.** Укажи новый ROBLOXSET_HOME. Установщик не перезаписывает неизвестные каталоги.

## Источники и права

[Внешние навыки AshExplained](https://github.com/AshExplained/roblox-skills) (MIT), [LihFolk Vault V2](https://github.com/lihfolk-cy/v2-vault/tree/v2.5.0) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) для базы), [PyPNG](https://pypi.org/project/pypng/). [Отдельная лицензия ассетов](https://github.com/lihfolk-cy/v2-vault/blob/v2.5.0/LICENSE.md) допускает использование в собственных играх и приватную загрузку для них. Не распространяй набор. Установщик получает файлы от авторов, в Git их добавлять не нужно.

<details>
<summary>Дополнительно — постоянные ассеты и Open Cloud</summary>

### Как сохранить ресурсы после закрытия Studio

Режим постоянной загрузки экспериментальный. Он требует опубликованной тестовой игры, прав владельца, разрешений Studio MCP `asset:read` и `asset:write` и одобренных каталогов с исходниками. Укажи каталог нужной категории в настройках загрузки Studio. Используй только собственные ресурсы или материалы с подходящей лицензией. Не включай распространение.

**Эти команды создают постоянные ресурсы в Roblox.** Используй их только для нужных объектов. Подставь ID сессии из list_roblox_studios вместо STUDIO_ID и действительный ID владельца вместо USER_ID. Для группы замени userId:USER_ID на groupId:GROUP_ID. Нужен режим Edit.

```bash
python3 tools/robloxset/robloxset place PineTree_03 --slot pine --at -4 0 1 --studio STUDIO_ID --upload userId:USER_ID
python3 tools/robloxset/robloxset import material bark_cedar_003 --studio STUDIO_ID --upload userId:USER_ID
python3 tools/robloxset/robloxset import sky clear_day_azure_000 --studio STUDIO_ID --upload userId:USER_ID
python3 tools/robloxset/robloxset import animation SwordHeavy --studio STUDIO_ID --upload userId:USER_ID
python3 tools/robloxset/robloxset import vfx IceBall --studio STUDIO_ID --upload userId:USER_ID
```

[Roblox Assets API](https://create.roblox.com/docs/cloud/guides/usage-assets) выдаёт ID загруженным файлам. Составные ресурсы собираются в Studio.

| Ресурс | Что записывается |
|---|---|
| Модель | Один Model ID в AssetId, модель в Workspace |
| Материал | Четыре Image ID для PBR-карт MaterialVariant |
| Небо | Шесть Image ID для граней Sky |
| Анимация | Один Animation ID в Animation.AnimationId, объект в ReplicatedStorage |
| VFX | Два или три Image ID в текстурах эмиттеров в зависимости от эффекта |

У четырёх последних категорий атрибут AssetIds хранит соответствие названий и ID. После вставки проверь сцену и **сохрани её в Studio**. Можно добавить `--save` к команде загрузки для сохранения всего текущего place, включая другие изменения. Сохранение не заменяет публикацию версии игры. После повторного открытия проверь URI и отображение контента на клиенте.

Файл imports.db в общей папке хранит состояние операции по владельцу и SHA-256 исходника. Если модерация ещё идёт, повтори команду позже. Одобренные файлы используются повторно. При неопределённом ответе проверь Creator Dashboard до следующей попытки. Частичная загрузка может оставить активные ресурсы даже при ошибке сборки сцены. Превью не заменит постоянный объект в том же слоте.

Проверка выполнена без реальных загрузок. В отдельном локальном place после повторного открытия сверены 14 ссылок с тестовыми ID. Доставка файлов, модерация и права реальных ID требуют отдельной облачной проверки.

</details>
