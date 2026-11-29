# sachkov.dev Platform web

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- Публичный посетитель знакомится с главным руководством и читает общую ленту материалов.
- Участник Membership находит и читает доступные материалы, управляет минимальным reading state и
  приватным Account Profile. Автор сдач с действующим разрешением видит только активное имя;
  биография и аватар доступны владельцу профиля.
- Единственный автор первой версии — Кирилл. Он выбирает тему из доступного каталога, создаёт и
  изменяет current Material, проверяет Preview сохранённого состояния и явно выбирает
  publication state в full-state Save.
- Owner agent выполняет тот же bounded authoring workflow через MCP и общие application rules, но
  не публикует автономно.

## Product Purpose

Главная Platform выделяет одно авторское руководство и объединяет опубликованные материалы
в одну ленту с поиском и фильтрами формата. Отдельной Базы знаний нет. Руководство связывает видео,
текстовые гайды и заметки общей задачей; продолжение остальных занятий находится в профиле. Текущий scope и отношения сущностей определяет
[product brief](../../docs/product/platform-mvp-brief.md), а поведение состава и Reader —
[Series contract](../../docs/specifications/platform-v1.md#series-step-sequences).

## Positioning

Материал хранит инженерную практику вместе с контекстом решений и связанными artifacts. Browser UI
и owner agent используют один application contract, stable Material identity, `contentVersion` и conflict semantics;
интерфейс не создаёт параллельную content authority.

## Operating Context

- Публичные и member surfaces ориентированы на чтение и поиск; author surfaces — на выполнение
  точной editorial задачи.
- Редакционные оригиналы готовятся локально в Git, Platform показывает опубликованное состояние.
  Правила переноса и обратных правок задаёт
  [content boundary](../../docs/product/platform-mvp-brief.md#контент). Telegram остаётся местом
  community и анонсов. Автоматический импорт и двусторонняя синхронизация пока не реализованы.
- Storybook служит мастерской: в нём живут истории компонентов и те состояния страниц, которые
  трудно получить в приложении. Вид для пользователя показывает запущенное приложение.
  Fixtures и `src/storybook` не входят в production dependency graph.

## Capabilities and Constraints

- Product terminology следует repository [`GLOSSARY.md`](../../GLOSSARY.md): Material, MaterialBody, publication state и
  `contentVersion` не заменяются размытыми словами «post» или historical revision.
- Preview всегда читает current saved Material и не меняет publication state. Технический
  `contentVersion` используется только для optimistic concurrency и не показывается в интерфейсе.
- Authoring полностью доступен на narrow mobile. Editor показывает dirty, submitting, saved,
  authorization, conflict и infrastructure failure states без копирования backend business rules.
- Тема Material выбирается из доступного каталога, а не вводится произвольной строкой.
- Выбор `published` остаётся явным owner action; autonomous publish, collaborative realtime
  editing, multi-author review и content import не входят в v1.
- UI contracts скрывают backend transport DTO и остаются малыми, serializable и пригодными для
  fixture и production adapters.

## Brand Commitments

- Public website name follows [the product brief](../../docs/product/platform-mvp-brief.md#публичное-название-сайта).
- Russian is the primary interface language; established domain and engineering terms stay exact.
- Landing-page copy keeps established acronyms such as RAG without expansions or parenthetical definitions.
- Course landing pages speak about Kirill’s teaching, videos, support and reviews in the first person.
- Voice is direct, calm and operational: controls name the user action, failures explain recovery,
  and technical state is shown only when it helps the author act safely.

## Evidence on Hand

- Canonical scope: `docs/product/platform-mvp-brief.md`.
- Approved structural UX: `docs/product/platform-v1-ux-brief.md`.
- Owner-taste constraints and accepted UI-laboratory direction:
  `docs/product/platform-v1-visual-brief.md`.
- Application vocabulary: `GLOSSARY.md`.
- Storybook contains component stories, page stories of hard-to-reach states and representative
  sanitized content fixtures; proofs stay on their `prototype/*` branches. No testimonials, customer logos, commercial benchmarks or other
  marketing proof may be invented.
- Accepted production evidence для Account и Account Profile: [`docs/evidence/issue-189/README.md`](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-189/README.md) с
  desktop и 390 × 844 mobile captures из Storybook и full-stack smoke.

## Product Principles

1. Exact state beats implied freshness: интерфейс буквально показывает состояние сохранения и
   публикации, а технический `contentVersion` остаётся невидимым concurrency token.
2. One semantic workflow serves human and agent callers; adapters do not reimplement policy.
3. Reading surfaces recede around content; authoring surfaces expose the controls and recovery
   information needed to work safely.
4. Mobile authoring is a primary capability, not a reduced preview mode.
5. Storybook records reusable design and behavior before production integration.
## Accessibility & Inclusion

Critical journeys support semantic landmarks and headings, keyboard operation, visible focus,
programmatically announced status/errors, screen-reader names, 200% text zoom, narrow viewports
and reduced-motion preferences. Color is never the only state indicator.
