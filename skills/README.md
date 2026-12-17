# Robloxset · 31 навык

Все навыки используют один план игры, единые критерии проверки и формат следующего шага. В игре доступны через .agents/skills. Главный вход — [rs-director](rs-director/SKILL.md).

## От идеи до поддержки

1. **Исследование** — Определи аудиторию, жанр, отличие игры и один измеримый признак интереса. [rs-idea](rs-idea/SKILL.md), [rs-analytics](rs-analytics/SKILL.md)
2. **Концепция** — Опиши первые 30 секунд и цикл «действие → награда → новая цель» в коротком PRD. [rs-prd](rs-prd/SKILL.md), [rs-ux](rs-ux/SKILL.md)
3. **Прототип** — Собери и пройди один цикл в Studio на черновой геометрии. [rs-systems](rs-systems/SKILL.md), [rs-studio](rs-studio/SKILL.md)
4. **Вертикальный срез** — Доведи один маршрут от спавна до награды до целевого качества и проверь на телефоне. [rs-slice](rs-slice/SKILL.md), [rs-mobile](rs-mobile/SKILL.md)
5. **Производство** — Проверь ключевые механики, серверные правила и восстановление прогресса до расширения контента. [rs-plan](rs-plan/SKILL.md), [rs-systems](rs-systems/SKILL.md), [rs-data](rs-data/SKILL.md)
6. **Внутреннее тестирование** — Пройди регрессию, мобильный ввод, нагрузку, права и безопасность экономики. [rs-qa](rs-qa/SKILL.md), [rs-network](rs-network/SKILL.md), [rs-performance](rs-performance/SKILL.md)
7. **Закрытое тестирование** — Проверь события воронки, собери наблюдения тестеров и разбери причины выхода. [rs-analytics](rs-analytics/SKILL.md), [rs-triage](rs-triage/SKILL.md)
8. **Полировка и баланс** — Исправь главный провал в первом цикле и сравни результат с исходным замером. [rs-ux](rs-ux/SKILL.md), [rs-economy](rs-economy/SKILL.md), [rs-feedback](rs-feedback/SKILL.md)
9. **Подготовка и запуск** — Сверь страницу, правила, заметки версии и откат. Публикуй только по явной команде. [rs-policy](rs-policy/SKILL.md), [rs-release](rs-release/SKILL.md)
10. **Обновления** — Сопоставь результаты события с контрольной группой и выбери дату следующего обзора. [rs-live](rs-live/SKILL.md), [rs-analytics](rs-analytics/SKILL.md)
11. **Поддержка и рост** — Проведи очередной разбор ошибок, отзывов и метрик. Выбери одно улучшение. [rs-triage](rs-triage/SKILL.md), [rs-debug](rs-debug/SKILL.md), [rs-live](rs-live/SKILL.md)

## Навыки и переходы

- [rs-idea](rs-idea/SKILL.md) — Концепция, жанр и игровой цикл → rs-prd
- [rs-plan](rs-plan/SKILL.md) — PRD, приоритеты, задачи и этапы → rs-slice rs-architecture
- [rs-architecture](rs-architecture/SKILL.md) — Структура Luau, Rojo и рефакторинг → rs-systems rs-studio
- [rs-systems](rs-systems/SKILL.md) — Новая механика и готовые модули → rs-network rs-data rs-qa
- [rs-combat](rs-combat/SKILL.md) — Бой и урон → rs-network rs-feedback rs-qa
- [rs-progression](rs-progression/SKILL.md) — Квесты и прогресс → rs-economy rs-data
- [rs-social](rs-social/SKILL.md) — Группы и взаимодействия → rs-network rs-qa
- [rs-network](rs-network/SKILL.md) — RemoteEvent, валидация и аудит → rs-qa
- [rs-data](rs-data/SKILL.md) — DataStore, сохранения и миграции → rs-qa
- [rs-economy](rs-economy/SKILL.md) — Баланс магазина и валюты → rs-network rs-data
- [rs-payments](rs-payments/SKILL.md) — Покупки за Robux и чеки → rs-data rs-policy
- [rs-ux](rs-ux/SKILL.md) — Обучение, UX и доступность → rs-ui rs-mobile
- [rs-ui](rs-ui/SKILL.md) — Реализация экранов и Figma → rs-mobile rs-visual
- [rs-world](rs-world/SKILL.md) — Планировка уровня и окружение → rs-assets rs-visual rs-performance
- [rs-assets](rs-assets/SKILL.md) — Каталог и импорт ресурсов → rs-model rs-visual
- [rs-model](rs-model/SKILL.md) — Создание модели в Blender → rs-visual
- [rs-feedback](rs-feedback/SKILL.md) — Анимации, звук и эффекты → rs-performance
- [rs-visual](rs-visual/SKILL.md) — Оценка визуального качества → rs-mobile
- [rs-studio](rs-studio/SKILL.md) — Редактирование и запуск Studio → rs-qa
- [rs-qa](rs-qa/SKILL.md) — Сценарии и регрессия → rs-mobile
- [rs-mobile](rs-mobile/SKILL.md) — Сенсорный ввод и размеры экрана → rs-qa
- [rs-debug](rs-debug/SKILL.md) — Диагностика ошибок → rs-qa
- [rs-performance](rs-performance/SKILL.md) — FPS, память и сеть → rs-qa
- [rs-analytics](rs-analytics/SKILL.md) — Метрики, журналирование и админка → rs-policy
- [rs-live](rs-live/SKILL.md) — Удержание, события и сообщество → rs-analytics
- [rs-policy](rs-policy/SKILL.md) — Правила платформы → rs-release
- [rs-release](rs-release/SKILL.md) — Подготовка публикации и продвижение → rs-policy rs-qa
- [rs-director](rs-director/SKILL.md) — Управление разработкой Roblox и продолжение проекта → rs-idea rs-plan
- [rs-prd](rs-prd/SKILL.md) — Короткий PRD для Roblox-игры или новой функции → rs-slice
- [rs-slice](rs-slice/SKILL.md) — Разбиение PRD на независимо проверяемые игровые задачи → rs-triage
- [rs-triage](rs-triage/SKILL.md) — Приоритеты игровых задач, багов и отзывов тестеров → rs-plan rs-debug

В ROADMAP.md отметка [ ] означает незавершённый пункт, [~] — проверенный результат на приёмке, [x] — принятый этап. Завершение команды не меняет отметки.

Основа — [AshExplained](../references/ash/LICENSE) и [LihFolk Vault V2](../references/lihfolk/LICENSE.md), © LihFolk 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Оригинальные инструкции перенесены в references под именем source.md. Сценарии, названия и связи переписаны для Codex.
