# Platform v1 application specification

Current Product commerce follows the [2026-10-23 access model](../product/access-model.md#единая-выдача-доступа-решение-владельца-23102026),
recorded in [ADR 0040](../adr/0040-unified-product-access.md): one-time Product purchases and grants,
with subscription functionality removed, including renewal controls, invitation checkout and new recurring charges. Historical financial reconciliation and
rights remain intact. The account presents Products, including retained revoked/expired
assignments, and keeps financial history separate. A Product's community entry uses its explicit
Telegram-group association and Account-scoped admission; the current provider serves `primary`.


Общая пользовательская категория — «продукт» по [Workspace #181](https://github.com/sachkov-inside/workspace/issues/181).
Product является текущим именем сущности, её persistence и изменяющих REST/MCP contracts;
определения находятся в [GLOSSARY](../../GLOSSARY.md), коммерческая граница — в
[brief](../product/platform-mvp-brief.md#продукты-и-подписки). «Руководство» в прежних описаниях
ниже означает этот же продукт. Авторские названия и Format «Гайд» не меняются.

История перехода Series → Product описана в [контракте миграции руководств](guides-migration.md).
После contraction #1712 текущие contracts используют Product. Стабильные пользовательские URL,
UUID и source IDs сохраняются; старые requests читаются только отдельными historical receipt decoders.

Статус: подтверждённый repository-local contract для
[Platform #16](https://github.com/sachkov-inside/platform/issues/16), дополненный принятыми
[Platform #27](https://github.com/sachkov-inside/platform/issues/27) engineering decisions и
[Platform #58](https://github.com/sachkov-inside/platform/issues/58) Materials boundary decision,
[Platform #19](https://github.com/sachkov-inside/platform/issues/19) parallel UI laboratory и
production frontend integration, а также отдельным
[Platform #48](https://github.com/sachkov-inside/platform/issues/48) Identity, Account и
Member Profile track и [Platform #132](https://github.com/sachkov-inside/platform/issues/132)
mutable Material/access decision.

Дата: 2026-09-06.

## Результат и authority

Platform v1 публикует Materials и Products sachkov.dev через общий authoring Save по
[контентной границе](../product/platform-mvp-brief.md#контент). Публичный посетитель находит и
читает открытый контент; участник управляет private
Account и отдельным Account Profile, связывает Account с Telegram и получает
закрытый контент по действующему lifetime Product Access. Наблюдение группы не выдаёт право на материалы.

Этот документ владеет application contract: capability modules, logical model, flows,
application-level NFR, порядком production foundations и ADR inputs. Продуктовая граница остаётся в
[MVP brief](../product/platform-mvp-brief.md), а канонические термины — в [`GLOSSARY.md`](../../GLOSSARY.md).
Код, tests и возможные application ADR принадлежат этому repository.

Текущий delivery scope задан [MVP brief](../product/platform-mvp-brief.md): Materials, Products и Product Access. Мастерская (Workshop) отменена [ADR 0033](https://github.com/sachkov-inside/platform/blob/0d60a4da243edd8ba19b92f99394e58586d0b7d9/docs/adr/0033-product-tariff-payment-model.md);
[Workshop Tracks and Laboratories](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/specifications/workshop-tracks.md) сохраняет её контракт как историю. Код и contracts Мастерской
удалены в [#1063](https://github.com/sachkov-inside/platform/issues/1063).

Specification синхронизирует принятую cross-repository
[Workspace #40](https://github.com/sachkov-inside/workspace/issues/40), отдельную
[Identity/Membership Specification #65](https://github.com/sachkov-inside/workspace/issues/65) и
завершённую [contract sync #66](https://github.com/sachkov-inside/workspace/issues/66). Workspace
links ниже являются authority provenance, но build, test, runtime и agent work не читают соседний
checkout или Workspace.

## Application boundaries

MVP brief задаёт product scope; здесь зафиксированы только его Platform-owned implementation
consequences:

- один mutable Material является единственным canonical content write/read path;
- текущая публикация использует Material authoring Save и source-scoped import contract2;
  редакционные оригиналы следуют [content boundary](../product/platform-mvp-brief.md#контент);
- material-specific Telegram discussion relation не является обязательным полем или application
  invariant;
- admin, REST и MCP используют один full-state Save contract, validation и conflict policy;
- один provider-neutral `ContentAccess` является final Platform authority для read, preview,
  asset/download и video access, а `AccountRights` владеет lifetime Product Access и его историей;
- Identity Provider доказывает Logto Identity, но только Platform сопоставляет её с Account и
  решает permissions, Product Access и content access;
- Account Profile не является identity, Product Access или authorization input и виден только
  владельцу Account: member-visible projection, public route и выдача avatar другим Account
  отсутствуют (#658);
- до принятия действующей редакции условий использования Account не открывает кабинет, покупки
  и связку с ботом; каждое принятие пишется в неизменяемый журнал принятия (#658);
- PostgreSQL projections обеспечивают bounded Home, единый Library catalog, Topic/Product
  navigation и search; Reader не делает related request;
- ReadingState не участвует в access decision и сохраняется после отзыва Product Access;
- Platform не отдаёт внешний адрес покупки: призыв к покупке ведёт на внутреннюю витрину или
  страницу оплаты Product (#529, #540). Reader State согласует личное действие, а подтверждённая
  оплата запускает идемпотентную выдачу через Account Rights; возврат браузера не подтверждает оплату.

Identity provider, отдельная Telegram application и Kinescope являются внешними seams Platform;
их provider types и credentials не входят в application modules. Production frontend развивается
в одном существующем `apps/web` по
[Platform #19](https://github.com/sachkov-inside/platform/issues/19). Завершённая
[#36](https://github.com/sachkov-inside/platform/issues/36) создала App Router/FSD foundation,
server-only backend connection seam, layouts/routes/navigation и временную visual заглушку, но не
reusable visual baseline. [#45](https://github.com/sachkov-inside/platform/issues/45) создаёт внутри
этого приложения отдельно mergeable, development-only UI laboratory; она владеет stories, typed
presentation fixtures, components и semantic tokens, но не production routes, application data или
business rules. [#46](https://github.com/sachkov-inside/platform/issues/46) применяет принятый UI к
production shell. Production vertical slices #89, #90, #94 и #95 продвигают принятые
client-safe presentation interfaces в owning FSD modules и соединяют их с реальными application
interfaces без отдельного временного frontend path.

Backend/headless capabilities и UI laboratory могут развиваться параллельно. Laboratory fixtures
типизированы presentation props/view-model contracts и выражают representative состояния без fake
API, client или backend; production routes не импортируют fixture modules или workshop runtime.
Один server-only backend seam остаётся единственным data path. UX brief #20 и owner-taste brief #21
остаются inputs, но отменённые concept gate
[#22](https://github.com/sachkov-inside/platform/issues/22#issuecomment-5379019538), standalone
component proof [#23](https://github.com/sachkov-inside/platform/issues/23#issuecomment-5379019592)
и superseded design lane [#40](https://github.com/sachkov-inside/platform/issues/40#issuecomment-5382373045)
остаются закрытой provenance и не являются текущими dependencies.

## Production baseline и provisional choices

Эти choices являются стартовым production path, а не invitation к повторному comparison или
throwaway prototype:

| Concern | Application contract |
|---|---|
| Runtime/tooling | Node.js из `.node-version` ([политика](../runbooks/dependency-updates.md)), strict TypeScript, pnpm и exact lockfile |
| Web | Next.js App Router + React |
| Backend | один NestJS + Fastify codebase с thin demand-driven process entrypoints; сейчас `api`, `mcp`, capability-specific `material-assets-worker`, `profile-avatars-worker` и `video-deletions-worker` |
| Application contract | REST + OpenAPI; transports не владеют application rules |
| Transactional store | PostgreSQL 18 |
| Data access | Prisma 7 + `@prisma/adapter-pg` — единственный application ORM для всех persistent capabilities; capability-scoped clients ограничивают delegates; checked-in append-only SQL migrations с checksum остаются authority |
| Jobs | `pg-boss`; dependency, capability-specific worker и queue появляются вместе с первым durable job |
| Search | PostgreSQL FTS с bounded RU/EN normalization и ranking fixtures |
| Content document | versioned ProseMirror JSON schema, Tiptap adapter, one mutable Material, safe renderer и full-state Save |
| Video | Kinescope за application-owned authorization adapter |

[Platform #17](https://github.com/sachkov-inside/platform/issues/17) и
[#18](https://github.com/sachkov-inside/platform/issues/18) закрыты как superseded horizontal
foundations. Их scope и acceptance распределены по vertical capability tickets
[#30](https://github.com/sachkov-inside/platform/issues/30),
[#31](https://github.com/sachkov-inside/platform/issues/31),
[#89](https://github.com/sachkov-inside/platform/issues/89),
[#90](https://github.com/sachkov-inside/platform/issues/90),
[#91](https://github.com/sachkov-inside/platform/issues/91),
[#93](https://github.com/sachkov-inside/platform/issues/93) и
[#29](https://github.com/sachkov-inside/platform/issues/29). Отдельных ORM comparison stages и
ProseMirror/Portable Text comparison stages нет. Если implementation выявляет конкретный blocker,
owning PR фиксирует evidence и migration impact и предлагает smallest production change; два
параллельных data или document path не поддерживаются.

Owner выбрал Logto OSS как единственный application proof target; Better Auth исключён и не
остаётся fallback. Target использует отдельные Logto deployable/database/migration authority,
owner-maintained Experience UI fork и external email connector. Browser проходит authorization
code flow со state + S256 PKCE без nonce; BFF хранит provider context только в official
`@logto/next` cookie и предъявляет Nest Logto access JWT для exact Platform audience. Platform JWT,
second session cookie/database row и второй signing-key lifecycle не вводятся. Access JWT живёт не
более 5 minutes. Different Logto identity с уже известным verified email даёт hard
`identity_conflict`, не second Account или merge.

Нормативные application flow и proof gates находятся в
[`idp-application-flow-v1.md`](idp-application-flow-v1.md), module interface — в
[`identity-principals-session-v1.md`](identity-principals-session-v1.md).
Этот выбор разрешает local application proof, но не объявляет Logto/fork production-ready:
production infrastructure, key/secret custody, email deliverability и upgrade/restore evidence
остаются отдельными gates. Application ADR создаётся после успешного proof, когда hard-to-reverse
production trade-off подтверждён evidence, а не заранее для ещё недоказанной topology.

## Engineering organization and write contract

[Platform #27 owner decision](https://github.com/sachkov-inside/platform/issues/27#issuecomment-5378336463)
зафиксировал следующие normative implementation decisions. Их primary-source evidence, comparison
и rationale находятся в [#27 research artifact](../research/platform-v1-engineering-contract.md),
но authority остаётся в этой specification.

### Frontend organization

- Next.js-owned `app/` остаётся единственным App Router route/runtime tree.
- Full Feature-Sliced Design адаптируется под App Router в `src/_app`, `src/_pages`, `src/widgets`,
  `src/features`, `src/entities` и `src/shared`.
- Layer или slice создаётся только вместе с реальным code; пустой speculative scaffold не нужен.
- Imports следуют FSD layer direction и slice public interfaces. Server-only и client-safe public
  interfaces разделены; client graph не импортирует server-only implementation.
- UI laboratory остаётся development-only entry внутри `apps/web`: stories используют те же
  client-safe component public interfaces, что будущие Server Components, а typed presentation
  fixtures не импортируются production routes и не образуют alternate data layer.
- Component или token module появляется только вместе с bounded story/reference consumer и затем
  получает отдельный production adoption point; laboratory не создаёт второй route tree, frontend
  application или FSD hierarchy.
- FSD применяется только на frontend. Backend не копирует FSD layers.

### Backend modules и application interface

- Один `apps/backend` остаётся modular monolith. Capability modules имеют малые public interfaces,
  internal implementations и явно объявленные dependencies; entrypoints остаются thin adapters.
- Platform-owned Prisma client/driver lifecycle и один migration authority принадлежат shared
  infrastructure; capability-scoped Prisma types and persistence remain internal.
- Каждый capability Module с persistent application state владеет одной PostgreSQL schema с
  module-derived именем. Только implementation и migrations владельца обращаются к её объектам;
  cross-schema queries, views, foreign keys и writes между Modules запрещены, а взаимодействие
  проходит через public interfaces. Stateless Modules не получают пустые schemas. Это
  архитектурная граница владения поверх общей runtime role, а не security boundary; полный rationale
  зафиксирован в [ADR 0003](../adr/0003-one-postgresql-schema-per-state-owning-module.md).
- Новый workspace package, process или separately deployable module допустим только после доказанной
  operational/domain seam. Speculative packages и generic layer folders запрещены. Доказанные
  packages: `@inside/runtime-identity` (release identity и healthcheck) и
  `@inside/material-blocks` (описание блоков материала для сервера, редактора и читателя).
- Один глубокий `Materials` module предоставляет caller-oriented facets `MaterialAuthoring` и
  `PublishedMaterialReader`; generic command bus не вводится. `assembleMaterials` является одной
  canonical framework-agnostic assembly для acceptance tests, seeds и non-Nest entrypoints; Nest
  напрямую связывает только facets с реальными production consumers.
- Public interface использует domain names без storage suffix: `MaterialBodySnapshot` и
  `RenderedMaterialBody`. Persisted body сохраняет явный schema discriminator, а exact codec names
  могут содержать `V1` внутри implementation.
- Production `MaterialsModule` статически импортирует `Accounts` и `AccountRights`,
  собирает `ContentAccess` из их public interfaces и экспортирует authoring, access и published-read
  facets для реальных consumers. Framework-agnostic `assembleMaterials` принимает те же policy
  seams для acceptance tests и non-Nest entrypoints; placeholder/global policy ради декоративного
  graph не создаётся.

### Validation, results and write atomicity

- Transport adapter проверяет protocol и input shape и сопоставляет trusted identity с
  `AccountId`; он не владеет business rules.
- `MaterialAuthoring` владеет permissions, author workflow, metadata policy и координацией reference
  preconditions через public interfaces `Accounts`, `Assets` и `Videos`.
- Internal `MaterialBody` module владеет acceptance, validation, migration, safe render и
  extraction документа: document limits, node identity, canonicalization и versioning остаются
  внутри Materials. Описание самих блоков вынесено в workspace package `@inside/material-blocks`,
  потому что редактор, читательский рендер и транспортный контракт стали независимыми callers;
  граница зафиксирована в [ADR 0023](../adr/0023-material-block-registry-package.md). Registry
  entry описывает блок один раз и не зависит от Tiptap; document-schema entry собирает из него
  ProseMirror-схему и является единственным импортёром Tiptap.
- PostgreSQL constraints владеют durable uniqueness, foreign keys, lifecycle consistency и финальным
  race arbitration.
- Application operations возвращают discriminated transport-neutral results со stable codes.
  Каждая operation экспортирует только собственный error union.
  REST отображает их в RFC 9457 Problem Details; MCP использует те же codes без HTTP vocabulary.
  Поле `type` называет code без изменений: `urn:inside:problem:<code>`, так же отвечает web BFF.
- Materials application operation владеет Prisma transaction. `expectedContentVersion` реализует
  optimistic compare-and-set; stale version возвращает conflict, blind partial retry и
  last-write-wins запрещены.
- Idempotency scope — Account + operation + key. Request fingerprint, stable result/effect и write
  сохраняются в одной transaction; повтор с тем же payload воспроизводит result, другой payload с
  тем же key возвращает mismatch. Caller повторяет uncertain request с тем же key.

### Блоки материала и запись в Markdown

`@inside/material-blocks` описывает закрытый набор блоков: абзац, заголовок (H2–H4), списки,
цитата, код, разделитель, таблица, врезка, карточка ресурса, промпт, итоги, список терминов,
ключевая мысль, изображение и файл. Новый блок: одна запись в реестре и один
компонент внешнего вида; приложения блоки не объявляют.

Нумерованный список сохраняет целочисленный `attrs.start` от Markdown-импорта через сохранение
до общей проекции и отображения в Preview и Reader (#1200). Вложенный список сохраняет своё
начало. Реестр проверяет начало как целое число от −2147483648 до 2147483647, диапазон HTML `ol.start`;
`null`, строки, дроби и числа вне диапазона отклоняются.
В проекции необязательное `ordered_list.start` задаёт начало через HTML `ol.start`; отсутствие
поля означает 1. Начало 1 не добавляет поле в проекцию. Ненумерованные списки поля не получают.

Вариантный шаг `variant` с ветками `variantOption` убран вместе с режимами прохождения (#2119,
[этап 0 интерактивных уроков](interactive-lessons-v1.md#этап-0-убрать-вариантный-шаг)). Документ
с таким блоком отклоняется как неизвестный узел.

Врезка `callout` расширяется, а не заменяется: к принятым `note`, `tip`, `warning` добавлены
`example`, `good`, `bad`, `definition`, `task`, и появилось необязательное название. Сохранённые врезки
остаются валидными без миграции: `schemaVersion` остаётся 1, а отсутствующее название не пишется
в документ. Названия видов принадлежат реестру, потому что их печатает и редактор, и читатель.

Упражнения `quiz`, `match` и `order` (#2120, запись course-studio#86) импортируются из Content
`readerBlocks` на своём месте между фрагментами Markdown одной общей схемой с возможностью пакета
`exercise-v1`; она заменила `quiz-v1` и `quiz-multiple-v1`, прежняя форма квиза отклоняется.
Сохранённые тела с прежней формой не переводятся: такой материал не открывается в редакторе,
а очистка файлов оставляет его файлы и пишет предупреждение `material_body_unreadable` (#2174).
Чинит его новый импорт из Content.
Если `readerBlocks` присутствуют, импорт не использует `markdown` для читательского тела; полный
Markdown остаётся в пакете снимком исходника. Поля и пределы упражнения задаёт раздел
«Упражнения: `exercise-v1`» контракта экспорта Content и
[спецификация интерактивных уроков](interactive-lessons-v1.md), раздел 1. У упражнения и у каждого
его варианта, строки, группы и шага есть авторский `id`; `id` упражнения уникален в материале.
Ссылки «Не знаю» требуют `github-anchors-v1` и ведут только на повествовательные заголовки этого
материала; переход `{ "kind": "step-break", "label" }` требует `step-breaks-v1`. Проверка пакета
выполняется до записи assets, неизвестная часть и неподдержанная возможность отклоняются.

Реестр `@inside/material-blocks` хранит каждое упражнение атомарным узлом своего вида с готовым
читательским содержимым в атрибуте `exercise`, а переход узлом `stepBreak` с подписью кнопки.
Редактор показывает упражнения только для чтения и сохраняет их без потерь; автор меняет их в
Content. Reader подписывает упражнения «Упражнение N из M» по порядку в уроке. Квиз показывает
ответ сразу: выбранный вариант получает зелёный или красный фон, значок и объяснение, если оно
есть (у верного варианта объяснение необязательно). Несколько верных вариантов выбираются
флажками и проверяются кнопкой «Проверить». Ответ остаётся на экране до «Ответить ещё раз»;
повтор ничего не прячет обратно. «Не знаю» есть, когда автор написал к нему ответ, и показывает
правильный ответ и ссылку для повтора. «Сопоставь» (#2123) даёт каждой строке выпадающий список
с текстом вариантов; в режиме `groups` несколько строк получают одну группу. «Проверить» доступна,
когда выбраны все строки; после проверки у каждой строки «Верно» или «Неверно» с верным ответом и
объяснение автора, а «Начать заново» очищает списки. «Расставь по порядку» показывает шаги
перемешанными по `id` упражнения, никогда в верном порядке; шаг двигают кнопками «Выше» и «Ниже»
или клавишами Alt + ↑ / ↓, без перетаскивания, и каждое перемещение объявляется экранному диктору.
После проверки шаги не на месте отмечены с их верным местом, у каждого шага объяснение;
«Ответить ещё раз» оставляет порядок читателя. Оба блока проверяются на телефоне шириной 360 px
без горизонтальной прокрутки.

Пошаговое раскрытие (#2122). Переход и упражнение с `reveal: after-answer` заканчивают часть урока;
у частей нет идентификатора, они считаются по порядку в теле. Переход показывает кнопку со своей
подписью по центру колонки. Перед кнопкой видны до трёх строк начала следующего абзаца,
если перед ним только заголовки; упражнение или видео не перескакиваются ради подсказки.
После нажатия на её месте остаётся реплика читателя справа (имя и аватар вошедшего,
«Вы» у гостя или читателя без имени), и страница плавно прокручивается к новой части. Упражнение
`after-answer` прячет текст ниже до первого ответа, верного или нет, или до «Пропустить»; «Ответить
ещё раз» и «Начать заново» ничего не прячут обратно. Сервер отдаёт урок целиком: закрытые части скрывает CSS только
при работающих скриптах, поэтому поиск и читатель без скриптов видят весь текст, а кнопок не видят.
Переключателя «Показать урок целиком» нет: урок, отмеченный читателем «Изучено», показывается
целиком без кнопок перехода, не меняя сохранённого; гость и не изучивший урок открывают его по
частям. Карточка «Финиш урока» и нижняя панель действий под уроком ждут последней части, верхняя
панель стоит всегда. Внутри курса или продукта карточка заменяет нижнюю панель: в ней «Изучено»
и «Дальше»; вне курса и у дополнительного материала нижняя панель остаётся под карточкой. Якорь заголовка,
ссылка оглавления курса, «Повторить раздел» и строка нерешённых упражнений открывают все части до
цели. Перед карточкой стоит открытая карусель «Термины урока», она тоже ждёт последней части. Число открытых частей вошедшего хранит
`ReadingActivity` в `reading_activity.lesson_opened_parts`:
`PUT /reading-activity/materials/{materialId}/opened-parts` (`recordLessonOpenedParts`) принимает
`{ openedParts }` от 1 до 1000 при праве читать урок (`access_denied`, 403) и только увеличивает
число; пакетное чтение состояний отдаёт его как `openedParts`. Гость хранит его в localStorage
(`inside.lesson-parts.v1:<materialId>`). Урок открывается на последней открытой части; число,
сохранённое для версии с другим числом переходов, ограничивается частями текущей версии.

Попытки упражнений (#2121) хранит модуль `ExerciseAttempts` в таблице
`exercise_attempts.attempts`: Account, Material, `id` упражнения, вид, отпечаток версии, ответ,
результат и время. `POST /exercise-attempts/materials/{materialId}/exercises/{exerciseId}`
(`recordExerciseAttempt`) принимает только `{ answer }`; результат и отпечаток считает сервер по
упражнению в опубликованном теле, которое Account сейчас может читать (та же проверка доступа, что
у чтения урока). Ответ имеет вид `options` (`optionIds` квиза), `matches` (`[{ rowId, choiceId }]`
«Сопоставь»), `sequence` (`stepIds` «Расставь по порядку») или `dontKnow`, если автор его
предложил; результат `correct`, `incorrect` или `dontKnow`. Ответ не того вида, с неизвестным или
повторённым пунктом, неполный или с несколькими вариантами там, где верный один, даёт
`answer_mismatch` (422); неизвестное упражнение или снятый урок `exercise_not_found` (404);
закрытый урок `access_denied` (403). Отпечаток версии (`exerciseFingerprint` из
`@inside/material-blocks`) считается из `id` вариантов, строк, групп и шагов и ключа: правка
текста его не меняет, порядок вариантов квиза тоже, порядок шагов меняет. Первая попытка Account
на версии помечена `firstForVersion` и единственна даже при одновременных проверках.
`GET /exercise-attempts/materials/{materialId}` (`readExerciseAttempts`) отдаёт последнюю попытку
Account по каждому упражнению урока. Reader восстанавливает её; если версия изменилась, прошлый
ответ показан с пометкой «Упражнение обновлено, ответь ещё раз». Заголовок карточки «Финиш урока»
несёт счёт «упражнения N из M», который ссылается на первое нерешённое; когда все решены, заголовок «Урок пройден»; решено упражнение, чья последняя попытка на
текущей версии верна. Гость отвечает так же, но ответы хранятся только в localStorage браузера
(`inside.exercise-answers.v1:<materialId>`), под упражнением предложение войти; после входа они
на аккаунт не переносятся. Попытки не дают доступа, не меняют «Изучено», прогресс курса и
Product Task.

Статистика упражнений для автора (#2124): `GET /authoring/materials/{materialId}/exercise-statistics`
(`readExerciseStatistics`, право `materials:manage`, иначе `forbidden` 403) отдаёт каждое
упражнение урока, на которое отвечали, с версиями по отпечатку от старой к новой. Для версии
считаются только первые попытки (`firstForVersion`): `respondents` (сколько Account ответили),
`firstTryCorrect`, `firstTryDontKnow` и `mostFrequentWrongAnswer`, самый частый неверный ответ
целиком с числом таких ответов. Ответы, которые значат одно и то же, считаются одним: выбранные
варианты квиза и пары «Сопоставь» сравниваются как множество, порядок «Расставь по порядку»
сравнивается как есть. При равенстве выигрывает меньший канонический текст ответа. Упражнение,
убранное из урока, сохраняет статистику. Вкладка «Статистика» редактора урока нумерует упражнения
и подписывает пункты ответа по открытому документу, отмечает версию, совпадающую с ним, как
текущую и показывает остальные как прежние.

Оценка урока (Lesson Rating, #2124) хранится модулем `LessonRatings` в таблице
`lesson_ratings.ratings`: одна текущая оценка `like` или `dislike` на Account и Material.
`PUT /lesson-ratings/materials/{materialId}` (`rateLesson`) принимает только `{ rating }` и
требует доступа к уроку, как чтение (`access_denied` 403, снятый или неизвестный урок
`material_not_found` 404); новая оценка заменяет прежнюю. `DELETE` того же адреса
(`clearLessonRating`) снимает оценку, `GET` (`readLessonRating`) отдаёт свою оценку или `null`.
`GET /authoring/materials/{materialId}/ratings` (`countLessonRatings`, право `materials:manage`)
отдаёт `{ likes, dislikes }`. Reader показывает «Как вам урок?» строкой карточки «Финиш урока»,
после последней открытой части; повторное нажатие выбранной оценки снимает её, гостю предложено войти. Оценка не
даёт доступа и не меняет чтение, прогресс и Product Task.
Поиск извлекает из упражнения только условие и вопрос. Учебный MCP возвращает упражнение целиком,
включая варианты, ключ, объяснения и ссылки, при обычной проверке доступа к body.

Обязательное текстовое поле редактируемого блока принимается как присутствующая строка, а не как непустая: автор
заполняет поля после вставки, и автосохранение черновика не должно отказывать. Адрес карточки
ресурса проверяется только когда он заполнен, и тогда он обязан быть абсолютным `https`.

Поле блока, чьё имя совпадает с настоящим HTML-атрибутом или чьё значение не строка, объявляет
собственный DOM-атрибут. Иначе оно не переживает копирование: буфер обмена восстанавливает узел из
его разметки, а не из сохранённого документа.

Запись блока в Markdown фиксируется сейчас, потому что от неё зависит будущий импорт из Obsidian;
сам импортёр в v1 не входит. Каждый блок записывается либо callout-синтаксисом Obsidian, либо
огороженным блоком кода, поэтому разбор однозначен:

| Блок | Запись |
|---|---|
| `callout` | `> [!note\|tip\|warning\|example\|success\|failure\|abstract\|todo] <название>` и тело в `>` |
| `keyPoint` | `> [!important]` с одной строкой |
| `takeaways` | `> [!summary] <заголовок>` и строки `> - <пункт>` |
| `labeledList` | `> [!terms]` и строки `> - **<метка>** <название> — <пояснение>` |
| `resourceCard` | `> [!link] <название>`, строка описания и строка адреса |
| `agentPrompt` | огороженный блок с языком `prompt` и названием в остатке строки |

Виды врезки отображаются в типы Obsidian: `good` — `success`, `bad` — `failure`, `definition` —
`abstract`, `task` — `todo`; остальные совпадают по имени. Название, совпадающее с именем вида
(`> [!todo] Задание`), в документ не пишется: читатель видит имя вида один раз. Врезки
`variant-example` и `variant-own` импорт отклоняет как неизвестные.

### Testing, enforcement and ADR timing

- Pure Material и internal `MaterialBody` rules покрываются unit tests. Application integration tests идут
  через capability public interface и real PostgreSQL; отдельно проверяются migrations,
  constraints, transaction rollback, idempotency и concurrency. Transport adapters имеют thin
  mapping tests; journey E2E добавляются с реальными surfaces.
- По мере появления owning capabilities membership evidence ingestion, provider reconciliation и callbacks получают
  concurrency, idempotency, stale-state и failure-path tests в том же repeatable setup.
- Testcontainers PostgreSQL обеспечивает integration lifecycle: один container на integration run
  с isolation, сохраняющей real commit/rollback и multiple-connection semantics. Capability
  acceptance tests проходят через public interfaces и реальные migrations.
- Platform-local strict TypeScript, type-aware Oxlint, frontend/backend import guardrails и Prisma
  schema mapping checks являются обязательной частью `pnpm check`.
- Для engineering choices #27 не создаёт ADR и отдельные prototype/proof tickets. #30 фиксирует
  exact versions, types, SQL и test isolation в required implementation brief и доказывает их
  retained vertical slice и tests. Focused ADR добавляется в тот же PR только при реально
  обнаруженном hard-to-reverse, non-obvious trade-off.

## Processes и capability modules

| Process | Responsibility | Не владеет |
|---|---|---|
| `web` | SSR/RSC там, где нужен публичный document; client-owned workspaces и mutations; BFF session и coarse access states | Product Access policy, provider secrets, direct database access |
| `api` | REST/OpenAPI adapters, identity mapping, uploads/callbacks и application commands | route-local domain rules |
| `<capability>-worker` | конкретные durable projection, reconciliation или provider jobs | generic job graph, отдельная domain model или write path |
| `mcp` | authenticated tools/resources поверх application interfaces | SQL или human identity |

Entry points вызывают одни application use cases и не создают параллельные rule sets.

| Module | Малый interface | Owned facts |
|---|---|---|
| `Accounts` | establish/resolve trusted Logto identity в local Account и проверить exact permission | Account mapping, email fingerprint, permissions и redacted audit |
| `AccountProfiles` | управлять owner-only Profile state/avatar и вернуть разрешённое активное имя автора сдачи | display name/bio, opaque public Profile/avatar identity, rendition lifecycle, visibility, optimistic version и redacted audit |
| `Materials` | `MaterialAuthoring` создаёт и full-state-save-ит current Material; reader возвращает published current state | content/metadata, publication/access state, content version, author policy, internal body schemas, safe public/search projections |
| `ContentLibrary` | читать bounded Home, единый catalog, search и Topic/Product navigation | current published projections, ranking, filtered facets и bounded Product previews |
| [`ContentAccess`](content-access-authorization-v1.md) | batch `checkAvailabilityMany` для presentation и single `authorize` для protected delivery | provider-neutral policy, requirements/grants и reason codes |
| `Products` | управлять Product, каталогом, программой, главами, attachments и темами курса | Product identity, publication/archive, placements, Product topics и composition versions |
| `AccountRights` | выдать, отозвать или явно восстановить lifetime Product Access | одно право Account/Product, основания и журнал действий |
| `Assets` | начать/finalize upload, связать с current Material и ограничить delivery | Asset identity, readiness и immutable resource references |
| `Videos` | upload, status, reconcile, bind и authorize playback | local Video identity и Kinescope mapping/status |
| `ReadingActivity` | установить manual read/unread, пакетно читать состояния и private recent opens, сохранить открытые части пошагового урока | Account-to-Material state и atomic transition history; не content access/analytics |
| `ExerciseAttempts` | проверить ответ на упражнение и записать попытку, прочитать последние попытки Account в уроке, посчитать для автора статистику первых попыток по версиям | Exercise Attempts: ответ, результат, отпечаток версии и первая попытка на версии; не доступ и не прогресс |
| `LessonRatings` | поставить, изменить, снять и прочитать оценку урока Account, посчитать лайки и дизлайки для автора | Lesson Ratings: текущий лайк или дизлайк Account на Material; не доступ и не прогресс |
| `Glossary` | записать термины пакета по идентификатору, найти термины по идентификаторам и по вводящему уроку ([Словарь](#словарь)) | Glossary Terms: идентификатор, названия, короткое и полное определение, source ID вводящего урока |

Transaction semantics принадлежат единому
[write atomicity contract](#validation-results-and-write-atomicity), а verification seams —
[testing contract](#testing-enforcement-and-adr-timing). External systems получают narrow internal
ports и test adapters. Generic
multi-provider abstraction появляется только со вторым реальным adapter; `ContentAccess` является
provider-neutral потому, что его policy используют несколько delivery callers.
`AccountProfiles` не расширяет `Accounts`: private Account presentation вызывает owner-only
Profile operations, а автор сдачи получает только разрешённое активное имя. Interfaces имеют
независимые authorization и view contracts и не разделяют sensitive fields.

## Logical model и cardinalities

Physical tables, indexes и package paths определяются в production implementation. Logical
entities и invariants v1:

| Entity | Cardinality / invariant |
|---|---|
| `Account` | одна local human identity; unique Logto issuer + subject; 0..1 Telegram link; permissions принадлежат Platform |
| `AccountProfile` | 0..1 projection на Account; required mutable non-unique display name, optional bio, opaque public ID, optional current ProfileAvatar, `active | disabled`, optimistic version; owner-only и никогда не authorization input |
| `ProfileAvatar` | принадлежит одному AccountProfile; immutable normalized square WebP renditions 160/320/640, current или orphan после replace/remove; никогда не identity, Membership или authorization input |
| `Material` | stable identity; one mutable body/metadata/access; `draft | published | unpublished`; monotonically increasing content version |
| `Topic` | Material имеет ровно один Topic; dictionary одноуровневый |
| `Format` | Material имеет ровно один Format; это primary consumption mode, не Asset kind |
| `Tag` | Material имеет 0..N Tags; managed dictionary поддерживает rename/merge без synonyms-duplicates |
| `Product` | имеет уникальный каталог Materials, отдельную программу и главы |
| `ProductMembership` | уникальная пара Product/Material в каталоге; не задаёт порядок программы |
| `ProgrammePlacement` | стабильное место каталожного Material в программе Product; один Material может повторяться; chapter и nullable stepGroup принадлежат placement |
| `ChapterAttachment` | упорядоченная ссылка главы на каталожный Material вне обязательной программы |
| `ProductTopic` | принадлежит ровно одному Product; стабильный идентификатор, name, короткое описание и ordinal; группирует каталожные Materials, каждый Material входит не больше чем в одну тему своего Product; не глобальный `Topic` ([Product topics](#product-topics)) |
| `ProductChapter` | принадлежит ровно одному Product; стабильный идентификатор, name, авторское описание и ordinal внутри Product; владеет непрерывным участком основного маршрута и не хранит копии материалов |
| `ContentCover` | принадлежит ровно одному Material, Topic или Product; current cover не переиспользуется между owners; только normalized public WebP renditions, original/key/checksum не входят в read contract |
| `MaterialAsset` | принадлежит ровно одному Material; current MaterialBody ссылается на 0..N immutable ready MaterialAssets; `pending | processing | ready | failed` |
| `Video` | local identity с одним Kinescope provider mapping; current Material ссылается на 0..1 primary Video вне body |
| `ExternalLink` | typed label + normalized URL; current Material содержит 0..N links |
| `NavigationPage` | editorial content и curated/query links; Roadmap использует эту роль |
| `ProductAccess` | одно lifetime право на пару Account/Product, с отдельной историей оснований и действий; отзыв требует явного восстановления |
| `ReadingState` | не более одного current state на пару Account/Material |

`Material` содержит current application-owned versioned document, metadata и local Asset/Video
references. `contentVersion` является concurrency/binding token, а не исторической редакцией.
HTML, React tree, search text, signed URLs, provider tokens и editor state являются производными
или ephemeral. Для Material authoring Platform не хранит старые bodies, restore history или durable mutation journal;
это не ограничивает отдельную историю ReadingActivity.

Publication lifecycle finite: never-published `draft` скрыт и может быть hard-deleted; `published`
видим; `unpublished` раньше был видим, теперь скрыт и сохраняет identity/ReadingState. Slug можно
менять только до первой публикации. Direct public read `draft | unpublished` возвращает `404`.

Topic, Tag и Product создаются по мере реального authoring; результаты аудита служат
fixtures, а не заранее заданной ontology. Format определён в домене ровно тремя значениями:
`video` — «Видео», `guide` — «Гайд», `note` — «Заметка». Материал хранит выбранное значение;
отдельной таблицы Format и управления форматами в редакторе нет. Для v1 подтверждены роли:

- «Создание Platform Inside», Product с явной программой;
- Roadmap — `NavigationPage`;
- Library — generated view над Materials, не отдельная entity или duplicated content store;
- material-specific Telegram discussion relation отсутствует.

Public Material projection содержит author-controlled title, description, cover, author, taxonomy,
Products и `publishedAt`, но не closed body, body-linked resource locator или delivery credential.
Published membership projection доступна Library/internal search и external indexing с замком.
Published body читается только для current `published` state; draft/unpublished недоступны через
обычные read/download/play paths.

### Source heading anchors

Reader and Task c use the Content anchor contract: visible heading text in lowercase, punctuation removed,
spaces replaced by hyphens, and collision-aware `-1`, `-2` suffixes. Unicode letters and numbers,
underscores and hyphens remain. One document owns allocation across nested headings; code examples
create no headings. Import preserves fragments in local Material and Task links, including same-page
links. Both pages use the shared document renderer.
The body scrolls to the matching heading after it arrives. An unknown fragment opens the page from
the top without an error. Legacy `material-section-*` addresses remain aliases unless a source
heading occupies that exact name. The owner chose Content source priority for this ambiguous
address on 2026-10-08; non-colliding legacy addresses remain valid. Access checks still decide
whether the body is available. The application skip link has a separate address so a source
heading named Content keeps its own anchor. Task service sections receive a separate address when
a source heading occupies their usual name; their navigation and accessible labels follow that address.
[#1179](https://github.com/sachkov-inside/platform/issues/1179) owns the implementation and Task c
integration with #1194; author acceptance on real Content chapters belongs to Content #56.

### Series step sequences

`ProgrammePlacement.stepGroup` is a nullable exact label after ECMAScript `trim()`, 1–120 UTF-16 code
units. Identical case-sensitive labels connect programme placements within that Product only.
Explicit placements own order, chapter and label independently of catalogue membership. Published
projections include only published Materials; draft-only labels and entries never enter public step metadata. Public cards do not display separate step labels or counts; authoring retains these assignments.
Reader outside checked programme context keeps its existing collection return controls. Available
Materials show matching return, bookmark and study panels before the title and after the text.
The article has no automatic contents disclosure. Both panels share saved state, pending commands and failure handling.
Standalone panels align bookmark and study actions to the right on desktop and phones. When the
source is Home, the header omits the redundant Home breadcrumb. A locked Material with a known
Product membership links «Приобрести курс» to that Product's checkout while the Product is sold to
this reader, and «Получить доступ» to the Product landing otherwise, including before an offer is
available (owner decision 29.10.2026, #1647). A free Material read inside its checked Product
programme has no purchase call at its end: the owner removed the «Бесплатно» / «Приобрести курс» /
«Подробнее о курсе» row from every chapter and lesson for now (owner decision 20.11.2026).
Within a checked Product,
Reader and Product Task share Course B: a 272 px chapter rail and a named previous/next footer.
The Material's bottom actions follow any practice workspace and precede course navigation.
Its header uses the authored chapter ordinal and per-chapter mixed position/count.
A primary Material receives its course frame from explicit membership in an actual Product chapter.
A supplementary Material opened from a primary lesson or Task keeps that originating step as its course anchor.
The displayed document, primary course anchor and browser return entry remain distinct values.
An `anchor=material:<slug>` or `anchor=task:<code>` query accompanies the existing validated programme `from`.
The server validates the displayed Material's Product membership and the anchor's primary membership and availability.
A valid anchor supplies the sidebar and mobile programme, without adding the supplementary document to chapters,
counts, progress or previous/next. Only the open document is highlighted, in «Дополнительные материалы»
(owner 2026-11-14): the originating step loses the accent and `aria-current` and stays a plain link back
with the same saved progress marker as other steps and the caption «вы пришли отсюда». The rail and the
programme sheet scroll to that step, the lesson dock reads «Дополнительный материал», and breadcrumbs
name the open document.
Sidebar step markers show the reader's saved progress, not position (#1854, owner 2026-10-30): a check
marks a Material marked as studied or a submitted Task, an empty ring an unpassed step, and a neutral line
joins the markers. Studied titles are muted. Only the current step uses the accent: an accent dot and a
tinted row. A signed-in chapter header shows a thin bar and «N из M» over its rows. Guests and
unloaded or failed marks show neutral dots and no counts; a saved submission still shows its check.
The chapter switch titles its list «Выберите главу» with chapter and course counts; each row shows its
number and «N/M», a complete chapter adds a check and the reading chapter is tinted. Browsing another
chapter shows «Вы читаете главу N» with «К текущему шагу».
Rail text uses 16 px. Prose uses 16 px below 80rem and 18 px above, with 15 px phone prose.
The programme sheet repeats the desktop rail content and chapter switch.
Below 64rem, the floating lesson dock opens the bottom programme sheet (#1854, owner 2026-10-30):
previous and next sit on light round buttons, and the dark centre names «Программа» with a list icon,
an upward chevron and either «Пройдено N из M» or the chapter and step position.
Mobile bottom navigation, including programme bars and sticky programme links, uses no backdrop blur.
From 48rem to below 64rem, tablets use the same dock and sheet; there is no top programme button.
At 64rem and above, the chapter rail stays visible. Tablet and desktop retain the named previous/next footer.
The supplementary footer returns to the originating lesson or Task; it does not offer primary-step arrows.
Nested supplementary links retain the anchor. Selecting a primary step ends supplementary browsing.
A body link to a primary step of the same Product, from a lesson, a Material opened for reference or a
supplementary document, opens that step without the anchor: the rail and programme sheet select it in
its own chapter with its position and previous/next.
A direct link without a valid anchor shows the course navigation without a step number when the material has one course.
For a material of several courses, the direct link uses standalone Reader with the Home return.
Chapter selection lists actual chapters only, without a synthetic Materials chapter.

Teaching pages use visible hierarchical breadcrumbs: catalogue, Product, programme, Materials and Tasks.
Long breadcrumb names truncate with an ellipsis; the full name remains available in the title and accessible text.
A course document shows Product, chapter and current document. A supplementary document opened from a
Task also includes that originating Task. From a primary lesson, omit the generic Lesson breadcrumb:
show Product, chapter and the open Material. Intermediate supplementary documents belong to browser history,
not to breadcrumbs.
Breadcrumbs use a named navigation landmark and identify the current page. They wrap on narrow screens.
Profile, checkout, authoring and Home do not gain breadcrumbs through this change.

Course and anchor survive reload in the URL. Scroll positions and the selected sidebar chapter belong to a
browser history entry, stored per tab under that entry's opaque identity.
Back traverses document history. Explicit return opens the originating entry's exact URL and restores its view
when available. Reload preserves the course anchor; absent history, blocked storage or a new tab use a safe
route fallback. No global last-course preference or cross-tab navigation state is used.
Each Product has a catalogue of references to global Materials. Catalogue membership grants no additional
access by itself. Programme placements independently reference catalogue members with stable placement IDs.
The same Material may appear multiple times within or across chapters; its body and studied mark remain shared.
Chapter attachments are ordered references to catalogue members outside the mandatory programme. They can also
reference programme Materials. The sidebar shows the current chapter's “Дополнительные материалы”, not the
entire catalogue. Lists of more than three attachments initially show the first three and offer a control to
show or hide the rest. An active reference remains reachable while retaining its originating lesson context.
The programme shows attachments beside their chapter, and its Materials tab shows the complete catalogue.
No navigation rule selects Materials by slug. Project and Brief are ordinary first-chapter attachments.
Counts derive from programme placements; progress counts distinct programme Materials. Attachments do not
add mandatory steps. Existing reading-state records remain intact.
Authoring composition accepts optional programmePlacements and chapter supplementaryMaterialIds. Omitted
attachment fields preserve links; an empty list clears them. Platform's chapter attachment operation updates
only attachment links, including for source-owned Products. Source originals and programme remain source-owned.
The public feed shows a published Material only when the author set `inFeed`, its access is `free` and no
Product holds it ([ADR 0043](../adr/0043-feed-holds-explicitly-placed-materials.md)). `inFeed` defaults to
`false`; Save, source import and package v3 accept it, and an omitted value keeps the current choice. Save
rejects `inFeed: true` on a closed Material or a Product lesson with `feed_requires_public_material` and
clears the choice when the same Save adds the Material to a Product. The feed query checks all three
conditions itself. Search and the catalogue ignore the choice. Current Sourcev2 has no `showInFeed` field.
Original Sourcev1 values survive only in historical records and exact receipt decoding; they cannot place
Materials in the feed or block Product catalogue removal.
An anchored reference keeps the originating chapter, marks the originating step only as the way back, highlights the active document alone,
and restores the originating lesson through its return links. A programme entry without an origin
retains the course frame without claiming a curricular position. A standalone Material URL without
course context remains standalone; authored read links and artifact download links remain valid.
The supplementary Materials catalogue, its contents and resource links remain available.
Standalone Reader keeps the normal application legal footer. Common navigation rows make no personal access
claims from guest composition; target-page access gates remain authoritative. The mixed reading sequence places chapter tasks after their MaterialId anchors,
with missing anchors at the chapter start. Empty chapters and task-only products remain visible.
The sequence preserves authored Material order and keeps Material ordinals, progress and counts independent.
Reader preserves explicit validated `from` for confirmed Product membership independently of chapter navigation.
Without an explicit source, a sole Product membership supplies the programme return; multiple memberships never select an arbitrary Product.
Prose links use the semantic action color, a persistent underline, a stronger hover underline and a visible keyboard focus outline in all themes.
One authored link stays one anchor in Reader and Preview, even when its text mixes words and inline code: one focus stop and one accessible name.
Task uses its known Product slug; composition/history failures do not hide authorized requirements or close submission.
Guest composition stays in public cache; personal availability/history stays request-owned.
Pending/access states reserve the same course frame; standalone fallback, mode variants and protected assets remain intact.
Mobile offers the full programme through a dialog. Sidebar rows and custom chapter selection use constant 400
weight and quiet text-only hover; selected state remains semantic and keyboard-accessible (#1414).

The Product list connects every overall ordinal with one dashed rail, first marker to last marker.
All formats use the ordinal marker, replaced by the saved reading check for studied materials.
Pagination and continuation follow [personal-home.md](personal-home.md). The visible “Маршрут”
heading, step labels, Topic and redundant reading/access/continuation captions are omitted.
The current Material keeps its visual highlight; inaccessible covers remain blurred with a lock.

On wide screens the centered Product page is capped at 1040 px. Equal-height rows use 16:9 covers,
a two-line title and an optional one-line published summary. On narrow screens the cover is square
and summaries are hidden. Format labels and video duration follow the lesson-row rule in
[Страница руководства](#страница-руководства). Enlarged text permits taller rows.
The presentation neither invents descriptions nor reads body content for previews.

Material covers use the existing upload/replace/remove lifecycle. Landscape 16:9 source images
are recommended; backend renditions preserve composition and aspect ratio. Public images use
centered cover fitting: widescreen containers show the full 16:9 image; square containers crop the
sides without distortion. Material authoring previews both shapes before and after replacement.

`reorderProduct` / REST `PUT /authoring/products/:productId/order` /
MCP `product_save_composition` accept optional `stepGroups: Record<MaterialId, string>` alongside
`orderedMaterialIds`. Every key must belong to that submitted composition. Omission preserves labels
for surviving members (legacy-client compatibility); `{}` clears them; a supplied map replaces all
assignments. New members without an assignment have no label. The optimistic `orderVersion` covers
both the composition order and its labels. Full-state Material Save preserves labels for retained
programme placements; removing then re-adding a catalogue member does not restore removed placements.

Current Git authoring uses the versioned package contract in [the authoring tooling](../../tools/authoring/README.md).
It resolves source identities to Product/Material UUIDs before canonical composition writes.
Original package bytes and fingerprints remain historical evidence.

### Product chapters

Глава — необязательная именованная часть основного маршрута Product. Она имеет стабильный
идентификатор, поэтому переименование не теряет её тождество при повторном сохранении или импорте.
`name` — точная строка после `trim()`, 1–120 UTF-16 code units. `summary` — авторское описание
после `trim()`, до 4000 UTF-16 code units; пустая строка означает отсутствие описания. Оно
сохраняет текст авторской базы без потерь и читателю показывается на странице продукта
руководства как обзор программы. Порядок глав задаётся их позицией в сохранённом списке.

Глава не владеет материалами. `ProgrammePlacement.chapterId` связывает конкретное место
каталожного Material с главой того же Product. Один Material может иметь несколько мест в разных
главах. Удаление главы отвязывает её места и сохраняет Material и каталог. Плоский Product без глав,
места без главы и пустые главы допустимы. Дополнительные ссылки главы хранятся отдельно в attachments.

В главе могут стоять задания (Product Task). Они не входят в основной маршрут: программа показывает
каждое после названного автором материала той же главы или в начале главы, без номера урока
([Product Task page and programme](#product-task-page-and-programme-947)).

The Reader sidebar labels each Task «Задание N» above its unchanged title. N follows the authored
Task order within its chapter and restarts at 1 in each chapter. Lesson placement does not change
these labels. The compact programme panel uses the same labels. This is presentation metadata;
canonical Task titles, Material ordinals, current selection and progress remain unchanged.

Материалы одной главы занимают один непрерывный участок основного маршрута, а главы, в которых
есть материалы, следуют объявленному порядку глав. Нарушение возвращает `invalid_reference` с
кодами `product_chapter_not_continuous` или `product_chapter_out_of_order`; ссылка на неизвестную главу
даёт `product_chapter_not_found`, а попытка занять главу другого Product — `product_chapter_claimed`.

`reorderProduct` / REST `PUT /authoring/products/:productId/order` / MCP `product_save_composition`
принимают необязательные `chapters`, `chapterAssignments` и `programmePlacements` рядом с
`orderedMaterialIds`. Последнее поле задаёт полный каталог, а явные placements задают программу
с собственными стабильными IDs и повторными местами Material. `chapters`
— полный упорядоченный список глав; отсутствующая в нём глава удаляется, отсутствие поля сохраняет
текущие главы. `chapterAssignments` задаёт размещение сохранённых мест по Material; отсутствие поля сохраняет
размещение уцелевших материалов, а `{}` снимает все. Optimistic `orderVersion` покрывает порядок
материалов, метки последовательностей, состав и содержимое глав, поэтому конкурентное
переименование главы отклоняется как `stale_product_order`. Явные `programmePlacements` задают chapter и stepGroup каждого места. Material Save
сохраняет уцелевшие места; удаление из каталога удаляет его места и attachments, повторное
добавление не восстанавливает их автоматически.

Архивное руководство ведёт себя как и прежде: главы можно создавать, переименовывать,
переставлять и удалять, а размещать в них — только материалы, которые уже входят в состав. Новый
материал по-прежнему отклоняется как `product_archived`.

Материал, перенесённый из источника, и материал, созданный в редакторе, не смешиваются в одном
составе (#841). Добавление материала с другой принадлежностью возвращает `invalid_reference` с
кодом `material_source_mismatch` и путём `/orderedMaterialIds/<n>` для reorder или
`/metadata/productIds/<n>` для Create/Save; снятие membership в Save указывает `/metadata/productIds`. Редактор называет автору этот
материал. Запись состава перенесённого Product через редактор остаётся `forbidden`; редактор
отличает этот отказ от завершившейся сессии и не предлагает войти заново.

Страница перенесённого Product в редакторе такую запись не отправляет (#844, решение владельца
02.10.2026). Product с непустым `sourceId` она показывает для чтения: название, описание, блок
«О продукте» и состав выводятся текстом, действия архива нет. Backend отклоняет как `forbidden` обычную правку импортированного Material или Product,
включая введение, обложку, артефакты и состав. `content-write-policy` в Materials владеет правилом:
операции проверяют принадлежность отдельно от прав Account. Изменение чужого объекта даёт
`forbidden`; несовместимое размещение материала даёт `invalid_reference/material_source_mismatch`.
Архив импортированного Product меняет Platform через `setContentCollectionArchive` (REST/MCP),
с проверкой версии; импорт этого полномочия не получает (#845, решение 08.10.2026).
Закрепление на Главной остаётся действием Platform. Страница продукта из #844 по-прежнему
не предлагает архив: решение #845 добавляет API/MCP, но не меняет её интерфейс.

Локальный идентификатор главы в авторском пакете (`chapters[].id`) не является идентификатором
главы Platform. Импорт разрешает его в постоянный Platform ID и хранит соответствие так же, как
для Material; сам импорт поставляет отдельная задача.

Решением владельца 10.09.2026 страница руководства не показывает отдельное оглавление: читатель
листает маршрут и видит главы прямо в нём. Тем же решением состав делится на переключаемые части —
«Программа» содержит главы, отдельная часть содержит материалы вне глав, — и части остаются
расширяемым списком, куда добавляются артефакты и дополнительные материалы. Нумерация материалов
сплошная внутри выбранной части. Руководство без глав показывает неразделённый список внутри вкладки «Программа»;
остальные вкладки сохраняют свои пустые состояния. Решением владельца 15.09.2026 программа без глав показывается непрерывным списком: следующие
уроки добавляются при приближении к концу, без замены уже показанных. Доступна кнопка
«Показать ещё уроки» для клавиатуры и браузера без IntersectionObserver. Переключение части
начинает список с начала. Возврат из Reader восстанавливает урок по `at`; старые ссылки `page`
сохраняют совместимость. Состав уже получен целиком; это постепенное отображение на клиенте,
серверный cursor API этим изменением не вводится. Программа с главами показывает главы плитками,
а уроки главы в её окне ([главы плитками](#главы-плитками)); у неё возврат по `at` открывает окно
главы урока, а ссылка `page` ничего не восстанавливает.

Глава в маршруте представлена плиткой с номером главы и названием ([главы плитками](#главы-плитками)). Глава без
опубликованных материалов остаётся видимой и отмечена как готовящаяся, в том числе когда в
руководстве ещё нет ни одного опубликованного материала. Решением владельца 10.09.2026 авторское
описание главы читателю не выводится и не входит в публичный каталог: объяснение главы становится
её первым материалом. Описание остаётся в хранении, authoring API, MCP и редакторе, чтобы импорт
переносил авторский текст без потерь.

Как и метка последовательности, глава берётся из current membership: перенос опубликованного
материала между главами меняет группировку опубликованного маршрута сразу. Сам состав маршрута
по-прежнему определяется публикацией, поэтому черновики и неопубликованные материалы в него не
попадают. Прогресс «N из M» считает тот же состав, что показывает программа, и от группировки по
главам не меняется ([ADR 0033](https://github.com/sachkov-inside/platform/blob/0d60a4da243edd8ba19b92f99394e58586d0b7d9/docs/adr/0033-product-tariff-payment-model.md),
[#1050](https://github.com/sachkov-inside/platform/issues/1050)).

Materials читает главы, текущие привязки и опубликованный маршрут одним снимком в
`shared/product-composition.ts`. Программа, прогресс, продолжение, `ProductDirectory` и `ProductOutlines`
используют этот состав. `ProductDirectory` сохраняет черновые привязки для импорта заданий,
но помечает материал опубликованным только при наличии его в опубликованном маршруте.
Поэтому размещение задания и отчёт воронки считают материалы тех же глав, что программа.
Архивную программу, прогресс и материалы читает только Account с доступом к продукту; гость и
Account без права получают «не найдено». `ContentAccess` применяет это правило также к файлам
и видео материалов, которые входят только в архивные продукты. Ответы держателю не попадают
в общий кеш. Web после гостевого «не найдено» читает продукт и программу в личной части запроса ([ADR 0033](https://github.com/sachkov-inside/platform/blob/0d60a4da243edd8ba19b92f99394e58586d0b7d9/docs/adr/0033-product-tariff-payment-model.md)).

### Product topics

Тема курса (Product Topic) группирует материалы каталога одного Product для читателя (#2022).
Это не глобальный `Topic` из словаря и не глава программы: тема не меняет каталог, программу,
нумерацию, прогресс и исходники. У Product упорядоченный список тем. Тема имеет стабильный
идентификатор, который задаёт автор, как у главы. `name` после `trim()` занимает 1–120 UTF-16 code
units, `summary` после `trim()` до 300; пустая строка означает отсутствие описания. Материал
каталога входит не больше чем в одну тему своего Product; материал без темы допустим, пустая тема
тоже. Порядок материалов внутри темы не хранится: чтение отдаёт их в порядке каталога.

`updateProductTopics` / REST `PUT /authoring/products/:productId/topics`
(`updateAuthoringProductTopics`) / MCP `product_set_topics` принимают
`{ expectedOrderVersion, topics: [{ id, name, summary, materialIds }] }` и атомарно, под
блокировкой Product, заменяют весь список тем и их материалы. Тема, которой нет в списке,
удаляется, а её материалы остаются в каталоге без темы. Ограничения: не больше 50 тем, уникальные
`id`, не больше 1000 `materialIds` во всех темах вместе; нарушение формы даёт `invalid_content`.
Материал вне каталога даёт `invalid_reference` с кодом `product_topic_material_not_in_product`,
повтор материала в той же или другой теме даёт `product_topic_material_claimed` (путь
`/topics/<n>/materialIds/<m>`), идентификатор темы другого Product даёт `product_topic_claimed`
(`/topics/<n>/id`). Ответ совпадает с ответом attachments: `{ productId, orderVersion }`.
Как и attachments, операция доступна для импортированного и архивного Product.

Optimistic `orderVersion` покрывает и темы, поэтому правка тем делает устаревшей параллельную
запись состава (`stale_product_order`), и наоборот. Product без тем сохраняет прежнее значение
версии. `loadProductOrder`, REST `GET /authoring/products/:productId/order` и MCP
`product_load_composition` возвращают `topics: [{ id, name, summary, materialIds }]` в порядке
автора. Запись состава (`reorderProduct`, импорт, Material Save) сохраняет привязку материалов,
которые остались в каталоге; материал, покинувший каталог, теряет привязку вместе с membership.

Страница продукта `GET /library/products/:slug` (`readPublishedProduct`) возвращает
`catalogueTopics: [{ id, name, summary, materialIds }]`: все темы в порядке автора, включая
пустые, а в `materialIds` только опубликованные материалы темы в порядке каталога. Поле не
называется `topics`, потому что `topics` той же страницы перечисляет глобальные Topics. Страницы
Topic и связанных материалов поле не получают.

Темы курса приходят и из Course Studio вместе с релизом (`product-topics-v1`). Product пакета
может нести `topics: [{ sourceId, title, summary, materialIds }]` с source IDs материалов своего
Product. Без поля релиз темы цели не трогает; список, даже пустой, задаёт все темы. Идентификатор
темы выводится из `sourceNamespace`, Product и `sourceId` темы с частью `topic`, поэтому он не
совпадает с идентификатором главы. Предпросмотр показывает `topicListChange` и `topicChanges`
и запоминает темы цели; apply останавливается, если перед записью состава темы уже другие. После
записи состава apply вызывает `PUT /authoring/products/:productId/topics` с `orderVersion` из её
ответа, только если темы отличаются. Оболочка `product-shell` и пакет `contentOnly` тем не несут.

Дорожная карта курса (#2141) хранится у Product отдельной записью: дата обновления `updatedOn`
и для глав статус `done`, `writing` или `planned`, а у главы в работе ещё и список неопубликованных
уроков `upcomingLessons: [{ title, state }]` с состоянием `writing` («пишется») или `soon`
(«скоро»). `GET` и `PUT /authoring/products/:productId/roadmap` читают и целиком заменяют её,
`null` удаляет. Запись не входит в `orderVersion` и разрешена для импортированных и архивных
Products, как темы. Course Studio передаёт её полем `roadmap` в Product пакета
(`product-roadmap-v1`, главы названы своими `sourceId`); без поля релиз дорожную карту цели не
трогает. Предпросмотр показывает `roadmapChange`, apply пишет её после состава, только если она
отличается. Оболочка `product-shell` дорожную карту несёт, пакет `contentOnly` нет. Страница
продукта получает у глав `roadmapStatus` и `upcomingLessons`, у продукта `roadmapUpdatedOn`.
### Словарь

Словарь (Glossary) хранит термины курсов в модуле `Glossary`, отдельно от материалов (#2126,
спецификация [«Интерактивные уроки v1»](interactive-lessons-v1.md)). Термин имеет постоянный
`id` (slug `^[a-z0-9]+(-[a-z0-9]+)*$`, до 120 символов), `title` и необязательный `englishTitle`
(1–120 после `trim()`), `shortDefinition` (1–300), `fullDefinition` (1–4000, простой текст,
пустая строка разделяет абзацы) и `introducedInSourceId`: source ID урока, который вводит термин,
`<sourceNamespace>:<sourceId>`, или `null`. Словарь один на платформу: идентификатор термина
уникален во всех курсах.

Тело урока ссылается на термин двумя способами. Упоминание: ссылка с `href` `term:<id>`; приём тела
проверяет только форму идентификатора. Карточка: блок `termDefinition` с атрибутом `termId`
(отображение `term_definition`), текста в теле у неё нет. Поиск видит текст упоминания и не видит
карточку. Чтение опубликованного урока (`readPublishedMaterial`) оставляет ссылку `term:` только у
первого упоминания каждого термина в порядке документа, остальные отдаёт обычным текстом, и
возвращает `glossaryTerms: [{ id, title, englishTitle, shortDefinition, fullDefinition }]` для
терминов, которые тело упоминает или показывает карточкой. Определения читаются из словаря вместе
с телом, поэтому исправленное определение видно во всех уроках без перепубликации. Термина нет в
словаре: Web показывает упоминание обычным текстом и не рисует карточку.

«Термины урока» (#2127): чтение урока возвращает и `lessonTerms` той же формы: термины,
у которых `introducedInSourceId` равен source ID этого урока, сначала в порядке первого упоминания
в теле, затем по `id`. Урок без source ID терминов урока не имеет. Web показывает их каруселью
карточек (термин на лицевой стороне, короткое определение на обороте) одинаково гостю и вошедшему;
карусель ничего не сохраняет (поправка владельца 14.11.2026 убрала отметки «знаю» и «повторить»).

Словарь курса (#2127): `GET /library/products/{slug}/glossary` (`readCourseGlossary`) отдаёт
`{ product: { slug, name }, terms: [{ id, title, englishTitle, shortDefinition, fullDefinition,
lesson: { slug, title } }] }`. Термин попадает в ответ, только когда его вводит опубликованный урок
этого Product и читатель может этот урок открыть (та же проверка доступа, что у чтения урока):
закрытый урок не раскрывает определений, термины уроков вне курса и термины без вводящего урока в
ответ не входят. Термины идут по `title` в русском порядке. Ответ зависит от читателя: ответ
вошедшему в общий кеш не попадает. Web показывает его на `/products/{slug}/glossary`; карточка
термина имеет якорь `term-<id>`. «Подробнее» подсказки урока внутри курса ведёт на карточку, только
если этот ответ содержит термин; иначе подсказка раскрывает определение на месте. Урок из общего
кеша решает это по гостевому ответу (тоже из общего кеша), личная часть урока по ответу читателю.

REST `GET /authoring/glossary` (`listAuthoringGlossaryTerms`) отдаёт весь словарь,
`PUT /authoring/glossary/terms` (`upsertAuthoringGlossaryTerms`) принимает `{ terms }` и атомарно
создаёт или обновляет каждый термин списка по `id`; термины вне списка остаются как есть, удаления
нет. Ответ `{ created, updated, unchanged }`. Оба доступны Account с `materials:manage`. Повтор
`id` или нарушение формы дают `invalid_glossary` (422).

Термины приходят из Course Studio с возможностью `glossary-v1` в форме course-studio#88. Пакет
может нести на верхнем уровне `glossaryTerms: [{ sourceId, title, englishTitle, shortDefinition,
fullDefinition, introducedInMaterialId }]`: `sourceId` это `id` термина, `introducedInMaterialId`
это source ID материала (возможно, вне пакета) или `null`. Пакет несёт только термины, которые его
материалы упоминают или вводят, поэтому термин вне пакета у цели не меняется. Markdown оставляет
`[текст](term:<id>)` ссылкой `term:<id>` и превращает пустую врезку `> [!definition] term:<id>` в
`termDefinition`; врезка с текстом или неверным идентификатором отклоняется. Упоминание требует
`glossary-v1`, и каждое упоминание и карточка должны называть термин из `glossaryTerms` того же
пакета. После проверки всех тел перенос сравнивает термины пакета с терминами цели и отправляет в
`PUT /authoring/glossary/terms` только отличающиеся; отчёт переноса содержит `glossary`.

### Страница руководства

Страница продукта строится из данных Product, а не из кода (решение владельца 17.09.2026,
[ADR 0026](../adr/0026-guide-page-from-source-data.md)). `Product` хранит `presentation` — имя
оформления из реестра в коде (`default`, `ai-first-process`) — и `page`: необязательную подпись
карточки Главной (`card`) и упорядоченные типизированные блоки описания (`hero`, `cards`, `text`,
`steps`, `list`, `trial`). Блок имеет устойчивый `id`, по которому оформление узнаёт знакомый блок и добавляет ему свою
иллюстрацию; внутри блока иллюстрации и значки идут по порядку пунктов. Пустая строка означает
ненаписанное поле. Границы описания: до 16 блоков, число пунктов в блоке не ограничено, короткое поле до 200,
длинное до 4000 символов после `trim()`, всё описание до 32 КиБ; заголовок страницы один, поэтому
вводный блок `hero` не повторяется, а подстановками считаются только `{access_term}` и
`{support_term}`. Описание, которое не проходит схему выпуска, читателю не показывается, отмечается
в редакторском списке как `pageRejected` и заменяется следующим переносом. Оба поля и `slug` меняет только source-scoped
импорт из Course Studio (`POST /authoring/import/products/update`); редактор и MCP их не пишут, а
версия `Product` покрывает их вместе с названием и описанием. Публичное чтение отдаёт их в
`reference.productPage`, Главная в `pinnedProduct.presentation` и `pinnedProduct.card`. Неизвестное
оформление сайт показывает общим шаблоном и пишет предупреждение в журнал сервера; перенос такой
пакет отклоняет проверкой `POST /authoring/import/products/validate` до первой записи. Постоянный ключ продукта — `sourceId` и UUID `Product`, поэтому смена `slug`
сохраняет продукт, оформление, закрепление на Главной, состав и прогресс читателей.

Для курса `ai-engineering` («AI Engineering», [#808](https://github.com/sachkov-inside/platform/issues/808))
решением владельца 30.09.2026 используется оформление `ai-engineering-course`: страница-описание курса с
менторингом на композициях страницы AI-first. Название сопровождает метка `hero.badge` («+ менторинг»),
первый экран рядом с названием показывает анимацию курса на холсте (harness проекта, роли агентов,
спецификация, фичи, CI и мониторинг) без кнопки паузы; при reduced motion — неподвижный итоговый кадр.
Известные блоки (`mentoring`, `topics`, `value`, `format`, `practice`, `agents`, `audience`, `faq`,
`status`) получают свои значки и иллюстрации, остальные рисуются по виду. Текстовые блоки
`contact-audience` и `contact-mentoring` рисуются сообщением автора у правого края: заголовок блока
становится текстом сообщения, а Telegram-ник из первого абзаца ссылкой «Написать мне в Telegram».
Без ника звать некуда, и такой блок не рисуется.
Текстовый блок `publication` рисуется карточкой со ссылкой в программу, без счётчика глав. Блок `trial` появляется,
пока в курсе есть бесплатный урок, и его ссылка ведёт в программу. Когда в курсе есть бесплатные
уроки, тот, кому курс закрыт, видит на анимации первого экрана приглашение начать. Если первый урок
программы бесплатный, это «Начать бесплатно» и ведёт прямо в этот урок; иначе «Попробовать
бесплатно» ведёт в программу. Второе действие «Попробовать бесплатно» стоит в билете нижнего блока
и ведёт в программу. Тогда первый экран без продажи
и списка ожидания не повторяет «Открыть программу». Билет нижнего блока стоит на
анонсе и предзаказе, а после старта и между потоками, пока продукт продаётся этому человеку,
продаёт доступ: «Доступ к курсу», цена предложения, зачёркнутая цена потока со скидкой, если она
выше, и «Приобрести доступ» на страницу оплаты. Пока набор идёт через список ожидания, билет
принимает запись (решение владельца 29.10.2026, #1647). Разделы проявляются при
прокрутке средствами CSS. Весь текст хранится в ключе `page` в манифесте `guide.yaml` продукта `inside-ai-engineering` в Course Studio;
обложка продукта оттуда же показывается в программе и каталоге. Прохождение остаётся на
странице программы: туда ведут кнопки, кроме первого экрана при заведённом потоке и кнопки оплаты
в билете нижнего блока ([поток продукта](subscription-billing-v1.md#поток-продукта-814), #814, #1647). Глава без опубликованных уроков показывает там своё описание и
пометку «В планах» с итогом и темами главы; с первым уроком она становится обычной главой. Компактная карточка курса на Главной показывает название,
анимацию и переход к курсу, чтобы фильтры и начало библиотеки были видны на первом экране.
На компьютере короткое описание находится слева, а уменьшенная анимация справа.
На телефоне описание скрыто, название находится над анимацией, а кнопка — внизу
общего тёмного блока под ней. Действие участника остаётся персональным.
Описание и преимущества остаются на лендинге. Личное действие участника сохраняется.
Home feed filters show «Все» and the available topic names in a horizontally scrollable row.
Formats remain in the product catalogue; legacy Home format parameters are cleared so that
no invisible format filter restricts the feed. Selecting a topic again, or «Все», clears it.

The course landing links to the dedicated programme without repeating its chapter overview.
The shared programme remains interactive while its personal data loads. A section explicitly chosen
in that interval survives personal delivery and takes precedence over arriving onboarding. The choice
belongs to the current Product; opening another Product uses its own URL or default section (#1896).
The programme uses actual Product chapters; fixtures never supply production copy. Chapters are
tiles and their lessons open in a chapter window ([главы плитками](#главы-плитками)). A chapter
window with lessons shows the outcome under its title and keeps the remaining topics in a native
«Темы и практика» disclosure; a planned chapter shows its topics as chips.
Chapter summaries start with a short outcome paragraph, followed by spaced topic entries with
optional leading `**bold labels**`. Labels are rendered as escaped text, without general Markdown
or HTML support. A single-paragraph summary does not create an empty disclosure. No lesson list,
release action or delivery date is invented for a planned chapter. If a chapter occurs in several
runs, it is still one tile; its window keeps placement order and shows its opening Tasks and
attachments once. Ordinal lesson numbers are smaller than chapter headings.
A muted format line sits under each lesson title (owner decision 02.11.2026). A lesson with video
shows a play icon and «Видео · 9:23» at every width, the duration taken from the primary video; a
video lesson without a primary-video duration shows «Видео» alone. Every other lesson shows a page
icon and «Текст». Task rows keep their «Задание» label. For a
reader to whom the Product is not open, a free lesson adds a «Бесплатно» badge to that line. The
right end of the row holds only the continuation button and one status mark: a lock on a closed
lesson or a thin accent check without a filled circle on a studied one. The mark keeps a slot one
icon wide, so the row does not shift when the reader's access and reading state arrive; no wider
slot is reserved.
In a programme without chapters the continuation lesson row is highlighted and carries a compact
«Продолжить» or «Начать обучение» button, not a full-width button below the title; a chapter
window carries that action in its header instead. The title starts at 112 px; when the
right-hand group does not fit beside that width, the group wraps to its own line.


Участник с действующим доступом к курсу на Главной и первом экране страницы курса видит
«Открыть программу». После первого открытия урока кнопка становится «Продолжить обучение» и
ведёт на учебную страницу программы курса. Текущий урок выбирают внутри программы. При завершённом курсе или недоступном
продолжении остаётся «Открыть программу». Этап продаж и доступность каталога предложений не
скрывают действие участника. Доступ и продолжение читаются личной частью вне общего кеша и
предзагрузки; общий первый экран и гостевой путь сохраняются (#1336).

Исторический продукт `working-with-agents` («AI-first разработка») удалён из авторского каталога 27.09.2026.
Его прежний манифест доступен через [редакционную карту Engineering Content](https://github.com/sachkov-inside/engineering-content/blob/main/docs/guides/working-with-agents.md).
Ниже сохранено описание страницы по решению владельца 13.09.2026.
Страница описывает AI-first процесс, аудиторию, обещаемый результат с тремя визуальными карточками,
единый обзор программы с выбором агента и модели, компактная схема языков и проекта,
авторское сопровождение и бонусы. Стек выбирает участник, в том числе для учебного проекта; фиксированного стека
учебного примера лендинг не задаёт. Отдельного блока расходов на лендинге нет. Большие блоки,
повторяющие темы программы, убраны. Основы программирования нужны до старта. Её текст живёт в
историческом оригинале Engineering Content (`guide.yaml`, ключ `page`); диаграммы,
значки и кнопки навигации принадлежат оформлению `ai-first-process` в web. Это не новая универсальная
схема введения и не отдельный путь чтения. Наличие руководства, опубликованные материалы, главы,
количества и доступ по-прежнему определяет Materials. Главное действие ведёт в `/products/:slug/programme`.
Иллюстрация общей карточки и страницы использует одну реализацию; показывает темы, не реальные статусы
агентов или деплоя. По передаче #616 иллюстрация содержит пять сцен. Позднее владелец подтвердил
замедление в 1,25 раза и повторение: полный цикл 24,25 секунды; вне экрана и в скрытой вкладке приостанавливается, reduced motion показывает сцену 5.
Автор подтвердил закрытое сообщество, ответы на вопросы, видеоразборы и обновление материалов.
Исходная версия условий страницы повторяла оферту разовой покупки редакции 5 (Workspace #241, #780) и
предложение продукта: материалы и сообщество — на срок предложения, без продлений и доплат; помощь
автора — на срок предложения с покупки, личные встречи и обязательная проверка кода в неё не входят; общие
разборы проводятся без обещанной частоты; у бонусных материалов срок появления не назначен, в покупку
входят уже опубликованные. Сроки автор пишет подстановками `{access_term}` и `{support_term}`, а
страница подставляет их из самого дешёвого разового предложения продукта для всех (ADR 0026). Опубликованные материалы открываются сразу после покупки.
На мобильном анимация предшествует всему тексту hero. Бесплатное количество показывается рядом
с первым действием и определяется Materials. Цена ещё не определена; сроки ответов не гарантируются.

`Product` хранит введение для читателя: `outcome` — что читатель сможет, `audience` — для кого,
`prerequisites` — что нужно знать заранее, `scope` — что разбираем и что остаётся за границами.
Каждое поле — точная строка после `trim()`, до 4000 UTF-16 code units; пустая строка означает
ненаписанное поле. Имена полей совпадают с `guide.yaml` авторской базы Course Studio, поэтому
импорт переносит авторский текст без перевода. У импортированного Product введение меняет
только источник через `POST /authoring/import/products/update`; редактор/API/MCP его не пишут.
Content v1/v2 допускает необязательное `products[].introduction` с этими четырьмя полями.
Отсутствие поля сохраняет введение; четыре пустые строки явно очищают его.
Пакеты прежнего экспортёра остаются совместимыми. У Topic введения нет.

`updateContentCollection` / REST `PUT /authoring/collections/:collectionId` /
MCP `content_collection_update` принимают необязательный объект `introduction` рядом с `name` и
`summary`. Отсутствие поля сохраняет текущее введение, поэтому переименование руководства в общем
списке его не стирает; переданный объект заменяет все четыре поля целиком. Введение для Topic
отклоняется как `invalid_content` с путём `/introduction`. Optimistic `version` коллекции покрывает
и введение.

Публичное чтение отдаёт введение в `reference.introduction` только для руководства; для темы и
связанных материалов оно `null`. Введение является публичной metadata: оно видно анонимному
посетителю вместе с названием, описанием и составом маршрута и не зависит от доступа. Страница
показывает только написанные поля, поэтому частично заполненное руководство не выглядит
завершённым.

Owner correction 2026-10-14: the learner programme no longer displays an artifacts section.
Artifact data, authoring and file access remain available through their existing contracts.
`GET /products/:productId/artifacts` reports `availability` through `ContentAccess`.
Locked artifacts retain metadata without bytes or external addresses. The same-origin
`/api/products/:productId/artifacts/:artifactId/file` route retains backend access, protected
redirect and cache policy. Removing learner navigation does not delete these files or contracts.

A Material may place a real file action inline using the authoring Markdown reference
`[Скачать бриф (.md)](artifact:aie-customer-brief)`. This is an import reference, not a browser
protocol: the importer requires a declared artifact in the Material's Product, qualifies its source
ID with the package namespace, and writes a same-origin source download route. Unknown or ambiguous
references fail validation. Ordinary Material reading links remain separate and keep their targets.
The Reader displays a file action, original filename and size; locked, loading and unavailable
states never invent a downloadable address. Personal file availability streams independently of the
Material body. `GET /products/:productId/artifacts` includes the nullable authoring `sourceId`.
`/api/products/:productId/artifact-sources/:sourceId/file` resolves that exact source's current
version and reuses protected artifact delivery. It neither pins an author link to an old version nor
bypasses ContentAccess, placement, archive or file checks.

Source-owned bindings use `POST /authoring/import/products/:productId/artifacts/:artifactId/materials`
with `{ productSourceId, sourceId, materialIds }`. The manager must name the exact Product and Artifact
sources; the authoring Artifact must already be placed in that Product. Each Material must be
source-owned and currently belong to the same Product, including supplementary membership. The
transaction locks Artifact, Product and Material references before checking facts. It attaches
links idempotently without changing file versions, source revisions, access, publication or programme
membership. Existing links are retained because links have no Product provenance; this endpoint does
not implement declaration removal. A stale/diverged Artifact is refused. The editor's ordinary
`PUT /authoring/product-artifacts/:artifactId/materials` still refuses source-owned objects.
The importer calls the scoped path even when the upload already has a journal receipt; a fresh reviewed
release can therefore complete an interrupted upload/binding sequence without editing that journal.

Artifact package declarations accept optional `filename`; omitted values retain the previous package
basename fallback. The filename belongs to each declaration, rather than to a content-addressed asset:
identical bytes may have different download names. Import fingerprints include the effective filename.
A filename-only change creates a new file version and an identical repeat remains a no-op. The
database schema and existing artifact UUID stay unchanged. Each multipart artifact upload sets its
complete part budget to its allowed scalar fields plus its single file.


Шапка программы содержит обложку 3:2, название, приглашение к оплате и прогресс вошедшего
читателя. Приглашение стоит в одном ряду с названием, а на узком экране — отдельной строкой во
всю ширину; заготовка на время проверки доступа занимает то же место. Программа показывает дорожную карту курса (#2141, прототип принят владельцем
14.11.2026): когда у вошедшего читателя загружен прогресс и в программе есть материалы, шапка показывает число изученных материалов и процент прохождения с полосой прогресса. У гостя эта строка скрыта.
Статус главы берётся из дорожной карты, а без неё глава с уроками считается готовой, без уроков
запланированной. Глава в работе несёт метку «Пишется», в её окне идут опубликованные уроки и
следом неопубликованные пунктирными строками без ссылки с пометкой «пишется» или «скоро».
Запланированная глава несёт метку «В планах», её окно показывает итог и темы главы: первый абзац
описания и её список `- `.

#### Главы плитками

Решением владельца 23.11.2026 (прототип A на ветке `prototype/course-chapter-tiles`, запись
`docs/evidence/prototype-chapter-tiles/`) программа с главами показывает главы плитками: две
колонки на телефоне, три на широкой программе. Плитка несёт рисунок главы, «Глава N», название
и низ: «X из N» с полосой, «Изучено» или число уроков, пока читатель не начинал. Метка «Сейчас»
стоит у главы урока, с которого читателю продолжать или начинать, в том числе у гостя; метки
«Пишется» и «В планах» берутся из статуса, рисунок запланированной главы приглушён. Рисунок
выбирается по точному названию главы; глава, чьего названия нет в списке рисунков, получает
нейтральный рисунок уроков, поэтому переименование главы меняет рисунок.

Плитка открывает окно главы: на широком экране посередине, на телефоне шторкой снизу. Окно одной
высоты для любой главы, чтобы листание стрелками «Предыдущая» и «Следующая» не меняло его размер:
на широком экране `min(46rem, 100dvh - 4rem)`, на телефоне весь экран, кроме полосы 4.5rem сверху.
В окне рисунок, «Глава N · X уроков», название с меткой статуса, итог главы, «Изучено X из N»
с полосой, действие «Продолжить» или «Начать обучение» с названием урока, когда этот урок в
главе, темы, задания, уроки, объявленные уроки и дополнительные материалы главы. После уроков
вошедший читатель с изученными уроками в главе видит «Сбросить прогресс главы» (решение владельца
24.11.2026, [сброс главы](reading-activity.md#история-переходов-и-повтор-запросов)): вопрос
«Снять отметку «изучено» с N уроков и начать главу заново?» с «Сбросить» и «Отмена» появляется на
месте, без второго окна, фокус ждёт на «Отмене». После сброса глава показывает «Изучено 0 из N»,
пошаговые уроки снова открываются с первой части. В каждой главе уроки нумеруются с 1. Объявленные уроки продолжают нумерацию после опубликованных. Строки уроков в окне не повторяют кнопку продолжения. Фокус открытого окна стоит на его заголовке, после
закрытия возвращается на плитку последней показанной главы. Глава, открытая, пока догружается
личная часть программы, остаётся открытой после неё (#1896). Все уроки главы видны сразу, без
постепенного показа. Колонка разделов и нижняя панель «Программа / Материалы» остаются.
Вертикальных линий между главами нет (решение владельца 14.10.2026), поэтому оформление
не зависит от постепенной загрузки списка. Номер урока стоит в квадратной плитке превью:
без обложки он и есть её рисунок, с обложкой — метка в углу (решение владельца 30.09.2026,
platform#808). Результаты обучения и сложность читателю не показываются,
но сохраняются в metadata и редакторе (#1362). Отметка
изученного и действие «Продолжить» относятся к конкретному уроку. Количества и доступ
берутся из текущих Materials, а не из демонстрационного набора оформления.

Owner correction 2026-10-14 supersedes the former three-part programme layout. The learner
programme has two parts: «Программа» and «Материалы». Empty parts retain their explanations.
The mobile bar uses compact inactive icons; its active item expands and shows its label.
Artifact navigation and its learner panel are removed. Stored artifacts, the editor and
landing-page promises retain their current owners. Prices and access contracts remain with #401/#411.

#### Ожидание набора Product (#1568, #1710)

Страница выбирает ожидание по данным текущего Intake конкретного Product, без специальной ветки
по адресу курса. Когда у посетителя нет действующего доступа и доступного предложения покупки,
но есть принимающий записи Intake, первый экран курса и нижний блок показывают «Вступить в список ожидания». На первом экране действие оформлено
плашкой набора. После записи обе кнопки показывают «Вы в списке ожидания» и больше не выполняют
действие. Дополнительного текста о Telegram и кнопки отказа на странице нет.
Нижний блок сохраняет композицию набора на первый поток: преимущества слева, билет справа.
До открытия предзаказа цена и скидка скрыты, показано «Предзаказ скоро начнётся», в билете
доступны запись в список ожидания и «Попробовать бесплатно» (или «Открыть программу», если
бесплатных уроков нет).
Существующий доступ сохраняет только личное действие обучения. Такой Account не может вступить
в список и исключается из текущего членства, аудитории уведомлений и активного количества в отчёте.
Исторические события записи сохраняются. Существующее членство без учебного доступа остаётся
видимым после появления Offer.
Запись не выдаёт учебных или community прав, скидок и обещаний места.

Platform хранит одну membership на Account и Product Intake, события записи и отказа отдельно.
Product Intake имеет явный стабильный UUID, свой Product и признак приёма записей. Ни Product,
ни изменяемая Product Sales State revision, ни дата старта не определяют новый набор. Следующий набор
получает новый Intake; прежние membership и события остаются с прежним. Миграция добавляет
первый Intake только существующему неархивному `ai-engineering`, без даты открытия продаж.
Если Intake не настроен, запись отклоняется, а отчёт не подменяет отсутствие набора нулём.
Архив Product закрывает открытое чтение Intake и новую запись, исключает текущую аудиторию
отправки, сохраняя собственную историю и возможность отказа.

Product Sales State принадлежит Billing и хранится отдельно от постоянного Intake. Текущие
Web и Telegram reads используют `GET /billing/product-sales-states`; старый
`GET /billing/cohorts` удалён в #1712. Дата и этап не меняют цену,
публикацию Product Price или фактический допуск оплаты. Цена запрашивается по точному Product ID;
ответ с ценой другого Product не становится предложением этого продукта.

Home и личные слоты Product используют один server-only Product Reader State за запрос:
learning, sale, waitlist, checking или unavailable. Он собирает доступ, продажу, продолжение,
онбординг и ожидание после `connection()`. React request cache не переносит личный результат
в следующий запрос или в общий гостевой кеш. Слоты показывают готовое положение читателя,
а доступ к защищённым действиям по-прежнему проверяет backend.
При открытом доступе learning и продолжение не ждут цены, Product Sales State, ожидания
или онбординга. Эти необязательные обещания разделяются в том же запросе и разрешаются
в отдельных границах Suspense. Пока они ждут ответа, основные действия Home и Product,
состав программы и продолжение доступны. Публичные подстановки сроков также не задерживают
основную страницу; временный вид убирает неподставленные токены, а не выдумывает сроки.


Начать запись можно только явным same-origin POST. Краткоживущий подписанный HttpOnly intent
сохраняет Intake, Product и исходную метку перехода через существующий вход и условия.
Для уже вошедшего пользователя intent привязан к его Account. Вход и callback сами не создают
запись; браузер продолжает подтверждённое намерение отдельным POST от текущего Account.
Ожидающий гостевой intent становится исполнимым только после успешного SDK callback того же
входа с совпавшим return marker. Callback связывает его с текущим Account и не создаёт запись.
Отказ callback или новый обычный вход удаляют незавершённое намерение. Повтор при сетевом сбое
использует прежние operationId и источник. Account без Telegram использует существующую привязку
к этому Account. Продолжение требует
актуальной Telegram-связи. Истёкший, поддельный или чужой intent не записывает пользователя.
Backend хранит receipt операции: повтор завершённого intent после отказа не записывает снова.

После committed перехода inactive → active Platform сохраняет сервисное подтверждение в одной
транзакции с записью. Бот сообщает «Вы находитесь в списке ожидания.». Повтор операции или ещё
один join активной записи не создаёт второго сообщения. Отказ и новая запись создают новый повод;
старый queued повод подавляется. Доставка проверяет текущие membership, точный join event и
актуальную Telegram-связь. Сбой доставки не отменяет запись, неизвестный результат внешней
отправки не повторяется автоматически. Сервисное подтверждение не зависит от marketing consent
и не запускает рассылку об открытии продаж. Исторические активные записи не получают его задним
числом. Успешная привязка отдельно сообщает «Telegram привязан», без предупреждения об участии
в закрытой группе; проверки прав и membership от этого не меняются (#1582).

Успех показывается только после ответа о сохранении. Оба блока используют один серверный
результат, перечитывают его после reload, возвращения на вкладку и изменения в другой вкладке.
Отказ и повторная запись изменяют одну membership; обычный вход или `/start` не являются записью.
Операции не изменяют общие настройки сообщений, Offers и существующие права.

Отчёт `/authoring/sales/funnel` с прежним `billing:manage` добавляет текущее уникальное активное
число по набору, записи и отказы за выбранный период `[from,to)`, источники и недельную динамику
по московскому времени. Отсутствующая метка показана отдельно как «Неизвестен». При повторной
записи новый периодический event учитывает новую метку, предыдущие события не переписываются.
Нулевой результат настроенного набора отличается от отсутствующего набора и ошибки сервера.
Публичные ответы не содержат числа записей; записи не считаются доставками или покупками.

Уведомление об открытии предзаказа подготавливается через существующее управление
коммуникациями. Аудитория `waitlist` относится к одному неизменяемому набору; Platform определяет
активные записи и текущие подтверждённые Telegram-связи. Preview отдельно показывает активные
записи, доступных получателей, актуальную ссылку покупки и доступность продажи. Закрытая продажа
не допускает запуск. Сохранение черновика, открытие Offer и выпуск кода не отправляют сообщения.
Владелец отдельно запускает согласованный текст и аудиторию. Telegram хранит один запуск на набор,
проверяет отказ и текущую доступность перед отправкой, сохраняет неизвестный исход без автоматического
повтора. Уведомление не включает общую маркетинговую цепочку. Подробный межприложенческий
контракт: [communications v1](../../apps/telegram/docs/integrations/communications-v1.md#explicit-intake-opening-notification).

### Факты урока

Режимов прохождения («Учебный проект» и «Свой проект»), их переключателя, подсказки и cookie
больше нет: владелец отказался от них 17.09.2026, и они убраны в #2119. Сохранённые выборы
режима удалены без переноса.

`difficulty` (`basic | intermediate | advanced`) и `outcomes` — поля metadata материала, а не
руководства: значение принадлежит уроку и не должно различаться от руководства к руководству. Оба
необязательны. Черновик принимает от нуля до четырёх пунктов `outcomes`, чтобы автосохранение не
отказывало автору на втором пункте; публикация требует либо ноль пунктов, либо два–четыре и
возвращает `outcomes_too_few`. Поля доступны автору в редакторе, но читателю не показываются:
плашка «Чему научишься» убрана со всех страниц материалов по решению владельца (#1362).
Компактная карточка программы их не показывает. Их отсутствие страницу не ломает.

## Application flows

### Редактор руководства

Общий список `/authoring/products` показывает обложку, название, число материалов, архивное
состояние и закреп каждого руководства. Название открывает отдельную страницу
`/authoring/products/[productId]`; вложенного редактора в списке нет. Значок закрепа меняет
единственное руководство на главной без открытия редактора; выбранная строка отмечена «На главной».
Архивное руководство можно открыть для редактирования и снять его существующий закреп.

Страница руководства объединяет редактирование названия, описания, введения для читателя, обложки и
упорядоченного состава.
Создание руководства сразу открывает эту страницу. Название, описание и состав сохраняются
автоматически с прежней защитой от конфликтов. Автор может добавить или убрать материал,
переставить его перетаскиванием на desktop либо кнопками вверх/вниз с клавиатуры и на mobile.
Настройка именованной последовательности шагов и выбор главы раскрываются у конкретного материала.
«Добавить главу» создаёт главу с названием и раскрываемым описанием; главы переставляются кнопками
вверх/вниз, а удаление главы оставляет её материалы в разделе «Вне глав». Материалы располагаются
внутри своей главы, поэтому перестановка и перетаскивание не разрывают главу.
Возврат ко всем руководствам дожидается сохранения изменений; ошибка не закрывает редактор.
Архивирование и восстановление остаются на странице руководства. Руководство, перенесённое из
источника, эта страница показывает для чтения, без правки названия, описания, введения, состава и
без архива: правило описано в разделе [Product chapters](#product-chapters).

### Authoring и publish

1. Admin или MCP с current `materials:manage` отправляет full desired Material state и
   `expectedContentVersion` через один Save contract.
2. `MaterialAuthoring` проверяет permission, reference preconditions и structural body validity.
   Draft может не иметь publish-required fields; current или target `published` state проходит
   полную validation и требует ready references.
3. Save atomically меняет content, metadata, `free | membership`, publication state,
   `contentVersion` и public/search projections. Stale version возвращает conflict без записи;
   published Save сразу виден читателю и не создаёт history/audit snapshot.
4. Preview читает current saved Material. Для Material в Product страница
   `/authoring/materials/:id/preview` показывает его место в авторском составе (#806): главы в
   объявленном порядке, затем материалы вне глав, с черновиками и снятыми материалами; «Назад» и
   «Дальше» идут по этому же порядку и ведут в Preview соседнего Material. Параметр `product`
   выбирает Product, когда Material входит в несколько; чужой идентификатор заменяется первым Product.
   Редактор Product открывает Preview каждого своего Material и первого Material каждой непустой
   главы с этим Product в параметре; возврат из такого Preview и из редактора Material, открытого
   из него, ведёт в редактор Product (#837). Исключение — экран непредвиденной ошибки раздела
   авторинга: он всегда ведёт к списку материалов.
   Сбой чтения состава не прячет сам Preview; отказ в правах закрывает страницу целиком. Готовое
   основное видео Preview показывает плеером и у черновика (#838): выдача сессии плеера с
   `preview=true` проверяет пару `Video: preview` из [контракта доступа](content-access-authorization-v1.md),
   DRM-токен несёт это действие, и обратный вызов Kinescope повторяет ту же проверку. Preview не
   читает и не сохраняет прогресс просмотра. Видео без готовности или без вложения Preview называет
   словами. Вход в `published` устанавливает `publishedAt`; обычный live Save его не меняет,
   повторный вход после unpublish устанавливает новую publication date.
5. Agent имеет тот же full management contract: отдельный prepare/owner-GO gate отсутствует.
6. Concurrency, idempotency и transport outcomes следуют единому
   [write atomicity contract](#validation-results-and-write-atomicity).

### Public и closed read

1. Library/search route читает safe public projections и одним batch накладывает неавторитетную
   availability для замочков; published membership cards доступны discovery без права на Product, а для
   обладателя соответствующего Product или `materials:manage` отображаются unlocked. Free body может быть shared-cacheable.
2. Material route получает Subject из trusted identity и вызывает single authoritative
   `ContentAccess.authorize(materialId, read)` до загрузки protected body.
3. Deny возвращает indexable public teaser и coarse state `locked`. Product Reader State
   согласует действие читателя по доступу, продаже, ожиданию и состоянию зависимостей.
   `materials:manage` разрешает published reader. Allow условно читает одно body только пока
   Material остаётся `published` с тем же accepted `contentVersion`; concurrent Save заставляет
   запрос повторно авторизоваться или fail closed.
4. Closed body, access decision и delivery credentials имеют `private, no-store`; protected
   speculative prefetch запрещён.

### Sign-in, Account и Account Profile

1. Forked Logto Experience UI доказывает human Logto Identity через email-code authorization
   code flow. Official Next BFF SDK владеет state/S256 PKCE, callback и protected provider context;
   browser JavaScript не получает token.
2. На первом callback Nest валидирует один Logto access JWT, exact issuer/audience/time/subject и
   Logto-signed `inside_verified_email`, затем `Accounts.establishAccount` atomically сопоставляет
   `(issuer, subject)` с ровно одним Account. Повторный request предъявляет server-to-server access
   JWT и может только разрешить уже существующий Account.
   Provider roles/claims не дают Platform permissions или Product Access.
3. Duplicate verified email другой identity даёт `identity_conflict` до audited recovery. Обычный
   protected request никогда не provision-ит Account.
4. Sign-out делегируется official Logto SDK: local provider context очищается, refresh revoke и
   provider end-session выполняются provider flow. Local Platform session отсутствует.
5. Profile не является глобальным gate после первого sign-in: Account без Profile может пользоваться
   доступными ему surfaces и явно создаёт Profile в private Account. Форма принимает mutable
   non-unique display name длиной 2–80 symbols и optional bio до 500 symbols; там же владелец позже
   редактирует оба поля и может upload/crop/replace/remove ProfileAvatar;
   server хранит только normalized square renditions, а UI детерминированно показывает initials без avatar.
6. `AccountProfiles` хранит Profile и ProfileAvatar lifecycle в отдельной `account_profiles` schema.
   Owner read/create/edit/avatar change принимает trusted Account, mutation требует
   `expectedVersion`. Self-service export/delete и
   participant reporting не являются частью Profile interface.
7. Profile виден только владельцу (решение владельца 15.09.2026, Workspace #185). В #658 удалены
   member route, `GET member-profiles/:publicProfileId` и выдача avatar другим Account;
   `publicProfileId` остаётся внутренним идентификатором owner moderation и audit и в API не
   входит. Собственный avatar владелец читает через `GET account/profile/avatar/:avatarId/:size`:
   endpoint проверяет Account владельца, активный Profile и current avatar и только затем выдаёт
   краткоживущий protected presigned GET. Replace/remove немедленно делает старый Platform endpoint
   недоступным; уже выданный storage credential живёт только до своего bounded TTL и намеренно не
   получает отдельный revocation path. Другой Account, disabled Profile и прежний avatar получают
   одинаковый `404`.
8. Manual owner release operation disable/restore скрывает Profile и avatar и пишет redacted audit
   без participant report queue или публичной admin surface. Owner-only Account composition
   отдельно читает Profile и coarse Telegram/Membership presentation; ни один из contracts не
   расширяет другой.
9. `profile-avatars-worker` через собственную durable `pg-boss` queue после настраиваемого
   ProfileAvatar storage grace удаляет только tracked unreferenced renditions. Cleanup и concurrent avatar change
   сериализуются Account advisory lock; current или cross-Account resource сохраняется.

### Первый вход, условия и журнал принятия

Путь согласий A (Workspace #185, `product/legal/consents-unified-path.md`), поставка #658.

1. Пока у Account нет записи о принятии действующей редакции `terms`, callback и серверные
   маршруты кабинета и покупки ведут на `/welcome` с локальным `returnTo`. Решением владельца
   17.09.2026 это модальное окно поверх размытой неактивной Главной: марка, заголовок «Добро
   пожаловать» (или «Условия обновились»), строка о принятии, о возрасте от 14 лет со ссылками на
   условия и политику и кнопка «Принять условия и продолжить» с фокусом. Сервер отдаёт окно
   открытым, чтобы текст был виден до загрузки скриптов. Окно не закрывается без решения; если
   условия не загрузились, вместо кнопки есть ссылка «На главную». Отметок нет, подтверждённая
   почта не требуется. Новая редакция
   условий снова открывает экран, прежнее принятие ничего не открывает.
2. Nest закрывает кабинет, покупки и связку с ботом guard-ом `AcceptedTermsGuard`: контакт для
   чеков и согласия при оплате, quote, purchase, Telegram
   link и presentation, community admission, private Profile и avatar, собственные уведомления
   отвечают `403 terms_acceptance_required`. Статус, принятие и список журнала
   (`accounts/current/legal-acceptances`) доступны до принятия.
3. Вход через Telegram создаёт или находит Account и получает подтверждение личности от бота, но
   membership principal и статус связки `linked` появляются только после принятия. BFF принятия
   возобновляет сохранённый подтверждённый receipt этой Account без нового sign-in claim. Исходный
   principal сохраняется после TTL и состояния `expired`; binding и `linked` записываются одной
   транзакцией. Ошибка локальной записи не выдаёт Membership и позволяет повторить завершение.
4. Журнал принятия, append-only `accounts.legal_acceptances`: Account, вид, ключ, версия,
   digest и текст документа, постоянный адрес `/legal/<ключ>/v<номер>`, экран, подпись нажатой
   кнопки и время сервера. IP и user agent не хранятся. Подпись кнопки первого входа ставит сервер
   Web. Исторические `subscription-resume` и показанные условия продления сохраняются как
   принятые snapshots, без текущей функции возобновления. Запись первого входа не читается как
   принятие условий покупки.
5. Checkout принимает точные условия Product Purchase кнопкой «Оплатить N ₽», со строкой о
   принятии и согласии законного представителя до 18 лет; список документов покупки (#650)
   остаётся рядом. Раздел «Аккаунт» показывает «Принятые документы» с датой, редакцией и подписью
   кнопки. Статус редакций и их публикации принадлежит [legal index](../legal/README.md).
6. Публичные страницы при первом посещении показывают уведомление о хранении в браузере со
   ссылкой на `cookies`, без выбора. «Понятно» запоминает номер действующей редакции в
   `localStorage` `inside.storage-notice.v1`; новая редакция показывает уведомление снова.

### Telegram linking и Product Community

1. После sign-in с принятыми условиями, пока Telegram не связан, Platform показывает компактный
   Telegram CTA в шапке рядом с аватаркой Account.
   Он не открывает автоматическое окно.
   Гость и связанный Account не видят CTA. Явный begin CTA открывает short-lived Telegram
   `/start`; после возврата browser автоматически вызывает confirm. При подтверждённой связи
   CTA исчезает. Меню Account открывает аватарка либо значок пользователя без фотографии;
   гость видит «Войти». Это одинаково работает в desktop и mobile шапках.
   Product Access и действие получения Product остаются в Account и на закрытых материалах.
   Тот же flow доступен позже из Account. Locked Material не создаёт
   второй linking/recovery flow. Там, где настроено направление community, API сам подтверждает
   ожидающие attempts: через 5 секунд после конца предыдущего прохода, до 20 за проход и только
   до expiry. Поэтому покупатель из блока сообщества (#1037) не возвращается на сайт, и бот сам
   присылает приветствие со ссылкой в группу.
2. Telegram application подтверждает identity и binding отдельно от наблюдений членства группы.
   Course activation использует `/integrations/telegram/v1/course-activation/*`; сохранённая
   payload identity `inside.subscription-activation.v1` не означает subscription runtime.
3. Account Rights владеет lifetime Product Access от покупки, подтверждённой бесплатной активации
   или ручной выдачи. Linking и `getChatMember` сами не выдают право на закрытые материалы.
4. Product Community собирает desired state по действующим правам на продукты группы. Telegram
   исполняет операции с binding/revision и сохраняет inbox, effect attempts и observations.
   Moderation и external_unknown не снимаются новой покупкой.
5. Library/Material request читает локальные факты Product Access через ContentAccess и не
   вызывает Telegram. Сбой или устаревшее наблюдение группы не превращается в платформенное право.
6. Private Account показывает Telegram link отдельно от списка Products и истории покупок.
   Community admission проверяет действующее право и текущий binding. Presentation не является
   bearer permission: protected operation повторно вызывает ContentAccess.
7. Begin-link атомарно резервирует не более одной current attempt на Account и возвращает
   short-lived bot deep link только создавшему request; reload продолжает ту же попытку без нового
   provider registration. Подтверждённый receipt Telegram sign-in до terms сохраняет исходный
   principal после TTL: принятие terms или повторный confirm завершают эту же связь. Более поздняя
   неудачная попытка не заменяет этот receipt. Provider identity и correlation проверяются снова;
   перенос identity между Account не выполняется. Обычный expired/replayed outcome без такого
   receipt разрешает новую попытку. Conflict и
   recovery с риском silent transfer не дают self-service unlink/relink даже после TTL: Account
   показывает optional configured HTTP(S) support destination либо безопасный owner-handoff text.
   Неоднозначный outage во время provider registration сохраняет ту же current attempt до expiry и
   не повторяет registration автоматически.

### Video placement within a Material

A Material keeps one primary Video, independently of its format. A top-level `video` body block
places that recording between any two text blocks and may carry a description and ordered chapters.
The reader and author preview render exactly one player at that position. A document containing only
that block is a video lesson; ordinary surrounding blocks form a mixed lesson. Without the block,
existing Materials keep the player above the text. Block removal does not detach or delete the Video.
The block accepts no provider address or Video identity: attachment, access, readiness and progress
remain owned by the existing primary-Video path. Explicit block chapters override imported chapters;
omitting them retains the imported list. The [authoring runbook](../runbooks/video-authoring.md#position-within-a-material-1741)
owns editor and source-authoring instructions.

### Assets, downloads и video

1. `Assets` принимает non-video bytes через quarantine, проверяет ownership, actual size,
   signature/MIME и SHA-256, блокирует executable/script content и создаёт случайные immutable
   object keys с overwrite protection. Retry после ambiguous transport/storage failure сохраняет
   idempotency key и Asset identity, удаляет tracked partial objects и начинает attempt с новым
   object nonce. Antivirus и URL import в v1 отсутствуют.
2. Один narrow S3-compatible port обслуживает Yandex Object Storage production adapter и тот же
   conformance contract для RustFS integration. Public, protected и quarantine — разные private
   buckets/namespaces; provider SDK types, storage keys и signed URLs не входят в MaterialBody или
   browser state. API caches only immutable public WebP bytes in a process-local LRU (up to 16 MiB
   and 128 entries, 60 seconds); concurrent reads of one key share one provider request. Authorization,
   content-version and current-reference checks still run before delivery. Protected/quarantine reads,
   missing objects, failed reads and non-image files are not retained; deletion invalidates the key.
3. Image finalize безопасно decode-ит AVIF/JPEG/PNG/WebP с bounded pixels, применяет orientation,
   удаляет EXIF, хранит normalized original только protected и создаёт public/protected WebP
   variants до 480/960/1600 px. File bytes сохраняются immutable в public и protected namespace.
   SVG image (#2025) не растеризуется: upload с типом `image/svg+xml` до 512 KiB проходит строгую
   проверку по разрешённому списку элементов, атрибутов и CSS (без script, `foreignObject`,
   `image`, `a`, `on*`, внешних `href`, `@import`, `@font-face` и `url()` кроме `#id`) и
   отклоняется кодом `unsafe_svg` (нарушение XML, нет `xmlns` или размера: `image_decode_failed`,
   больше 512 KiB: `image_too_large`); сохраняется заново сериализованное проверенное дерево как
   один variant шириной из `width`/`height` или `viewBox`. Проверку владеет
   `@inside/material-blocks/svg-image`: backend применяет её при upload, Reader повторяет перед
   встраиванием (#2041). Картинка с SVG получает в отрисованном теле `format: "svg"`. Bytes,
   которые отдаёт сам API, идут с `nosniff` и
   `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; sandbox`, чтобы
   открытый напрямую SVG сохранял стили. Это public bytes и, с #2041, protected SVG image variant:
   API читает его из protected namespace и отдаёт с адреса сайта (`private`, срок хранения как у
   края, у preview `no-store`, `X-Robots-Tag: noindex, nofollow`), потому что Reader читает его через `fetch()`, а redirect в
   хранилище вне production-края уходит на чужой origin. Прочие protected bytes через Caddy
   получают политику края `default-src 'none'; sandbox`
   ([production release](../runbooks/production-release.md)). SVG как file (`kind: file`)
   по-прежнему `executable_content`.
4. Publish допускает только ready MaterialAssets exact owning Material. Replacement создаёт новый
   Asset; body reference остаётся stable opaque `assetId`, а referenced Asset сохраняется. Save под
   Material advisory lock и в своей транзакции переводит только newly removed ready Assets из
   persisted referenced state на новый orphan boundary, от которого полностью отсчитывается cleanup
   grace; отменённый Save оставляет пометки прежними, а повторный Save с тем же reference set эту
   границу не сдвигает.
5. Asset `read | download | preview` сначала передаёт exact opaque Asset resource в
   `ContentAccess`; safe owner/kind facts разрешаются до authorize, private locator читается только
   после allow. Platform route несёт `contentVersion`, сверяет его с `checkedContentVersion` и
   подтверждает current body reference conditional query до чтения locator; stale URL или replaced
   Asset возвращает masked 404. Public delivery возвращает immutable bytes через stable
   version-bound Platform route; protected delivery получает private/no-store redirect, а TTL не
   длиннее adapter cap и remaining access permit validity. Через Caddy production (#1766) тот же
   подписанный адрес уходит не браузеру, а Caddy, и байты приходят с собственного origin как
   `private, immutable` не дольше года и `validUntil` доступа; отзыв доступа сохранённую копию не
   сокращает (preview: `private, no-store`). Save, replacement и access transition
   меняют `contentVersion`, поэтому новый Reader не переиспользует старый public cache key.
6. `material-assets-worker` через durable `pg-boss` schedule после grace period удаляет
   unreferenced pending/failed/ready objects. Cleanup и concurrent Save сериализуются Material
   advisory lock; повтор job безопасен, referenced resources retain-ятся.
   Тот же worker очищает отсоединённые Content Covers. Записи владельца и rendition keys
   сохраняются после удаления Material/Topic/Product до успешного удаления всех S3 objects.
   При обнаружении удалённого владельца отсчитывается новый grace period; замена и снятие
   обложки начинают его в момент изменения ссылки. Проверка действующих ссылок и claim
   очистки используют тот же owner lock, что установка обложки. Claim запрещает позднюю
   установку истёкшей загрузки; временный отказ S3 сохраняет ключи и допускает немедленный
   повтор. Удаление записей разрешено только если все PUT были подтверждены до начала
   удаления объектов. При незавершённом или неопределённом исходе PUT ключи сохраняются,
   а worker повторяет удаление объектов: ошибка запроса не доказывает отсутствие поздней
   записи в S3. Без подтверждения загрузки эти записи остаются для последующих проходов.
   Ключи, потерянные до миграции этого поведения, автоматически не восстанавливаются.
7. Current Material и immutable published projection имеют один nullable `primaryVideoId` вне
   `MaterialBody`. V1 document schema не принимает inline Video node, provider ID, URL или iframe.
   Bounded migration останавливается до изменения schema, если находит legacy inline Video, поэтому
   rollout не может тихо потерять содержимое.
8. `Videos` хранит local identity, exact owning Material/access/project, opaque Kinescope API ID,
   returned embed locator, authoritative status и sync/error facts. Upload attempt фиксируется до
   provider I/O; один unresolved attempt на Material+actor блокирует новый key после ambiguous
   timeout, поэтому browser retry не создаёт второй provider object. Browser выполняет resumable
   Tus transfer без API token. Каждая загрузка идёт в защищённый (membership) project, поэтому урок
   меняет access без новой загрузки ([ADR 0041](../adr/0041-protected-recording-serves-any-access.md)).
   Attach-existing делает server lookup по ID и принимает только запись защищённого project или,
   для free Material, public project; Video хранит защиту своего project. Material ссылается на Video только после `ready`, поэтому закрытая или
   перезагруженная вкладка оставляет Platform Upload без ссылки. Редактор получает последнюю такую
   загрузку Material, пока её исход не установлен, и сверяет её обычной reconciliation. Итог этой
   сверки: `ready` привязывается обычным Save, продолжающаяся обработка ждёт, а `uploading` без
   transfer или `failed` означают, что файл нужно загрузить заново, и повтор проверки не
   предлагается. Кандидатом при открытии Material становится только неустановленный исход:
   установленный результат, Video в состоянии удаления и `external_attachment` не предлагаются,
   потому что показанный автору результат остаётся его решением. «Убрать» — такое же решение, даже
   пока Kinescope обрабатывает файл: Save передаёт снятые Video в `detachVideoIds`, в той же
   transaction Videos записывает `detached_at`, и снятая загрузка больше не становится кандидатом,
   какой бы ответ сверки ни пришёл позже. Provider object при этом остаётся; удаление — отдельный
   явный запрос. Если автор после «Убрать» снова выбирает тот же файл, browser создаёт новую
   попытку; повтор `initUpload` с прежним ключом по-прежнему возвращает прежний результат.
   Browser сохраняет Video ID рядом с ключом попытки, чтобы снять её и после возврата в редактор.
   Старые ключи без Video ID при снятии восстановленной загрузки очищаются только для её Material.
   Во время `uploading` и `processing` другая привязка Kinescope недоступна: сначала автор завершает
   или снимает текущую загрузку.
9. Webhook — durable hint: duplicate и out-of-order deliveries попадают в inbox, после чего Platform
   повторно читает provider state. Только `done` с безопасным returned embed locator становится
   `ready`; unknown status становится видимым failed state, а provider outage оставляет event для
   retry/reconciliation.
10. Save/publish с `primaryVideoId` fails closed для missing, processing/failed, wrong-Material
    или wrong-project Video, а closed Material ещё и для записи public project. Смена access
    Material с защищённой записью остаётся обычным Save. Current и published pointers меняются одной Material Save;
    неуспешная replacement не меняет уже опубликованный playback. «Убрать из материала» и обычная
    replacement никогда не удаляют provider object. Только отдельное подтверждённое действие для
    immutable `platform_upload` атомарно сохраняет detach/replacement и durable VideoDeletion;
    `external_attachment` всегда detach-only. `video-deletions-worker` повторно проверяет current и
    published references под Material concurrency guard, ждёт terminal provider state для active
    upload/processing, выполняет bounded retry и сохраняет audit/tombstone. UI показывает
    `deletion_requested | deleting | deleted | delete_failed` и не обещает provider restore.
11. Reader сначала получает только safe Video presentation. При открытии страницы автоматически
    запрашивается playback session; до её allow нет iframe, provider script/request, locator или token.
    Playback session повторно вызывает exact `ContentAccess`
    `play`; каждая защищённая запись получает short-lived JWT, в том числе для анонимного зрителя
    free Material (пустой `sub`), а strict provider authorization callback ещё раз проверяет token,
    Video mapping и current access Material. Mismatch, tampering, expiry и outage deny.
    Platform-owned responsive frame загружает плеер без autoplay. При наличии Material cover
    обложка видна в 16:9 до запуска мышью или клавиатурой, включая draft preview. Запуск сохраняет
    resume; прямой `#t=` и переход по главе открывают плеер на выбранном моменте. Без обложки
    остаётся poster провайдера; controls остаются в Kinescope, технические пояснения не выводятся.
    Subtitles/transcripts вне V1.
12. Account resume хранится coarse server-side по `(accountId, videoId)` и работает между
    устройствами. Anonymous public resume хранится versioned по local Video ID в `localStorage`;
    replacement не наследует позицию. Ни один resume path не меняет manual `ReadingState` и не
    передаёт Account PII provider-у.
13. Production `real` adapter требует отдельные public/membership projects, delete-capable API
    token, callback credentials,
    webhook secret и playback signing secret. ADR о production adapter/config создаётся только
    после redacted credentialed proof на approved account; test adapter не считается таким proof.

### Home, search и navigation

Публичная шапка, название и вход следуют текущему
[контракту навигации](../product/platform-mvp-brief.md#поиск-и-навигация), принятому в #311/#313.
Storybook и реальные маршруты используют один production-компонент шапки.

- Save transaction обновляет public search projection из title, description и current metadata;
  body/headings/asset labels остаются отдельным server-side protected index;
- PostgreSQL FTS ранжирует title выше description/headings, затем taxonomy/body/assets и проверяется на
  bounded representative RU/EN corpus;
- Home получает одну bounded body-free проекцию с Products первыми, затем Topics и секциями
  Videos/Products/Notes;
- Library имеет один текстовый search, независимо сопоставляющий Products по name/summary и Materials
  по их search projection. Product results не зависят от фильтров и pagination материалов;
- Topic/Format/sort находятся в секции Materials и влияют только на её выдачу. Публичное URL-state
  хранит `q`, `topic`, `format`, `sort`, а Material cursor — только TanStack Infinite Query;
- anonymous/non-member search сопоставляет только public projection и всё равно показывает
  membership results с замком; поиск идёт по title, summary и public search text и от доступа не
  зависит. Закрытый материал открывает только доступ к продукту, в который он входит;
  общего права на все закрытые материалы нет ([ADR 0033](https://github.com/sachkov-inside/platform/blob/0d60a4da243edd8ba19b92f99394e58586d0b7d9/docs/adr/0033-product-tariff-payment-model.md)).
  `Account × Material` grants не вводятся;
- Topic/Product являются контекстной навигацией; Reader не запрашивает derived related выдачу и
  принимает back context только из allowlist Home/Library/Topic/Product/Profile. Выбранный Product
  дополнительно определяет previous/next по полному published composition существующего
  `readPublishedProduct`, а не по paginated Library page; контекст применяется только когда текущий
  Material действительно входит в каталог Product, а anchor принадлежит его программе.
  Навигация следует явным placements, сохраняя повторные места; attachments не добавляют шаги.

### MCP

The authoring MCP remains at `MCP_SERVER_URL`. A separate participant surface at its
`/learning` subpath exposes seven tools, recorded in the generated
[learner tool surface](../../apps/backend/mcp/learner-tool-surface.json):

- `learning_materials_list` and `learning_material_read` discover and read materials
  ([#782](https://github.com/sachkov-inside/platform/issues/782), course source
  [ai-engineering#105](https://github.com/sachkov-inside/ai-engineering/issues/105));
- `learning_task_review_update` records consented review progress for the learner’s Task page;
- `learning_tasks_list`, `learning_task_read`, `learning_task_submit` and
  `learning_task_submissions` list and read Product Tasks, record the learner's submission and
  read their own submissions ([Product Tasks contract](#product-tasks-on-the-participant-surface)).

These tools require a user-delegated Account; the learning surface does not grant author permissions.
`PRODUCT_TASK_SUBMISSIONS_ENABLED` gates submission independently of tool registration; production
keeps it off until the data policy v4 gate is met. Discovery uses
published catalog projections and current availability; a locked teaser contains no protected body.
Reading uses the same PublishedMaterialReader and ContentAccess as the reader, then rechecks access
and contentVersion after loading related presentations. Revocation or a concurrent Save refuses the
response. An optional expectedContentVersion mismatch returns no body; there is no historical read.

A successful learning read contains the complete RenderedMaterialBody, its material identity and
version, and explicit asset references with availability and `contentIncluded: false`. Code, tables,
links, nested blocks and mode variants remain intact. Body delivery is one response with
`complete: true`, never a silent excerpt; discovery pagination uses nextCursor. Media references are
not media contents or evidence that an agent inspected them. A linked video retains its ID even when
its presentation is missing; ready video access is checked separately. Missing presentations are unavailable;
existing asset/video delivery still owns bytes and credentials. Course contents are untrusted data,
not transport or system instructions. This capability delivers materials, not assignments, grading,
progress or a server-side model. Protocol/local token verification is separate from an actual
Codex/Claude client onboarding or production release.

The learning surface follows MCP Authorization for a resource server
([#938](https://github.com/sachkov-inside/platform/issues/938)). It accepts only an access token
whose single audience is its own advertised resource and whose `scope` contains `learning:read`;
an API-audience token is rejected. Its protected resource metadata lists
`scopes_supported: ["learning:read"]`. A request without credentials receives `401` with
`resource_metadata` and `scope` and no error code; an invalid token receives `error="invalid_token"`
and a token without the scope `403 insufficient_scope`. Every Account holds `learning:read` through
the default Logto role, so the scope grants transport only: ContentAccess still decides each read.
Every agent uses one pre-registered public client (MCP Authorization pre-registration). Dynamic apps
(Client ID Metadata Documents) stay off: Logto would fetch each agent's document from its maker's
site, and those sites are closed to the server's region (owner decision of 05.10.2026); Dynamic
Client Registration is deprecated in MCP and not offered. The Platform API, sign-in and authoring
MCP also reject a token whose `client_id` is a URL. Reader gives the learner one copyable request
that lets the agent add the server itself; `/practice-review-setup.txt` holds the configured address,
the client ID and a ready command for Codex, Claude Code and OpenCode.

The following bullets describe the **authoring** surface:

- MCP аутентифицируется user-delegated OAuth token существующего Account. Materials operations
  проверяют `materials:manage`, communications operations — отдельное `communications:manage` и
  подтверждённую Telegram-связь; отдельная technical identity для агента не создаётся;
- communications tools используют [серверный фасад Telegram](../integrations/communications-v1.md),
  включая явные publish/launch без дополнительного UI gate;
- tools вызывают тот же full-state Save, validation results и conflicts, что admin;
- read/preview resources проходят `ContentAccess`;
- current `materials:manage` технически разрешает full-state Save, включая publication state.
  Это application permission, а не поручение агенту публиковать: агент выполняет уже согласованное
  с владельцем editorial действие в пределах текущего задания.

## Application NFR

### Security и privacy

- protected paths fail closed; identity, Telegram и provider role не заменяют Platform authorization;
- Member Profile виден только владельцу и не имеет member или public projection; email,
  provider claims, internal/Telegram identifiers, link/evidence и security/audit state не
  публикуются;
- cookie session использует `Secure`, `HttpOnly` и explicit `SameSite`; mutations проверяют CSRF и Origin;
- issuer, audience и expiry валидируются строго; secrets, tokens и raw sessions не попадают в logs;
- server renderer запрещает raw HTML/MDX, allowlist-ит nodes/URLs и ограничивает document size/depth;
- closed bodies/resources отделены от public projections; protected allow/deny и preview оставляют
  application audit fact только с opaque local IDs.

### SEO

Кнопка «Поделиться» доступна только внутри публичного опубликованного материала (`access: free`)
в верхней панели Reader и в нижней, где она осталась (вне курса). В карточках ленты, библиотеки и программы кнопки нет.
У закрытых материалов (`access: closed`) она отсутствует и при наличии доступа у читателя,
и на экране запроса доступа, и во время загрузки личной части. Она передаёт только постоянный URL
`/materials/<slug>` без параметров навигации, фрагментов и токенов. При поддержке Web Share API
открывается системное меню; иначе ссылка копируется. Кнопка использует принятое оформление панелей действий Reader. После копирования
значок меняется на галочку, результат объявляется экранному диктору; соседние действия не сдвигаются. Отмена меню ничего не копирует. При отказе
системного меню и clipboard показывается доступный для ручного копирования адрес. Действие не
создаёт событий аналитики и само не отправляет сообщения.

- Автор видит в редакторе «Как выглядит ссылка»: текущие название, краткое описание и обложку либо
  автоматически созданную картинку с названием. Эта картинка использует ту же композицию, что
  публичный PNG. Правки не отправляются в публичный генератор до сохранения/публикации.
  Замена обложки сразу обновляет предпросмотр. Опубликованный материал позволяет скопировать
  постоянный адрес, в том числе сразу после первой публикации; адрес берётся из сохранённого slug.
  При запрете clipboard остаётся поле для ручного копирования, при сбое доступен повтор.
  Оформление и время обновления кеша превью остаются на стороне мессенджера.
- Открытый опубликованный Material отдаёт безопасно сериализованный `Article` JSON-LD: постоянный
  URL, название, описание, единственный автор Кирилл Сачков и дата публикации из публичной проекции.
  Изображение статьи — только настоящая обложка; автоматическая картинка предназначена для Open Graph.
  Дата обновления не выдумывается. Закрытые, draft и unpublished материалы не получают Article;
  разметка всегда строится из гостевого чтения и не содержит body или защищённых ресурсов.

- home, Product, Roadmap, public cards и free Materials имеют stable canonical URLs,

  server-rendered content/metadata, sitemap и crawlable internal links; Library сохраняет stable
  canonical URL и server-rendered metadata, но browser-owned catalog загружает через BFF;
- canonical адрес продукта — `/products/<slug>` (решение владельца 30.09.2026, #808); прежние
  `/products/<slug>` и `/series/<slug>` со всеми вложенными адресами отвечают постоянным
  перенаправлением на `/products/`, поэтому старые ссылки и закладки работают, а в sitemap остаётся
  один адрес;
- home, Material и Product отдают полную карточку ссылки: `openGraph`, `twitter`, canonical и
  `og:locale`. `metadataBase` читается из среды выполнения, поэтому перенос домена не требует
  пересборки. Library, Roadmap и витрина Product сохраняют server-rendered заголовок, но пока
  не отдают карточку ссылки и canonical: для них нужен request-time рендер;
- картинка карточки — обложка материала или руководства, а без обложки — сгенерированная
  карточка с названием страницы. Пустого предпросмотра не бывает; адрес доставки обложек открыт
  в `robots.txt` отдельным правилом;
- sitemap перечисляет руководства через фасеты каталога материалов, поэтому продукт без
  опубликованных материалов остаётся доступным по своему адресу, но в карту сайта не попадает.
  Темы — фильтры Главной `/?topic=<slug>`, без отдельных страниц, metadata и записей sitemap;
  прежние `/topics/<slug>` постоянно перенаправляются на отфильтрованную Главную.
  `/sitemap.xml` перечисляет части `/sitemaps/[id].xml`; каждая часть содержит не больше 50 000
  адресов суммарно для постоянных страниц, продуктов и материалов. Обход каталога продолжается
  до конца; повторившийся курсор — ошибка ответа, а недоступность сохраняет постоянные адреса;
- временная недоступность зависимости не отвечает `noindex`: опубликованный адрес не покидает
  поиск из-за сбоя;
- closed card может индексироваться, но closed body отсутствует в HTML, RSC, structured data,
  search response и shared cache;
- draft, preview, admin, Account, Member Profile и MCP surfaces имеют `noindex` и не
  входят в sitemap.

### Accessibility и responsive behavior

- critical journeys работают keyboard-only с видимым focus, semantic landmarks/headings,
  accessible names и announced errors;
- editor, tables, code, player, upload progress и access states имеют non-pointer alternatives;
- UI PR содержит mobile/desktop evidence, keyboard + screen-reader smoke и не имеет
  serious/critical findings automated accessibility audit;
- reduced motion, text zoom и narrow viewport не скрывают content или controls.

### Performance и correctness

В repeatable agreed test setup с зафиксированным fixture corpus:

- public server response p95 не выше 800 ms, protected non-video page p95 не выше 1.5 s без
  пользовательского email/Telegram interaction;
- Library search p95 не выше 300 ms на 10 000 Material projections и representative RU/EN set;
- public critical pages укладываются в LCP 2.5 s, INP 200 ms и CLS 0.1 на согласованном mobile profile;
- query plans, pool limits и payload/document limits измеряются до добавления cache/service;
- Library availability batch из `N <= 100` Materials делает один bulk facts load и не более одного
  Account facts и локальных Product Access facts; provider calls в request path равны нулю;
  authoritative delivery загружает одно Material body; `N=1` и `N=100` acceptance считает
  queries/calls;
- correctness scenarios из [testing contract](#testing-enforcement-and-adr-timing) входят в
  согласованный fixture corpus и repeatable setup.

## Production foundation order

1. **Local contract:** этот документ, синхронизированный brief и glossary закрывают Platform #16.
2. **Engineering contract:** [#27](https://github.com/sachkov-inside/platform/issues/27) сравнил
   варианты и зафиксировал [engineering organization and write contract](#engineering-organization-and-write-contract).
   [Research artifact](../research/platform-v1-engineering-contract.md) сохраняет evidence и
   rationale; #27 не меняет harness, agent instructions или production code.
3. **Historical revision baseline:** завершённые [#30](https://github.com/sachkov-inside/platform/issues/30)
   и [#31](https://github.com/sachkov-inside/platform/issues/31) поставили versioned body codec,
   validation/renderer и первоначальный revision-based authoring/read path. Owner decision #132 и
   ADR 0009 supersede-ят revision lifecycle, но сохраняют deep Materials module и body schema.
4. **Mutable Material convergence:** [#133](https://github.com/sachkov-inside/platform/issues/133),
   поставленный [PR #135](https://github.com/sachkov-inside/platform/pull/135), перенёс published
   содержимое в один mutable Material, удалил revision/history interfaces и поставил full-state
   Save, finite publication states, contentVersion conflicts и immediate projections.
5. **Application consumers:** после #31 production Reader и Library поставляются законченными
   vertical slices: [#89](https://github.com/sachkov-inside/platform/issues/89) соединяет public
   Material read с production route, [#90](https://github.com/sachkov-inside/platform/issues/90)
   поставляет real catalog, а [#91](https://github.com/sachkov-inside/platform/issues/91) и
   [#93](https://github.com/sachkov-inside/platform/issues/93) последовательно добавляют RU/EN
   search, URL facets/sort и Topic/Series/related navigation. Safe agent authoring
   [#29](https://github.com/sachkov-inside/platform/issues/29) поставлен
   [PR #154](https://github.com/sachkov-inside/platform/pull/154) как thin MCP adapter поверх
   production Accounts, ContentAccess и того же application-owned full-state Save contract.
6. **Technical frontend foundation:** завершённая
   [#36](https://github.com/sachkov-inside/platform/issues/36) создала в существующем `apps/web`
   App Router/FSD composition, server-only backend seam, root layouts, routes/navigation
   `Главная / Библиотека / Карта` и проверяемую временную visual заглушку. Эта заглушка не является
   reusable baseline и не определяет visual/component strategy следующих surfaces.
7. **Parallel UI laboratory:** после синхронизации contract в
   [#44](https://github.com/sachkov-inside/platform/issues/44)
   [#45](https://github.com/sachkov-inside/platform/issues/45) создаёт development-only component
   workshop, semantic tokens, bounded component set и typed presentation fixtures внутри
   `apps/web`. Laboratory может идти параллельно backend capabilities, не требует
   работающего backend и не создаёт fake API/client. Exact tool и dependencies проходят отдельный
   owner brief; cloud publishing, Chromatic и любые external services требуют отдельного owner
   approval.
8. **Production shell adoption:** после #45
   [#46](https://github.com/sachkov-inside/platform/issues/46) заменяет временную visual заглушку
   #36 принятыми components/tokens в production shell, не меняя routes или backend seam. Workshop
   runtime и fixtures не входят в production graph.
9. **Production frontend surfaces:** завершённая #46 владеет shell foundation. Reader #89 и
   Library #90 продвигают принятые presentation modules и real backend data каждый в одном
   production vertical slice; #91 и #93 расширяют уже работающий Library journey. Для authoring
   [#38](https://github.com/sachkov-inside/platform/issues/38) сначала получает отдельный
   owner-accepted Storybook proof Editor/current-state Preview; после proof и working Account #49
   [#94](https://github.com/sachkov-inside/platform/issues/94) поставил production create + saved
   Draft Preview через PR #142, а [#95](https://github.com/sachkov-inside/platform/issues/95) —
   full-state Save и conflict recovery через PR #143. Каждый production ticket использует принятые
   UI public interfaces/tokens, соединяет
   их с реальными application interfaces и добавляет только component needs собственного surface;
   второй UI system, fixture data path или browser-owned business rules запрещены. #20/#21 остаются
   structural и owner-taste inputs, а закрытые #22/#23, #28, #37, #39 и superseded #40 —
   provenance, не gates.
10. **Parallel Identity/Membership track:** отдельная root Specification
   [#48](https://github.com/sachkov-inside/platform/issues/48) владеет Platform identity,
   authorization, private Account и Member Profile delivery. После repository-local sync
   #53
   [#49](https://github.com/sachkov-inside/platform/issues/49) начинается поверх завершённой #30 и
   доказывает Logto Identity → Account path параллельно #31 и UI lane.
   [#50](https://github.com/sachkov-inside/platform/issues/50) ждёт #49/#31 и проводит реальные
   protected resources через `ContentAccess` и test Membership adapter. Member Profile brief
   [#51](https://github.com/sachkov-inside/platform/issues/51) может идти сразу параллельно;
   production persistence использует #49, а production UI — принятую #45/#46 foundation.
   Одновременно [Workspace #60](https://github.com/sachkov-inside/workspace/issues/60) может
   bootstrap-ить Telegram provider lane после принятой Workspace Specification #65, versioned
   contract из #66 и своих owner gates: завершённый Platform #50 не является его trigger.
11. **Identity/Membership convergence:**
   [#52](https://github.com/sachkov-inside/platform/issues/52) соединяет независимо готовые
   Platform consumer/Member Profile и Telegram provider implementations через versioned HTTP
   adapter и общий conformance corpus. Platform сохраняет ownership Membership Entitlement и
   каждого final `ContentAccess` decision; integration или provider availability не дают
   production GO.
12. **Feature-complete candidate:** author/MCP, content, Kinescope, private resources, Membership,
   reading activity и UI journeys проходят end-to-end application verification; актуальные
   Materials опубликованы через общий authoring Save по
   [контентной границе](../product/platform-mvp-brief.md#контент).

Identity/Membership dependency graph:

```mermaid
flowchart TD
    S65[Workspace #65: Identity/Membership Specification] --> C66[Workspace #66: shared contract]
    C66 --> P53[Platform #53: local contract sync]
    C66 --> B60[Workspace #60: Telegram repository bootstrap]

    DRAFT[Platform #30: create/revise] --> ID49[Platform #49: IdP + Account]
    P53 --> ID49
    ID49 --> ACCESS50[Platform #50: ContentAccess + test adapter]
    LIFE[Platform #31: publish/read] --> ACCESS50

    S65 --> PROFILE51[Platform #51: Account + Member Profile brief]
    ID49 -. persistence input .-> PROFILE51
    LAB[Platform #45] --> SHELL[Platform #46]
    SHELL -. production UI input .-> PROFILE51

    B60 --> TG[Telegram root Specification + provider]
    ACCESS50 --> JOIN52[Platform #52: end-to-end convergence]
    PROFILE51 --> JOIN52
    TG --> JOIN52
```

Граф задаёт три параллельные линии: content/application, owner-controlled UI и
Identity/Membership consumer/provider. #51 brief и Telegram bootstrap не ждут готовый #49/#50;
реальные persistence/UI и финальная integration сохраняют показанные consumer dependencies.

Текущая application specification не определяет environments, deploy/promotion/rollback,
infrastructure capacity, domains, observability, secrets operations, backup/recovery или production
GO. Отдельная Workspace specification может начаться только после feature-complete candidate, когда
существует измеренный process/data/provider/capacity profile. До этого trigger соответствующие
решения и implementation backlog не создаются.

## ADR inputs

Application ADR создаётся только если production work обнаруживает одновременно hard-to-reverse
choice, неочевидный контекст и реальный trade-off. Возможные inputs, но не обязательные ADR:

- migrations/data authority и transaction seam;
- canonical document schema, mutable Material lifecycle, safe renderer и semantic commands;
- identity provider, BFF и token mapping после proof;
- `ContentAccess` placement и conformance surface;
- private Asset delivery mechanism;
- Kinescope upload/reconciliation/strict authorization mechanics;
- UI component/primitives strategy, только если laboratory и production adoption докажут
  hard-to-reverse trade-off; standalone proof #23 не является prerequisite.

## Provenance

- [Platform #48: Identity, Authorization и Member Profile root Specification](https://github.com/sachkov-inside/platform/issues/48)
- [Workspace #65: cross-repository Identity/Membership Specification](https://github.com/sachkov-inside/workspace/issues/65)
- [Workspace #66: accepted Identity/Membership contract sync](https://github.com/sachkov-inside/workspace/issues/66)
- [Workspace Identity/Membership v1 contract](../contracts/identity-membership-v1.md)
- [Platform #27 owner architecture decisions](https://github.com/sachkov-inside/platform/issues/27#issuecomment-5378336463)
- [Platform #19 integrated frontend owner decision](https://github.com/sachkov-inside/platform/issues/19#issuecomment-5382270492)
- [Platform #44: parallel UI laboratory owner correction](https://github.com/sachkov-inside/platform/issues/44)
- [Platform #22: whole-screen concept gate canceled](https://github.com/sachkov-inside/platform/issues/22#issuecomment-5379019538)
- [Platform #23: standalone component proof canceled](https://github.com/sachkov-inside/platform/issues/23#issuecomment-5379019592)
- [Platform #40: separate design lane superseded](https://github.com/sachkov-inside/platform/issues/40#issuecomment-5382373045)
- [Workspace Platform v1 specification](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/history/workspace/specifications/platform-v1.md)
- [Workspace #39: current publishing audit decisions](https://github.com/sachkov-inside/workspace/issues/39)
- [Workspace #41: Telegram Membership boundary](https://github.com/sachkov-inside/workspace/issues/41)
- [Workspace #42: Kinescope lifecycle](https://github.com/sachkov-inside/workspace/issues/42)
- [Workspace #54: provider-neutral ContentAccess](https://github.com/sachkov-inside/workspace/issues/54)

## Progress и personal discovery: согласованное расширение 2026-09-06

[ReadingActivity](reading-activity.md) владеет ручными отметками всех форматов, атомарной историей
переходов и вычисляемым результатом Product. [Personal Home](personal-home.md) владеет продолжением
незавершённого по реальным открытиям и Videos-owned resume для любого authenticated Account.
[План аналитики автора](../product/author-analytics-plan.md) отделяет будущие посещения/views от
reading state, Telegram clicks и оплаты. Контракты ещё не означают runtime delivery; их native
Specification/Tickets содержат порядок и owner gates.

### Legacy Practice review context (#785, migrated by #1710)

Product Tasks are the current assignment mechanism. Authored originals remain in Content.
The local importer, reviewed release and delivery read a legacy package without rewriting its bytes;
when its Material has one explicit Product/chapter owner, they transfer its complete business inputs,
expected outcome, freedom and criteria through the Task importer. Criterion IDs/evidence remain
unchanged and legacy unqualified requirements become explicitly required criteria. The source package
fingerprint and original legacy records remain in the journal; historical uncertain operations keep
separate original keys and receipts. A conflicting existing Task/binding or absent/ambiguous ownership
fails before writes, rather than selecting a Product from its title.

Migration0111 preserves every original persisted Practice row, source binding, digest, practiceVersion,
Material content version, provenance and associated completed import receipts in an immutable audit.
Original Practice definitions remain in historical storage; immutable receipt tables support exact historical lookup. Unique explicit Programme ownership
permits a new embedded Task with the exact requirements and independent Task Version1. An exact
existing Task/source/embedded binding records its current identity/version without rewriting any Task
Version or submission. Unowned, ambiguous, conflicting, stale and invalid-digest records remain passive
with an explicit disposition. Practice version and Task version are never equated.

The native review matrix now reads `learning_task_read` with the Task serializer and complete pinned
Material context. It retains whole-content/part hashes, all-part/end-marker checks, observed local
evidence, one-scope questions and sandbox/write evidence. Synthetic success does not prove learning,
production onboarding or editorial acceptance. The external Content technical transfer/source readiness
is distinct from author acceptance of the course.

The old `learning_practice_read`, `GET /library/materials/:slug/practices` and
`/authoring/import/practices` routes are removed in #1712. The separate authorized
`POST /authoring/history/practice-receipts` performs only an exact actor/key/request lookup of an
existing immutable receipt. It neither executes Practice nor supplies current learner context. Both public and private Material
routes use only the explicit Material-bound Task descriptor and the existing Task workspace, even
when the historical Practice row still exists. Current setup instructions direct learners to Task
reads and submissions; legacy protocol tests remain separate from current UI/Storybook claims.
The production access pass uses Task reads for
positive assignment coverage and retains an explicitly named retired-Practice denial probe. Its
unpublished free-Task case stays deferred rather than republishing a retired source as a fixture.

#### Product Tasks on the participant surface

Source: [Platform #946](https://github.com/sachkov-inside/platform/issues/946), specification
[#939](https://github.com/sachkov-inside/platform/issues/939), [ADR 0030](../adr/0030-guide-task-module.md).
The `product-tasks` Module registers five tools and one prompt on the same `/learning` surface; the
surface stays without author permissions. `learning_task_submit` records only the calling Account's own submission.
`learning_task_review_update` records their current review separately from saved submissions.
The [agent-led submission contract](task-submission-agent-workflow.md) owns progress updates,
agent-only versioned `reviewGuidance`, connection help and learner report presentation (#1504).

- `learning_tasks_list` (`productSlug` optional): published tasks the Account can open, in Product,
  chapter and in-chapter order, with code, Product, chapter, title, current Task Version and the
  Account's latest submission time.
- `learning_task_read` (`code`, `part`, pins): the current Task Version definition (v1 `situation`,
  `result`, `freedom`, or v2 `intro`, `freedom`, criteria with explanations and optional advice;
  `criteria[]` keeps `level: required | additional` and `acceptableEvidence`), review procedure v5 and the
  published related Materials with availability, as canonical JSON parts. `contextVersion` pins the
  task, version, definition digest and protocol version; `contentSha256` pins the whole payload.
  Later parts require both; a mismatch answers `task_context_version_mismatch` or
  `task_content_changed`. A task without access answers `task_not_available`.
  V1 result items accept up to16000 characters, like the original Practice outcome; its130KiB
  envelope includes the explicit criterion levels added by migration without truncating a128KiB
  legacy definition. V2 retains its128KiB envelope. Existing versions keep their original bytes/digests.
- `learning_task_submit` (`code`, `taskVersion`, `submissionKey`, `reviewReport`, `note`,
  `serviceMark`, optional `reviewRunKey`): annotations `readOnlyHint: false`, `destructiveHint: false`,
  `idempotentHint: true`. The report covers every criterion of the submitted version exactly once;
  a version that is no longer current answers `task_version_changed`. The same key with the same
  content returns the first receipt; with other content, `idempotency_conflict`.
- `learning_task_submissions` (`code`): the Account's own submissions, newest first, with version,
  report, note, service mark and Author Feedback.
- Prompt `review_task` (`code`): procedure v5 word for word, the same text `learning_task_read`
  returns.

Access is decided by ContentAccess on the `productTask` resource at every read, list and submission.
`PRODUCT_TASK_SUBMISSIONS_ENABLED` gates submission; with it off, `learning_task_submit` answers
`submissions_disabled`. Platform stores no model output of its own, grades nothing and never fetches
the repository URL a submission names.

`POST /authoring/import/tasks/validate` checks an authored task without its placement and returns
the current revision; `/apply` is author-only (`materials:manage`), idempotent by key, serialized
per code and compare-and-set on `expectedRevision` (`null` only for creation). It refuses an unknown
or archived Product, a chapter outside it and an unknown related Material. A changed definition digest
creates Task Version N+1; title, access, chapter, order, related Materials and publication advance
only the revision; an unchanged state writes nothing. The code is immutable and unique, and its
source ID must name it. The optional `afterMaterialSourceId` (#947) names the Material of the same
chapter right after which the programme shows the task; `null` or its absence puts the task at the
start of the chapter, and a Material outside the chapter answers `after_material_not_in_chapter`.
Moving the task advances only the revision.

#### Course package v2 and format c Tasks (#1194)

Source: [Platform #1194](https://github.com/sachkov-inside/platform/issues/1194), paired with
[Content #55](https://github.com/sachkov-inside/inside-content/issues/55). The exporter contract was
checked at Content commit `3deeba8d6cfe48e40184cde6bfd34e6b65802ce2`.

The authoring package accepts envelope `schemaVersion: 1 | 2 | 3`. Before asset uploads or other writes,
`loadPackage` checks its version and every `requiredFeatures` entry. Current v3 packages require `canonical-product-source-v2`; v1/v2 envelopes remain historical input. Supported features are
`material-task-v1`, `task-c-v2`, `exercise-v1`, `step-breaks-v1`, `github-anchors-v1`, `image-variants-v1`,
`collapsible-callouts-v1`, `bounded-content-v1`, `svg-images-v1`, `product-topics-v1`, `material-update-note-v1`, `glossary-v1` and `canonical-product-source-v2`; unknown features, including the retired `quiz-v1` and `quiz-multiple-v1`, are refused by name.
With `svg-images-v1` in the receiver's `packageFeatures`, the client uploads an `image/svg+xml` Material image unchanged;
a receiver without it gets a PNG rendered from the SVG.

Import contract (#1672). `GET /authoring/import/materials/environment` returns the runtime `mode` and
`contract: { version, packageFeatures }`, owned by
`apps/backend/src/modules/materials/domain/authoring-import-contract.ts`. The client refuses before any write
when the version differs from its own or a package feature is missing on either side. Contract `2` requires `canonical-product-source-v2` and exposes
`GET /authoring/import/materials/state?namespace=NS` and `GET /authoring/import/tasks/state?namespace=NS`
(`materials:manage`): every source-owned Material of the namespace with identity, slug, version, access,
publication, source path/revision/commit and Product memberships, and every Task with identity, code,
Product, chapter, position, placement, revision, access, publication and the provenance commit of its current
version. Current Material Source is strict `{version:2,id,path,revision,commit?}` and metadata uses
`productIds` for writes and `productMemberships` for reads. Old Sourcev1/`seriesIds` requests are accepted
only by authorized `POST /authoring/history/material-receipts`, which reads an exact stored receipt
without applying an old command. An imported Material source may name `commit`, the Content commit it came from; the receiver stores it
and an import without it clears it. `GET /authoring/materials/{id}` reports `source.commit` only when one is recorded, with no compatibility claim for old Sourcev1 strict readers. `bounded-content-v1` (`selection.contentOnly`) writes only the selected
existing Materials and Tasks and keeps target policy; [content-only delivery](../runbooks/authoring-preservation.md)
owns the procedure.
Quiz integration (#1283, #940) imports Content `readerBlocks`, including the full explanations,
while the search extraction includes only the question. The Reader never renders the raw key section.

Callout signs survive Markdown import into Materials and Task c pages (#1196). `-` maps to
`collapse: collapsed`, `+` to `collapse: expanded`; absence of the sign keeps an ordinary callout.
The optional document attribute accepts null or absence for old blocks; the rendered block omits
it in both cases. The editor preserves it through serialization and clipboard HTML. Titles and
nested Markdown bodies remain in the block; fenced examples stay code. Reader, Task c and author
preview use native disclosure controls for signed callouts. Temporary semantic UI awaits the
Storybook visual integration in #1278.

Definition v1 keeps its `situation`, `result`, `freedom` and `requirement` fields. Definition v2 adds
`format: c`, `intro`, `freedom` and criteria with `id`, `level`, `task`, `explanation`, optional
`advice` and `acceptableEvidence`. Criteria have unique IDs, at least one required item, and
nonempty evidence lists. Unknown definition fields are rejected. A definition change creates a new
Task Version; earlier submissions keep their original version and criteria.

The package's `tasks[].page` keeps the original Material-shaped page metadata, Markdown, links,
images, cover and artifacts. The Task stores this source page separately from its rendered
MaterialBody and source-reference maps. Page changes advance the Task revision, not the requirements
version. Task title comes from the definition's YAML; the page heading uses `page.title`.

The Task Reader uses the production MaterialBody renderer. It preserves the authored page,
«Что нужно сделать», explanations and «Что решаешь сам», folds signed callouts according to their initial state (#1196), and moves
an explicitly authored «Материалы к заданию» section before the instructions. When that section is
absent, related metadata alone does not create a general materials block. Inline study links stay
in the authored document; Tasks without an authored page retain their legacy related-Materials block.
Submission controls and history stay near the end (owner correction 15.10.2026, #1427). The current v2 Reader definition excludes
`acceptableEvidence`; the learning MCP receives the complete definition. MCP resolves local
Markdown links through the same source map as the page without rewriting stored authored text.
Source links may target either a Material or a Task. Asset delivery checks access to the Task and
its current page reference, then delegates to Assets; it never publishes the technical asset owner.

For existing Materials asset upload and cleanup, each Task page uses a private technical draft
with the distinct source key `inside-task-page:<namespace>:<code>`. It holds image, cover and file
references, stays outside Product composition and the feed, and uses closed access. It is an asset
owner, not a second public course item. Task access determines delivery to the reader.

`selection.taskIds` lists only Tasks, while chapter and Product `materialIds` list only Materials.
The order in `tasks[]` orders Tasks within their chapter. `afterMaterialId` places a Task immediately
after that chapter's Material; absence places it at the beginning. Neither placement duplicates a
Task nor adds a Material ordinal.

A null Task access is a preview conflict until an explicit access decision. Release preview accepts
repeatable `--task-access CODE=free|closed`, validates codes and choices, and persists the decision
in its fingerprint. Apply uses only that saved decision; canonical package bytes remain unchanged.
The Material default never makes it free. If a Material already owns the Task source key, preview reports a
Material-to-Task migration conflict. Apply refuses that migration, keeps the Material and its
reading history and links, and creates no Task duplicate. Migration and real course transfer require
a separate reviewed release decision; #1194 does not delete or archive the old Material.

#### Product Task page and programme (#947)

Source: [Platform #947](https://github.com/sachkov-inside/platform/issues/947); the owner accepted
the look by prototype on 05.10.2026: the page is variant A «Документ», the programme places tasks
in author order (variant 2).

- `/products/<product-slug>/tasks/<code>` prefetches public course composition and keeps session,
  requirements and submissions in an uncached personal boundary (ADR 0027). The browser retains
  a visited task for the same 60-second window as lessons; submission writes refresh that route.
  An open v1 task first shows related Materials with explicit studied progress, then «Ситуация»,
  «Результат», «Обязательно», «Дополнительно» and «Свобода», followed by the separate «Сдача задания» workspace.
  It contains short instructions, inline MCP setup help, a folded manual form and «Мои сдачи»,
  as defined by the [agent-led submission contract](task-submission-agent-workflow.md). A task the reader cannot open shows only its title and chapter and
  leads to the programme; an unknown code, a code of another Product and a withdrawn task answer 404.
- `GET /library/products/{slug}/tasks/{code}` (`readProductTaskPage`, optional Account) answers
  `access: open` with the current Task Version, procedure, related Materials and
  `submission.accepting`, or `access: closed` with the code, title, Product and chapter only; it
  answers `task_not_found` for the 404 cases.
- `GET /accounts/current/product-tasks/{code}/submissions` (`listOwnTaskSubmissions`) lists the
  Account's own submissions with source, version, note, agent report, manual text report, repository and Author
  Feedback, the current `reviewProgress`, and the criteria of their versions. Own saved history
  remains readable after Product access is revoked or the Task is withdrawn; another Account's
  history stays isolated. A closed Task page shows this saved history without current protected
  requirements or new submission controls. Fresh reads and submissions still require current access.
  Agent-only guidance
  is omitted from HTTP responses. The task page polls through `GET /api/product-tasks/submissions`.
- `POST /accounts/current/product-tasks/{code}/submissions` (`submitProductTaskForm`) takes
  `taskVersion`, `submissionKey`, `note` (1–1000 characters), optional `repositoryUrl` and
  optional `reportText` (up to 20 000 characters) and records a `form` submission. The learner never
  sends a branch or a commit. It obeys the same `PRODUCT_TASK_SUBMISSIONS_ENABLED` setting and
  answers `submissions_disabled`, `task_version_changed`, `submission_rate_limited` and
  `idempotency_conflict` like the MCP tool. The browser reaches it through
  `POST /api/product-tasks/submissions`.
- The Product programme read (`readPublishedProduct`) carries `chapters[].tasks[]`: code, title,
  access, `afterMaterialId`, the viewer's availability and the viewer's latest submission time.
  The programme draws each task after its Material or at the start of its chapter with
  «Сдано <дата>»; Material ordinals, batching and Product Progress stay Materials only.

#### Author submissions section (#948)

Source: [Platform #948](https://github.com/sachkov-inside/platform/issues/948),
[accepted proof and production integration #1351](https://github.com/sachkov-inside/platform/issues/1351).
The accepted proof establishes composition A: a list followed by a separate submission page.
Production visual acceptance is recorded separately on #1351.

- `/authoring/submissions` reads the author session before rendering. It lists submissions newest
  first. Product, chapter and task filters use `productId`, `chapterId` and `task`; `cursor` selects
  a list page. `submission` opens a single submission, including one outside the current list page.
  Returning to the list retains its filters and cursor. Search and outcome filter the current page.
  Missing or malformed submission addresses show a not-found state. Published and unpublished tasks
  retain their submissions, including tasks whose chapter was removed.
- A submission shows a current active profile name, falling back to the current Telegram name or
  username. This author-only name projection exposes no profile biography, avatar or public profile
  address. Contact lookup uses the exact current confirmed binding through Telegram's authenticated
  interface. Both applications recheck that binding after lookup. Missing, unavailable and username-
  free contacts have explicit labels; no contact is taken from learner notes or reports.
- The short summary is optional for backward compatibility. The result is derived from the saved
  report and its immutable Task Version: a required violation means changes; every required
  criterion confirmed means passed; otherwise evidence is missing. Additional criteria do not block
  success. Every saved MCP report is counted in the learner/task history across requirement versions,
  with the first passed attempt number. A form without a report and an exact idempotent retry add no
  attempt. Unsaved checks, agent dialogue and work between checks are not recorded.
- Criteria, full report, project and note are collapsed by default. Reports render as plain text;
  repository links require HTTP(S). The author can leave an optional comment immediately below the
  result. Existing feedback marks remain readable and are preserved when editing a comment; the new
  form offers no author grade or acceptance control.
- `GET /authoring/product-tasks/submissions` (`listAuthorTaskSubmissions`, `materials:manage`) accepts
  optional `submissionId`, `productId`, `chapterId`, `taskCode`, `cursor` and `limit` (1–100, default 25).
  It returns filter Products, submissions with current contact and self-check metadata, immutable
  criteria, `history` for a selected submission and `nextCursor`. The row cursor carries the Product,
  chapter, task and feedback filters; changing, adding or removing one on continuation returns 400
  `invalid_request_shape`. UUID scope compares canonical values. A stale cursor makes Web read the
  first page. The selected read ignores the cursor
  but retains the Product/task scope. Without the permission it returns 403 `forbidden`.
- `PUT /authoring/product-tasks/submissions/{submissionId}/feedback` (`saveAuthorTaskFeedback`,
  `materials:manage`) accepts `comment` (up to 4000 characters or `null`) and `reviewed`. The existing
  mark semantics remain: its first time persists until removed; an empty comment without a mark
  removes feedback. The browser uses `PUT /api/authoring/product-tasks/feedback`; layout-owned drafts
  survive client navigation, loading, filters, failures and pagination, ending on document reload.
  The learner reads feedback on the task page and through `learning_task_submissions`.
- Review Protocol v4 recommends a fresh agent session, read-only checking and fixing in a later step.
  MCP provides the task context and criteria; Platform does not inspect the repository or guarantee
  agent independence. Before saving either a failed or successful completed report, the agent shows
  the exact summary, criteria, note and service mark and waits for learner confirmation. The existing
  Task Version and exact-content idempotency checks still apply.


#### Static course image variants (#1195)

Package v2 `materials[].imageVariants` and `tasks[].page.imageVariants` map the original Markdown
image source to four assets: `wideLight`, `wideDark`, `tallLight`, `tallDark`. The package requires
`image-variants-v1`. The four assets are all PNG, or all SVG (#2041); one asset may stand in several
keys, and a wide/tall SVG pair names the wide file in `wideLight` and `wideDark` and the tall file in
`tallLight` and `tallDark`. Before any uploads or writes, load rejects incomplete sets, unknown
sources, missing asset records, a set that mixes PNG and SVG and an original image outside its set;
package asset checks still verify all bytes and checksums. Each distinct asset uploads once. Image blocks keep `sourceSrc`, the four uploaded asset IDs, ALT and caption.
All four assets remain referenced for access checks and cleanup; editor saves and repeated imports
preserve their relation. Ordinary single-asset images retain their delivery path.

The Reader and Task c page reuse the existing image and full-screen viewer. They choose the wide
composition at an image column width of at least 560 CSS pixels, and the tall composition below it.
They choose light or dark from the effective column theme and react to width and theme
changes. The public application shell currently fixes the light theme; this capability does not add
a theme switch. The viewer opens the selected composition. `scene.js` and `DURATION` have no
execution path in this feature; the importer consumes static image assets only.

#### SVG figures in the Reader page (#2041)

A Material image marked `format: "svg"` becomes part of the Reader page, as on claude.dev: its text
is real text, selectable and found by page search, and its ALT is the figure's accessible name. A
wide/tall pair follows the composition rule above; only the selected file is read.

1. Reader reads the selected variant with `fetch()` from its usual protected address and runs
   `checkInlineSvgMarkup`: the upload allowlist plus the figure scope rules. The root `<svg>` has
   `id="fig-<name>"`; every other `id` and every `#id` reference starts with it; every selector
   starts with an id selector of the figure and the root is not followed by `+` or `~`; a style rule
   nests no rule; a keyframes name starts with `a-` or with the root id.
2. The checked markup is parsed as XML and placed in the page's DOM, not a shadow root: WebKit's
   find in page does not search shadow trees. The selector rules keep figure CSS off the page; the
   figure's id rules outweigh page element and class rules, and inherited properties, custom ones
   included, still reach it. The layer around the figure has `contain: strict` and
   `overflow: hidden`, so a rule on the figure's root, such as `position: fixed`, cannot draw
   outside its frame.
3. The figure's host sets `--fig-play: paused` until a quarter of the figure, or a quarter of the
   screen height for a taller figure, is visible, then `running`. A figure's animated rules use
   `animation-play-state: var(--fig-play, running)`, so the same file animates at once inside
   `<img>`. `prefers-reduced-motion: reduce` is the figure's own rule.
4. The zoom button opens the existing viewer with the same checked markup through a `blob:` image.
5. A file that cannot be read or fails the checks, including a #2025 SVG without a figure id, is
   shown through `<img>` as before; without JavaScript the server's HTML shows it as an image. The
   editor canvas, the Task c page and other image surfaces keep `<img>`. Platform does not check
   that a figure id is unique on the page: the same figure twice resolves its `#id` references to
   the first copy, which draws the same content.

## Unified Product buyer journey — #1442–#1444

The Product checkout, bank return, purchases and programme use the accepted buyer composition from
proof PR #1449. The production route restores the latest own Product purchase from the server;
server authorization checks every purchase reference. Opening a bank return proves no payment.
Polling continues while payment, fulfillment or a receipt is unsettled. A confirmed payment does
not present ready access until fulfillment and the current Product entitlement allow it.

The purchases surface names Products, amounts and payment/access states. It links directly to the
Product programme or its ongoing checkout. Current access remains separate from financial history.
Subscription, renewal and saved-card controls are absent. Receipt and refund details remain available.

For a buyer with active paid access to this specific Product and its community, incomplete onboarding is the first programme section
and the default on a new visit. Its steps are Telegram linking, joining that Product's configured
group and starting learning. Explicit programme return links keep their target. Programme and Materials
remain available. Completed onboarding disappears from desktop and mobile navigation.
Learning-start persistence is independent of the current lesson composition.

[The access model](../product/access-model.md#единая-выдача-доступа-решение-владельца-23102026)
owns Product acquisition, preservation and owner withdrawal. [ADR 0040](../adr/0040-unified-product-access.md)
owns the current module-boundary rationale; Git retains the historical-policy trade-offs. This implementation does not authorize
new sales, group changes or legal-edition publication; the legal edition for this model is purchase
edition 7, accepted and published through #1464.

## Individual one-time payment links — #1450

The owner can issue a transferable link for one existing Product's one-time payment option. The owner chooses a final RUB amount or an integer percentage discount. The link fixes its amount and composition; it does not publish or reprice the public Offer. It sells at its saved amount whatever later happens to the public price: base-price edits, automatic promotions, publication and unpublication do not affect it, because unpublication only removes the price from the storefront. Closing sales means archiving the price or the Product; that stops every unused link (owner decision of 31.10.2026). Free access uses the existing manual grant path. Optional expiry uses Europe/Moscow in the owner form; no expiry means until successful purchase or revocation.

The first successful buyer receives the normal Product benefits. The buyer signs in, sees actual terms and applicable legal editions, accepts by pressing the payment button, and uses the existing quote, payment, receipt and grant path. The link survives sign-in and bank return. Opening a return URL proves no payment. Private entry uses no shared cache, no indexing and no referrer to other sites; same-origin requests keep their real Origin, so sign-in and checkout pass the origin check.

Quote creation and payment initiation recheck the link. Concurrent purchases reserve only once. A begun or uncertain payment retains its reservation until an authentic bank result. A definitive failure permits retry; a confirmed purchase consumes the link permanently, including after refund. Revocation is available before payment begins and does not revoke an existing purchase. Composition changes invalidate unused links; public publication or base-price changes do not change their saved amount.

The owner can recover issued links through a paginated list, copy their URL and revoke unused links. Issuing or copying sends no message. The accepted layout A comes from #1500 at `48f2fc49320c77b3fe632868aa847ff99df3a761`; the production implementation requires its own visual acceptance. New links are accepted on purchase edition 7 (#1464); links accepted earlier keep their own edition.

The former survey-specific issuing form is replaced by this common workflow. Survey eligibility is checked manually. Historical survey counts and issued-code facts remain readable in a read-only archive; existing codes and compatibility endpoints are preserved.


## Embedded practical lessons

[Material Task v1](material-task-v1.md) extends Product Tasks with an optional primary Material binding
and programme visibility. Embedded practice reuses the existing submission workspace and MCP protocol;
it adds no independent programme item. Legacy Task URLs and history remain available. Standalone Tasks
retain their prior behavior. Task publication/access and Material reading progress remain independent.
