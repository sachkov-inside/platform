# Переход Series → Product

Контракт [#448](https://github.com/sachkov-inside/platform/issues/448) реализует принятую
[модель Workspace](https://github.com/sachkov-inside/workspace/pull/160).
После [Workspace #181](https://github.com/sachkov-inside/workspace/issues/181) общая пользовательская
категория Product называется «Продукт»; определения находятся в [GLOSSARY](../../GLOSSARY.md).
Этот документ сохраняет технический контракт перехода Series → Product. Material остаётся самостоятельным и переиспользуемым;
его формат `guide` означает «Гайд». Глава руководства и video chapter с таймкодом — разные понятия.
Новые главы, артефакты и расширенный импорт относятся к #449.

## Среда выполнения

Уточнение владельца от 08.09.2026: переход выполняется локально. Production пока не рабочая
среда продукта и не содержит ценных пользовательских данных для переноса. Текущая задача
не требует подключения к production, поэтапного деплоя или проверки после деплоя.
Production обновляется одним отдельным согласованным шагом после готовности локальной версии.
Сохранность ниже относится к локальным данным, авторской базе и совместимости consumers.

## Сохранение данных

Каждая Series становится ровно одним Product с тем же UUID и slug. Prisma-модели `Product`,
`ProductMembership`, `PublishedMaterialProductMembership` отображаются на прежние физические
`materials.series`, `series_memberships`, `published_material_series_memberships`.
Миграция не копирует строки и не изменяет SQL schema, ledger или checksum старых миграций.
Это позволяет одновременно обслуживать старые и новые consumers без двойной записи.

Состав, ordinal, step_group, версия порядка, обложки, archived_at, черновики, публикации,
shared Materials и их contentVersion сохраняются. ReadingState остаётся отношением Account/Material;
Videos продолжает владеть Video identity и resume. Повторное использование не создаёт вторую
отметку. Прогресс рассчитывается по прежнему опубликованному составу, без искусственной главы.
Доступ и коммерческие права при переименовании не меняются.

Повтор запуска миграций — обычная проверка неизменного ledger. Откат приложения на предыдущую
версию использует те же таблицы и данные; обратного SQL или удаления Product не требуется.
Новые UUID, смена slug, пересоздание Materials и перенос прогресса не входят в этот переход.

## HTTP, MCP и ссылки

Публичная страница продукта — `/products/:slug` (решение владельца 30.09.2026,
[#808](https://github.com/sachkov-inside/platform/issues/808)); `/products/:slug` и `/series/:slug`
постоянно перенаправляются туда. Страницы автора — `/authoring/products`, `/authoring/products/:seriesId`;
старые `/authoring/playlists/...` остаются рабочими страницами той же реализации.
Параметры `from`, `page`, `at` сохраняются. Reader принимает оба вида адресов руководства,
сохраняет явно выбранный состав. При прямом входе в Material Reader выбирает руководство, только
когда Material входит ровно в одно (решение владельца 31.10.2026).
Ссылки каталога ведут в `/products/`.

Новые операции HTTP используют существующие авторизацию, ошибки, cache policy и application calls:

| Операция | Новый адрес | Совместимый адрес |
|---|---|---|
| Чтение | `GET /library/products/:slug` | `GET /library/series/:slug` |
| Состав для автора | `GET /authoring/products/:productId/order` | `GET /authoring/series/:seriesId/order` |
| Изменение состава | `PUT /authoring/products/:productId/order` | `PUT /authoring/series/:seriesId/order` |
| Прогресс | `GET /reading-activity/products/:productId` | `GET /reading-activity/series/:seriesId` |
| Продолжение | `GET /reading-activity/product-continuation/:slug` | `GET /reading-activity/series-continuation/:slug` |

Каждая операция имеет свой operationId; старые специализированные операции отмечены deprecated
в OpenAPI. Generated Web client строится из этих деклараций, Web использует новые операции.
Collection API принимает `kind: product` и возвращает `kind: product`; старый `kind: series` остаётся
совместимым запросом и ответом над теми же записями.

Стабильные wire-поля `seriesId`, `seriesIds`, `seriesMemberships`, `series`, `playlists`,
ошибки `series_*`, фильтр/сортировка `series` и ключи локального состояния сохраняются как
явный контракт совместимости. Они означают Product и не создают другую сущность. Их изменение
потребовало бы отдельного версионированного API и миграции сохранённых команд; такой разрыв
не нужен для первого перехода. Формат Material `product` остаётся неизменным.

MCP предлагает `product_load_composition` и `product_save_composition` с `productId`.
Старые `playlist_load_composition` и `playlist_save_composition` с `seriesId` остаются aliases.
Оба пути используют те же проверки Account, optimistic version и атомарное сохранение.
`content_collection_*` поддерживают `kind: product`; новые инструменты не публикуют автоматически.

## Engineering Content

Первый проход сохранил три редакционных комплекта 1:1, Material IDs, источники, таймкоды,
статусы проверки и медиа. Доказательства этого прохода остаются в [evidence](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-448/README.md).

Позднее владелец отдельно одобрил перенос авторской базы в `products/`, главы и включение внешних
сервисов в инфраструктурное руководство. Это изменение редакционного состава после миграции,
а не потеря третьего комплекта. Текущие YAML, CLI, шаблоны, оглавления и сохранность переноса
принадлежат `docs/guide-migration.md` в Engineering Content. Последующие редакционные дополнения
сохраняются; Platform не откатывает базу к прежнему снимку или `series.yaml`.

Локальные главы не импортируются в Platform в этом переходе. Их расширенный перенос принадлежит
#449; подготовка metadata не является публикацией, авторским одобрением или production-переносом.

## Проверка и поставка

Приёмка использует локальный inventory, сохранность исходных редакционных комплектов, тесты и UI evidence.
Ранее снятый read-only snapshot тестовых production-записей оставлен только как история
в [evidence](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-448/README.md); он не задаёт обязательств production-миграции.

PR #427 владеет закрепом и отдельным редактором; #360/#363 — историей PersonalHome.
Владелец одобрил порядок: сначала merge #459 с переходом к руководствам, затем адаптация
редактора и закрепа #427 к обновлённому main с повторной проверкой совместного результата.
#448 остаётся открытой до этой интеграции; merge #459 не закрывает её автоматически.
#422 относится к домену будущей поставки: production-проверки этой ветки не блокируют
локальную приёмку #448. Существующий PR #427 объединяет итоговую проверку #425/#448. Старые authoring-адреса открывают
тот же отдельный редактор; новые переходы ведут в `/authoring/products`. Закреп использует Product
с прежним UUID. Его `seriesId`, `pinnedSeries` и физическая `home_series_pin` остаются именами
совместимости, отдельная сущность Series не возвращается. Две миграции закрепа добавляются после
текущего main ledger без изменения прежних SQL/checksum. Чужие worktrees сохраняются.
