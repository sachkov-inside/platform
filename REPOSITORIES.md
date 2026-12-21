# Репозитории sachkov.dev

Карта определяет текущих владельцев кода, документов, задач и выпуска sachkov.dev, а также исторические источники.
Согласованный переезд завершён в [platform#957](https://github.com/sachkov-inside/platform/issues/957)
по [workspace#253](https://github.com/sachkov-inside/workspace/issues/253).
Решение и границы перехода записаны в [ADR 0031](docs/adr/0031-inside-product-monorepo.md).

| Репозиторий | Текущая роль | Состояние |
|---|---|---|
| [platform](https://github.com/sachkov-inside/platform) | Код Platform, приложение Telegram в `apps/telegram`, общие документы, словарь, контракты, процесс, CI и текущие задачи sachkov.dev | Независимые Telegram workflows обслуживают production; выпуск и откат подтверждены в #960 |
| [inside-telegram](https://github.com/sachkov-inside/inside-telegram) | Исторический код, закрытые задачи и неизменяемые legacy Releases `v1`–`v5` | Архивирован; README направляет в platform, пять открытых задач перенесены; #961 завершён |
| [workspace](https://github.com/sachkov-inside/workspace) | Исторический источник документов и решений для проверки происхождения и отката | Архивирован; актуальная работа в platform; архивация завершена в #962 |
| [course-studio](https://github.com/KirillSachkov/course-studio) | Оригиналы курса, уроков, заданий и иллюстраций, экспорт в Platform | Прежнее имя репозитория: `KirillSachkov/content-studio` |
| [engineering-content](https://github.com/sachkov-inside/engineering-content) | Исторический источник материалов, редакционных правил и решений до переноса в Studio | Сохраняет исходники, задачи и историю выпусков |
| [workshop-cases](https://github.com/sachkov-inside/workshop-cases) | Исторические Tracks, Laboratories, CaseSpec и авторские решения | Мастерская отменена ADR 0033; репозиторий не входит в runtime Platform |
| [ai-engineering](https://github.com/sachkov-inside/ai-engineering) | Архивированное направление курса | Не возобновляется этим переездом |
| [inside-landing](https://github.com/sachkov-inside/inside-landing) | Исторический landing, deprecated с 2026-09-15 | Этот этап его не меняет |

## Локальное устройство

Текущее размещение продолжает схему каталогов из решения от 2026-10-16
([#1520](https://github.com/sachkov-inside/platform/issues/1520)):

```text
~/Work/
├── Products/
│   └── inside-platform/       # Platform, включая apps/telegram
└── Materials/                # общий Obsidian vault
    └── course-studio/        # оригиналы курса
```

Platform по умолчанию читает оригиналы из `~/Work/Materials/course-studio`. Прежние пути
`~/Work/Materials/content-studio` и `~/Work/Materials/inside-content` сохранены для существующих установок.
Каналом, постами и продвижением занимается Social Production. Рабочий каталог бывшего
`youtube-montage` находится в `~/Work/Content/social-production/production/montage`.

Каждый репозиторий сохраняет собственные правила. Агент начинает сессию в репозитории
или назначенном worktree и читает его `AGENTS.md`.
Размещение и жизненный цикл worktree Platform задаёт [delivery](docs/agents/delivery.md).
Существующие worktrees и ресурсы других сессий сохраняются.

Прежний `~/Work/Products/inside/` больше не является каноническим контейнером проектов.
Временные совместимые пути обслуживают прежние сессии; новая конфигурация от них не зависит.
Машинная миграция сохраняет workshop-cases, отчёты и исследования платежей в обратимом локальном архиве.
Пути совместимости и архива учитывает координирующая сессия миграции; эта задача их не перемещает.

Исторические снимки и записи происхождения сохраняют имена исходников, включая `sachkov-inside/engineering-content`.
Переименование сохраняет постоянные ID, включая namespace `inside-content`, и принятые автором материалы.
Platform сохраняет действующий процесс exporter/preview/apply; переезд не публикует материалы.
Исторические источники и Releases сохраняются; ссылки на прошлые решения не меняют владельца актуальной работы.

## Текущие документы

- [Общий brief sachkov.dev](docs/product/README.md) определяет продукт и аудиторию.
- [Brief Platform](docs/product/platform-mvp-brief.md) определяет объём приложения.
- [GLOSSARY](GLOSSARY.md) владеет общими и прикладными терминами.
- [Юридический комплект](docs/legal/README.md) владеет редакциями и статусами юридических текстов.
- [Карта учёта 97 исходных файлов](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/migrations/958-shared-documents.md) даёт исходные commits и соответствия.

[Brief Telegram](apps/telegram/docs/product/telegram-application-brief.md), ADR и runbooks теперь доступны внутри приложения.
Процесс разработки sachkov.dev принадлежит корневым `AGENTS.md`, `docs/agents/` и `.agents/skills`; копии в Telegram удалены.
Корневой CI Gate проверяет Telegram на PR, merge_group и точном SHA reusable CI.
Выпуск и откат Telegram принадлежат [production runbook](apps/telegram/docs/operations/production.md).
Исторические nested workflows удалены; legacy Releases сохраняются для отката.
Приложения сохраняют самостоятельные процессы и выпуск. Соседний checkout не является build или runtime-зависимостью.

Пять открытых задач Telegram штатно перенесены в platform:
[#978](https://github.com/sachkov-inside/platform/issues/978),
[#979](https://github.com/sachkov-inside/platform/issues/979),
[#980](https://github.com/sachkov-inside/platform/issues/980),
[#981](https://github.com/sachkov-inside/platform/issues/981) и
[#982](https://github.com/sachkov-inside/platform/issues/982).
Проверенная карта старых и новых номеров и подтверждение архивации источника записаны в
[platform#961](https://github.com/sachkov-inside/platform/issues/961).
Ссылки на закрытые исходные задачи сохраняются как исторические.
