---
name: sachkov.dev Platform
description: Soft Technical Workshop for focused engineering reading and exact-state authoring.
colors:
  background: "oklch(0.965 0.008 112)"
  foreground: "oklch(0.205 0.014 129)"
  card: "oklch(0.99 0.004 112)"
  popover: "oklch(0.995 0.003 112)"
  primary: "oklch(0.29 0.018 132)"
  primary-foreground: "oklch(0.985 0.004 112)"
  secondary: "oklch(0.93 0.012 117)"
  muted: "oklch(0.925 0.01 115)"
  muted-foreground: "oklch(0.49 0.018 128)"
  accent: "oklch(0.66 0.19 39)"
  accent-foreground: "oklch(0.995 0.003 112)"
  destructive: "oklch(0.5 0.2 27)"
  border: "oklch(0.86 0.015 118)"
  input: "oklch(0.86 0.015 118)"
  ring: "oklch(0.62 0.17 39)"
  sidebar: "oklch(0.27 0.014 128)"
  sidebar-foreground: "oklch(0.94 0.008 112)"
  sidebar-accent: "oklch(0.34 0.015 128)"
  sidebar-primary: "oklch(0.68 0.19 40)"
typography:
  display:
    fontFamily: "Manrope Variable, ui-sans-serif, sans-serif"
    fontSize: "2.75rem"
    fontWeight: 600
    lineHeight: 1.08
    letterSpacing: "-0.035em"
  headline:
    fontFamily: "Manrope Variable, ui-sans-serif, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Manrope Variable, ui-sans-serif, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 600
    lineHeight: 1.4
    letterSpacing: "-0.02em"
  body:
    fontFamily: "Manrope Variable, ui-sans-serif, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.75
  label:
    fontFamily: "Manrope Variable, ui-sans-serif, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: 1.5
  technical:
    fontFamily: "JetBrains Mono Variable, ui-monospace, monospace"
    fontSize: "0.6875rem"
    fontWeight: 400
    lineHeight: 1.5
rounded:
  sm: "0.56875rem"
  md: "0.7175rem"
  lg: "0.875rem"
  xl: "1.18125rem"
  2xl: "1.4875rem"
  3xl: "1.8375rem"
  pill: "9999px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.primary-foreground}"
    typography: "{typography.label}"
    rounded: "{rounded.lg}"
    padding: "0 0.625rem"
    height: "2rem"
  button-outline:
    backgroundColor: "{colors.background}"
    textColor: "{colors.foreground}"
    typography: "{typography.label}"
    rounded: "{rounded.lg}"
    padding: "0 0.625rem"
    height: "2rem"
  button-secondary:
    backgroundColor: "{colors.secondary}"
    textColor: "{colors.foreground}"
    typography: "{typography.label}"
    rounded: "{rounded.lg}"
    padding: "0 0.625rem"
    height: "2rem"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.foreground}"
    typography: "{typography.label}"
    rounded: "{rounded.lg}"
    padding: "0 0.625rem"
    height: "2rem"
  select-trigger:
    backgroundColor: "{colors.background}"
    textColor: "{colors.foreground}"
    typography: "{typography.label}"
    rounded: "{rounded.xl}"
    padding: "0 0.75rem"
    height: "2.75rem"
  material-card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.xl}"
    padding: "1rem"
    width: "min(100%, 24rem)"
---

# Design System: sachkov.dev Platform

## Authority

This file records visual vocabulary and earlier component provenance. For current Home, Library,
Series and Reader behavior, use the [product contract](../../docs/product/platform-mvp-brief.md)
and [Series composition contract](../../docs/specifications/platform-v1.md#series-step-sequences).
Production modules and their stories own the executable presentation. Token values live in
[`app/globals.css`](app/globals.css); this document does not override them.

Current acceptance follows the [frontend delivery contract](../../docs/agents/frontend-delivery.md#delivery-contract).
The historical acceptance notes below preserve the evidence this file recorded under the retired
separate production visual GO process. They are history, not additional pending gates. They do
not assert approval of later revisions or global adoption of candidate patterns.

## Overview

**Creative North Star: "Soft Technical Workshop"**

sachkov.dev Platform выглядит как спокойная светлая инженерная мастерская. Тёплый canvas оставляет место контенту, charcoal-регионы собирают code, media и focused work, а orange появляется только там, где нужно доказать current state или следующий meaningful action. Интерфейс современный и мягко округлённый, но остаётся операционным: grouping, hierarchy и exact product facts важнее декоративной плотности.

Это документированная incumbent world, выросшая из owner-calibrated H1 и уже реализованных foundations и reusable primitives. Она не делает каждую поверхность карточкой, не переносит marketing composition в приложение и не выдаёт task-specific proof за глобальный system mandate. issue #38 завершил finish review со статусом `ship`; current Preview теперь имеет bounded desktop и narrow-mobile evidence. Владелец отклонил пользовательский version rail: `contentVersion` остаётся только внутренним concurrency token.

**Key Characteristics:**

- Warm light canvas with bounded charcoal work regions.
- Scarce orange proofing signal rather than ambient decoration.
- Rounded controls and containers with explicit grouping purpose.
- Manrope for product and reading; JetBrains Mono only for technical facts.
- Mobile-first semantic order preserved as space adds columns.
- Save and publication facts stay visible and literal; technical content versions stay hidden.

## Colors

Палитра строится на тёплых near-paper neutrals, charcoal ink/workbench regions и одном редком orange signal. Light is the application default. The dark theme is the reader's choice (see [Dark theme](#dark-theme)).

### Primary

- **Workshop Charcoal** (`primary`): главный action color и плотный text-on-light control; используется для единственного primary action в локальной задаче.
- **Proof Orange** (`accent`): current state, focus-adjacent evidence, active navigation detail, markers and meaningful links. It is not a generic fill. One owner-approved exception (2026-11-13): the «Видео · 23:40» pill on a catalogue card is filled with accent so a video reads apart from a text at a glance.

### Secondary

- **Warm Utility Wash** (`secondary`): спокойное tonal grouping для selected, callout, chip и safe secondary context.

### Callout Tones

Вид врезки — единственная семантика, которой не хватало принятой палитры, поэтому у него есть
собственные токены: `callout-note`, `callout-tip`, `callout-warning`, `callout-example`,
`callout-good`, `callout-bad`, `callout-definition`, `callout-task`. Токен задаёт только чернила
вида; поверхность и рамка выводятся из него через `color-mix`, поэтому собственных цветов у блока
нет. Значения живут в [`app/globals.css`](app/globals.css) для светлой темы, тёмной темы и
публичной оболочки.

**The Block Tone Rule.** Эти токены принадлежат видам врезки и меткам блоков урока. Они не
становятся общей палитрой статусов, заливкой карточек или вторым акцентом интерфейса.

### Neutral

- **Warm Workshop Canvas** (`background`): основной light canvas.
- **Chalk Card** (`card`) и **Popover Paper** (`popover`): читаемые приподнятые или bounded surfaces.
- **Charcoal Ink** (`foreground`) и **Quiet Technical Ink** (`muted-foreground`): основной и вторичный текст.
- **Soft Workbench Divider** (`border`, `input`): структура через тонкие линии без card-everywhere.
- **Bounded Workbench** (`sidebar`) с **Workbench Chalk** (`sidebar-foreground`): code, media, navigation и другие сфокусированные dark regions.
- **Destructive Red** (`destructive`): authorization, conflict and infrastructure failure only.

**The Orange Proof Signal Rule.** Orange marks current state, focus or a meaningful product accent; if it does not help the user verify or act, do not use it.

### Dark theme

Тёмная тема (решение владельца 21.11.2026, [#2516](https://github.com/sachkov-inside/platform/pull/2516)) включается классом `.dark` на `<html>`: его ставят
выбор в шапке и встроенный скрипт до первой отрисовки (`@/features/theme-preference`). Одна
графитовая гамма служит всей платформе, публичной части и админке. Она продолжает тёмные блоки
урока (#202124) и держит тот же оранжевый сигнал, только светлее, чтобы текст и ссылки читались на
тёмном не хуже AA. Значения живут в [`app/globals.css`](app/globals.css), блок `.dark`; светлая
публичная оболочка задаёт свои значения только вне `.dark`.

- Цвет берётся только из токенов. `white`, `black` и hex в компоненте ломают тёмную тему: плашка
  над картинкой берёт `background`, текст на акцентной кнопке `accent-foreground`.
- **Ink Surface** (`ink-surface`, `ink-surface-foreground`): графитовая подложка, тёмная в обеих
  темах. На ней стоят карточки продуктов, панели с подсказкой для агента и другие блоки, которые
  задуманы тёмными. `primary` для таких панелей не годится: в тёмной теме он светлеет для кнопок.
  Панель, уже построенная на `primary`, в тёмной теме переопределяет у себя `--primary` и
  `--primary-foreground` на `ink-surface`.
- Иллюстрация, которая читает цвета один раз (заставка на canvas), получает в тёмной теме токены
  `illustration-*` и выглядит одинаково в обеих темах.
- Пастельные обложки (`cover-*`) в тёмной теме темнеют, подписи на них светлеют.

## Typography

**Display Font:** Manrope Variable (with `ui-sans-serif, sans-serif` fallback)

**Body Font:** Manrope Variable (with `ui-sans-serif, sans-serif` fallback)

**Label/Mono Font:** JetBrains Mono Variable (with `ui-monospace, monospace` fallback)

**Character:** Manrope keeps application copy calm and readable while its compact semibold headings provide a clear scan hierarchy. JetBrains Mono is deliberately smaller and quieter so timestamps, duration and state facts read as evidence, not as a second visual voice.

### Hierarchy

- **Display:** restrained page or exact-preview title, never marketing-hero scale inside the application.
- **Headline:** section and reading headings with tight negative tracking.
- **Title:** compact card, panel and authoring titles.
- **Body:** product copy and long-form reading; long reading regions stay near 65–72 characters.
- **Label:** controls and field labels with medium weight rather than all-caps urgency.
- **Technical:** state facts, timestamps, duration, metadata and code-adjacent notation.

**The Mono Is Evidence Rule.** Use JetBrains Mono only for state facts, code, duration, technical notation and compact metadata; never use it as decorative body copy.

## Layout

The system is mobile-first. Narrow surfaces preserve content priority and a single semantic reading order, then add space-driven enhancements through min-width or container queries. The accepted public/member application shell uses a continuous mobile canvas with a persistent compact bottom navigation; desktop adds the inset expandable charcoal sidebar and lets the main content own scrolling. Reading columns remain bounded near 70–72 characters, while application canvases use generous maximum widths appropriate to the task.

The issue #38 authoring proof keeps metadata → document in that order on narrow screens and expresses the same order as two desktop columns inside a bounded workbench. Intermediate widths keep the form near `52rem` and use a compact two-column metadata grid instead of stretching fields across the viewport. Current Preview has desktop and 390 × 844 mobile evidence with no horizontal overflow. The sticky author header keeps save state visible without exposing a technical version group.

The admin workspace inherits the warm platform tokens. Since #1720 (specification #1717) it uses
a light sidebar (232px) with grouped, icon-labelled sections and a global search row above the page
from `64rem`. Below that breakpoint a top row names the section and opens search, section siblings
appear as tabs under it, and a fixed bottom panel holds «Обзор», «Люди», «Продажи», «Сдачи» and
«Ещё»; «Ещё» opens a sheet with the remaining sections and the site links. This authoring shell is
a scoped replacement for the previous admin navigation, not a replacement for public/member
navigation. The historical note here did not record the former separate production visual GO
for the #1717 shell.

**The Mobile Semantic Order Rule.** Responsive changes may add columns, rails or contextual controls, but they must preserve the narrow-screen information order and primary actions.

## Elevation & Depth

The system is mostly tonal and bordered. Resting content surfaces use canvas, card, muted fill and one-pixel dividers; restrained card shadows are reserved for interactive bounded objects such as accepted Material cards and popover content. Charcoal regions create structural depth without glow, glass or gradients. Hover lift is slight and disabled for reduced-motion users; Storybook exercises that contract in a real reduced-motion browser context.

### Shadow Vocabulary

- **Card:** `--elevation-card` separates an interactive bounded card from the warm canvas.
- **Card Hover:** `--elevation-card-hover` pairs with a half-step lift to acknowledge pointer intent.

**The Flat-by-Default Rule.** Keep reading and authoring surfaces flat at rest; use elevation only when it communicates an interactive bounded object or overlay.

## Shapes

Soft rounding is a grouping grammar, not decoration. Compact actions and navigation use the shared small-to-large radius scale; fields, popovers, callouts and Material cards use the larger rounded surface step; access labels may use a pill. Large application-shell silhouettes use the extra-large radius steps. Thin semantic borders and clipped dark media/code regions keep the softness technical rather than toy-like.

## Components

### Buttons

- **Shape:** compact rounded action primitive with eight size variants and minimum touch-aware compositions where the surrounding pattern requires them.
- **Primary:** charcoal fill for the single highest-priority action in a local task. In authoring, Save is primary only while dirty; disabled Save remains visible without competing.
- **Outline / Secondary / Ghost:** outline preserves a clear alternative, secondary marks safe selected context, and ghost recedes for navigation or toolbar actions.
- **Hover / Focus:** restrained tonal change, a visible semantic ring, one-pixel active translation, and no transform under reduced motion.

### Select

- **Style:** an accessible Radix-backed custom select, not a native browser select; rounded trigger, border, warm background and compact chevron.
- **State:** muted hover/open fill, semantic focus ring, checked item with secondary fill and orange check indicator, disabled value preserved.
- **Overlay:** rounded popover with restrained card elevation and reduced-motion-safe entry/exit.

### Public/Member Application Shell and Navigation

- **Desktop:** accepted inset full-height charcoal sidebar, collapsed by default, expanded by hover/focus or explicit pin; current location uses a restrained orange signal.
- **Mobile:** accepted persistent three-item bottom navigation with safe-area padding and touch targets at least 44px high.
- **Content:** reading/work surfaces remain visually dominant and global navigation never crowds local context.

### Admin Workspace and Task Navigation

- **Status:** production-owned implementation from issue #1617, following owner-selected A.
  The three finish corrections are resolved. The historical note here did not record the former
  separate production visual GO.
- **World:** warm background/card tokens, graphite text and primary buttons, and restrained orange
  for task selection and focus. The light sidebar inherits `background`, not the dark `sidebar`
  token. No new palette or type family is introduced.
- **Navigation:** sections grouped as «Контент», «Ученики» and «Продажи» after «Обзор» (#1717,
  decision 2); every item has a lucide icon and a visible label, and only «Сдачи» carries a counter
  of submissions without author feedback. Selected links use a card surface, fine border, an orange
  icon and `aria-current`. On phones every active admin route stays reachable through the bottom
  panel and its «Ещё» sheet.
- **State badges (#1720):** every admin list takes state labels and tones from one dictionary,
  `adminStates` in `src/shared/ui/admin/state-badge.tsx`; the label is always visible and each
  tone also has its own mark shape. Tones map to existing tokens only: `neutral` is `secondary`
  with a ring, `positive` a `primary` tint with a dot, `attention` an `accent` tint with `action`
  ink (a queue waiting for the author, such as «Новая» submission: orange as the next-action
  signal), `critical` a `destructive` tint (failures only, such as a failed payment) and `muted` a bordered,
  dashed mark for archived or withdrawn states. No green and no callout tones.
- **Task tabs:** `WorkspaceTabs` wraps labels onto additional lines on narrow screens, keeps a
  visible orange underline for the current task, and provides 44px minimum tab height. Arrow keys,
  Home and End move selection and focus. Inactive panels stay mounted with `hidden`, preserving
  drafts, previews and operation state when switching tasks within the mounted page.
- **Content:** product and topic lists show real covers when assigned and omit automatic empty-cover
  artwork. Product and Material editors separate document work, metadata and media into named
  tasks; imported content retains its source-owned restrictions.
- **Payments (#1718):** `/authoring/sales/payments` follows the shared list pattern: product by
  name, a Moscow-day period and the bank state are filters in the address; columns are buyer,
  product, amount (right-aligned tabular rubles), state and time. The bank state badge and the
  access-readiness badge are separate; an unknown bank result reads «Неизвестно, нужна сверка» in
  the attention tone, never as success. Below a 40rem column a row becomes a list item with the
  buyer, the state badge and the amount. The payment page shows amounts, refunds, bank events and
  the owner journal, puts «Сверить с банком» behind a confirmation and reveals the order email
  only on «Показать email».
- **Overview (#1719):** `/authoring` opens with the period switch (7, 30, 90 days, in the address)
  and a row of `MetricCard` toggles; the pressed card picks the one `TrendChart` below, where the
  previous period is dashed and an all-zero period shows an empty state instead of a flat line.
  Change is a signed number in words («+2 продажи»), never a percentage, and «нет данных» when the
  previous period is empty. «Требует внимания» lists only rows with work, each a link into an
  already filtered list; an unchecked source reads as such and never as «Всё в порядке». A block
  the viewer has no right to names the missing right instead of rendering empty. The product page
  opens on its «Обзор» tab with the same cards and event rows.
- **Evidence:** the [surface brief](.impeccable/surfaces/admin-workspace.md) records implemented
  task groups and the bounded 18-image review set. Captures establish named states, not unseen
  controls or owner acceptance.

### Material Card

The production `MaterialCard` owns its row, Series and note-feed variants; reuse the variant used by
the owning surface. Current Series card relationships, annotations and video descriptions follow
the [Series contract](../../docs/specifications/platform-v1.md#series-step-sequences), with
representative states in the production Library discovery stories. Earlier card experiments do
not define a second layout or terminology.

Feed cards on Home show a cover only when one is assigned. Without a cover, the title and public
summary lead. Wide Product catalogues show up to three whole cards per shelf, each with a 16:9 picture and a title. Narrow catalogues use a topic select and large rows with a thumbnail up to 124 px wide, a title clamped to three lines with an ellipsis, and the format below. A pill on the picture names the medium in words (owner decision 2026-11-13):
«Видео · 23:40» in the accent colour or «Текст» in white; the genre («Гайд») is not shown, since a
video can be a guide too. Without a cover the picture is a charcoal title card with the title, like
the link preview card without its logo, plus a play button for a video, and the title is not
repeated below it. A
programme place («Глава N · урок M») stands right under the picture, before the title, on every
card. For locked or unavailable Materials, the public
summary is blurred beneath the access badge; protected lesson bodies are never used as teasers.
Available Materials keep their summary readable. The Home feed itself holds only Materials open to
everyone ([ADR 0043](../../docs/adr/0043-feed-holds-explicitly-placed-materials.md)), so its cards are
never blurred; the locked state appears in Home search, which reads the full catalog.

The full feed card opens the Material through its native title link. Explicit secondary links and
reading controls keep their own targets and remain above the stretched link.

### Discovery Copy

Композицию главной и поведение её иллюстрации описывает
[surface brief главной](../../.impeccable/surfaces/route-home.md).
Размеры этой поверхности не расширяют общую систему токенов.

- **Content over mechanics:** headings and labels name content or actions. Reading and discovery surfaces do not narrate pagination, query limits, projection rules, automatic relationships or other implementation mechanics.
- **Recovery is allowed:** explanatory copy appears only when it helps the user make a decision or recover from an empty, unavailable or invalid state.

### Account and Account Profile

- **Status:** composition replaced in issue #494 by owner decision; the two-column editor and the
  separate member projection from issue #189 are history, not an alternative.
- **Current cabinet:** the [MVP brief](../../docs/product/platform-mvp-brief.md), «Тарифы, назначения и кабинет»,
  removed the avatar and biography editors. The retained editor is not a current `/account` surface.
- **Historical composition (#494):** раздел «Профиль» представлял одну карточку: аватар, имя и о себе. Профиль виден только
  владельцу (#658): ссылки для участников и страницы участника нет. Профиль показан сразу и
  правится на месте. Мобильный порядок тот же, в одну колонку.
- **Historical actions (#494):** Profile create/edit and avatar change were the complete self-service surface;
  member link, complaint, export and delete controls are absent.
- **Copy:** подписи объясняют только приватность («виден только вам») и ограничения полей.

### First Sign-in, Payment Acceptance and Storage Notice

- **Status:** production-owned from issue #658, following the accepted prototype of option A
  (Workspace #185). The former separate production visual GO was not recorded here.
- **Composition:** `/welcome` — узкая колонка: надпись «Аккаунт создан» (или «Условия
  обновились»), заголовок, одна карточка с кнопкой «Принять условия и продолжить» во всю ширину и
  строкой о принятии под ней. Оплата и возобновление ставят такую же строку прямо под кнопкой.
  Уведомление о хранении — плавающая карточка у нижнего края над мобильным доком.
- **State:** отметок согласия нет нигде; кнопка — единственное действие принятия. Уведомление о
  хранении не рисуется на сервере и не сдвигает страницу.
- **Copy:** строка называет, что принимается нажатием, и отдельной строкой — возраст до 18 лет у
  оплаты. Раздел «Аккаунт» перечисляет принятые документы: дата, подпись кнопки, редакция.

### Account Cabinet Sections

- **Status:** production-owned navigation from issue #494. The former separate production visual GO
  was not recorded here.
- **Composition:** `/account` разделён на разделы «Профиль», «Аккаунт», «Покупки», «Подписка» и
  «Уведомления». Один и тот же список разделов живёт внутри принятой платформенной оболочки: на
  десктопе — постоянная боковая колонка слева от содержания, на телефоне — раскрывающийся список
  над ним. Второй оболочки не появляется, нижняя навигация не меняется.
- **State:** «Подписка» показывается, когда подписка продаётся или когда она уже есть; текущий
  раздел помечен `aria-current` и тем же сдержанным orange, что и остальная навигация.
- **Copy:** каждый раздел назван одним словом задачи и объясняет её одной строкой. Ни один раздел
  не показывает задачи другого: продающий блок и ссылки на чужие задачи из кабинета убраны.

### Lesson Blocks

- **Status:** production-owned from issue #505. The former separate production visual GO was not
  recorded here.
- **Composition:** урок собирается из типизированных блоков: врезка с видом и необязательным
  названием, карточка внешнего ресурса, готовый промпт, итоги урока, список терминов и выделенная
  ключевая мысль. Вид блока задаёт платформа: у автора нет собственной вёрстки.
- **State:** вид врезки показан словом, значком и цветом одновременно. Незаполненный блок остаётся
  видимой рамкой, а не исчезает: автор должен увидеть, что блок пуст.
- **Copy:** названия видов приходят из реестра блоков, поэтому читатель и автор видят одно слово.
- **Surfaces:** читательский маршрут, предпросмотр авторинга и редактор используют одни и те же
  компоненты внешнего вида; редактор повторяет их токенами в своей таблице стилей.

Freshness, refresh-on-return and pending-operation polling follow [ADR 0027](../../docs/adr/0027-web-navigation-and-caching.md)
and the [Web server-state standard](CODING_STANDARDS.md#server-state-and-mutations). They are not
a visual-system rule; ordinary query freshness and explicitly self-refreshing reads have different policies.

### Shell Reminders

- **Status:** production-owned from issue #494. The former separate production visual GO was not
  recorded here.
- **Composition:** пока Telegram не подключён, в шапке рядом с «Аккаунтом» висит тихий значок с
  оранжевой точкой, а на телефоне точка появляется на пункте «Профиль» нижней навигации.
- **Behaviour:** значок открывает принятое окно подключения поверх текущей страницы и не уводит
  с неё. Закрытое окно возвращается по этому значку.
- **Copy:** окно коротко объясняет, что даёт бот, и не обещает того, что даёт оплата.

### Subscription, Checkout and Billing Cabinet

- **Status:** production-owned modules from issue #411. The former separate production visual GO
  was not recorded here.
- **Composition:** витрина показывает тарифы одинаковыми bounded cards на тёплом canvas и
  сохраняет мобильный порядок «тариф → оформление → email»; кабинет и владельческая страница
  используют те же карточные поверхности и тонкие разделители без второго визуального диалекта.
- **State:** банковское состояние попытки, готовность доступа и результат чека показаны как
  отдельные факты словами, а не только цветом. Orange остаётся редким сигналом текущего состояния
  (действующий тариф, скидка, запланированное изменение) и не используется как заливка.
- **Copy:** страницы не обещают неподключённую кассу: пока условия не опубликованы, оформление
  прямо сообщает, что принять оплату нельзя, а возврат из банка называется состоянием, а не успехом.
  Суммы, сроки и состав берутся из снимка сервера; интерфейс их не пересчитывает и не додумывает
  недостающую дату.

### Task Submissions

- **Status:** production-модуль из #1351 (`6ba65ff2`) переносит принятую композицию A из proof `7c70aa84`.
  Историческое визуальное ревью дало `ship`. Production visual GO записан для
  [PR #1353](https://github.com/sachkov-inside/platform/pull/1353), merge `91c6b4924c1accf10946dd9875a20412a1f106e8`;
  эта запись не утверждает приёмку последующих изменений.
- **Composition:** обычный список сдач, новые сверху; каждая сдача открывает отдельную страницу
  по адресу `/authoring/submissions?submission=<id>`. Возврат сохраняет фильтры и страницу списка.
- **State:** страница показывает текущее имя ученика и доступную ссылку Telegram, короткий итог
  самопроверки, резюме агента и историю сохранённых попыток. Первая успешная попытка указана,
  если она есть. Необязательный комментарий автора расположен сразу под итогом.
- **Details:** отчёт по критериям и проект по умолчанию свёрнуты. Название критерия и метка
  результата образуют одну группу; доказательство и пробел находятся ниже отдельными абзацами.
  Раскрытые блоки разделяет свободное место; горизонтальные линии остаются в списке.
- **Responsive and type:** на 390 px сохраняется порядок сведений из композиции на 1440 px.
  Локальные размеры унаследованы от proof: заголовок 32 px на компьютере, текст отчёта 16 px,
  подписи 12–13 px. Поверхность использует существующие шрифты и токены.
- **Evidence:** [Storybook и рабочий маршрут](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-1351/README.md)
  показывают один production-модуль на 390 и 1440 px.

### Candidate Authoring Workbench

- **Status:** candidate pattern from issue #38; the proof finish verdict is `ship`. Global
  adoption remains unapproved.
- **Composition:** sticky author header and metadata → document semantic order; desktop may render the order as two bounded columns.
- **State:** save and publication facts remain literal; Preview never exposes `contentVersion`, adds unowned transport/security claims or implies publication.

**The Candidate Direction Rule.** The issue #38 authoring layout is reusable evidence, not an
approved global mandate. Global adoption needs an owner choice under the
[prototype contract](../../docs/agents/frontend-delivery.md#prototypes). The version rail is explicitly rejected.

## Do's and Don'ts

### Do:

- **Do** keep the warm light canvas dominant and bound charcoal to navigation, code, media or focused work regions.
- **Do** reserve orange for current state, focus evidence and the next meaningful action.
- **Do** use Manrope for product copy and JetBrains Mono for exact technical facts.
- **Do** preserve the same semantic information order from narrow mobile to desktop.
- **Do** expose save, conflict, authorization and publication truth with text as well as color.
- **Do** use the accepted shared primitives and Storybook proofs before introducing a new visual dialect.
- **Do** show state and the next step through the interface itself on every surface: a locked step carries a lock, a free item carries its badge, a price appears as a price, an action is a button. Text names content, actions and facts the person needs to decide.

### Don't:

- **Don't** turn reading or authoring into a generic dashboard of decorative cards.
- **Don't** use gradients, glow, glass or ambient animation without product meaning.
- **Don't** make orange a default decoration or destructive red a brand accent.
- **Don't** use JetBrains Mono for long-form prose or ornamental headings.
- **Don't** explain how a catalog query, pagination boundary or derived relationship works inside ordinary page copy.
- **Don't** add headings, captions or sentences that restate what the component already shows or narrate a state it can show visually. On every surface, explanatory copy stays only to help a decision or recovery from an empty, unavailable or invalid state (as in [Discovery Copy](#discovery-copy)), and for required legal or commercial terms.
- **Don't** promote the issue #38 authoring columns to a global pattern without an owner choice.
- **Don't** expose `contentVersion` or labels such as `v1`, `v2`, `v3` in product UI.
- **Don't** imply that Preview is published; name the actual publication state.
