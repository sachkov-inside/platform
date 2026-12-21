# Platform Notifications v1

Принятый контракт [#434](https://github.com/sachkov-inside/platform/issues/434); общий runtime
#436 описан в [runbook](../runbooks/notifications.md). Owner-approved RabbitMQ и оба первых сценария из Workspace #152 сохранены в
[локальном bundle](../contracts/notifications-v1/README.md). В первой поставке работают сообщения
подписки и новых материалов, не только transport abstraction для будущего источника.

## Модель и интерфейсы

Notifications — capability `notifications` в текущем Nest backend и собственный worker с первым
durable job. Сохраняются ADR 0001/0004/0005: feature slices, публичные facets и private Prisma schema.
RabbitMQ adapters принадлежат infrastructure; доменные операции не импортируют broker SDK.
pg-boss обслуживает локальные задания и sweeps; межсервисные events/delivery/results идут RabbitMQ.
Runtime #436 добавляет core/facets/email; producers подключаются в #410/#437.

| Владелец       | Интерфейс, вводимый вместе с потребителем                                                                                                                                                                                   |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Billing        | Immutable notice-ready event/outbox; `resolveNotice(event)` returns authoritative purpose, template data, recipient Account, optional purchase reference and deadline; public BillingPayments resolves an owned Order Email |
| Materials      | First-publication event/outbox; `resolveAnnouncement(materialRef, occurrenceRef)` возвращает publication identity, текущие title/reader path/contentVersion или unpublished/not_found                                       |
| Accounts       | Публичные verified email/contact revision и Account enumeration; никакого чтения чужой schema                                                                                                                               |
| ContentAccess  | Текущий доступ Account к Material через существующий публичный facet; нет provider I/O                                                                                                                                      |
| Notifications  | `acceptEvent`, `readPreferences`, `changePreferences`, `authorizeDispatch`, `acceptDeliveryResult`, `readDeliveries`, `resolveUnknown`                                                                                      |
| Telegram/email | Schema-valid command inbox, собственный effect ledger и correlated result outbox                                                                                                                                            |

Названия выше задают ответственность и требуемый результат, не пустые DI tokens. Exact HTTP schemas
публичных endpoints вводятся вместе с #436/#437; actor берётся из trusted session, не body.
Preferences: собственный Account, expectedRevision и operationId; повтор payload idempotent,
stale revision конфликт. Просмотр своей history не раскрывает provider payload/чужие recipients.
Операторские операции используют действующего владельца через Accounts и audit. Notifications
не добавляет новых администраторов и не предоставляет marketing caller служебные полномочия.

## Хранилище и доставка

В schema notifications: EventReceipt, Notification, Delivery, immutable DeliveryCommand,
DeliveryResultReceipt, PreferenceRevision, audience checkpoint и result projection. Таблицы Billing
и Materials содержат собственный outbox, атомарный с их событием. Публичный facet не даёт consumer
координировать чужие транзакции. Email effect ledger и result outbox принадлежат email sender части
Notifications; Telegram хранит свои отдельно. Миграции и serialization появляются в runtime задачах.

Обязательные уникальности: source scope + messageId; source kind + occurrenceRef + Account;
Notification + channel; Delivery + commandRevision; publisher scope + operationId;
Delivery + resultRevision. Payload conflict — ошибка, не успешная дедупликация. Fingerprint и
protocol сроки нормативны в [protocol.md](../contracts/notifications-v1/protocol.md).

EventReceipt и recoverable audience job сохраняются одной транзакцией до broker ack. Раскрытие
аудитории использует keyset batches с durable checkpoint и unique Notification key. Верхняя граница
Account.createdAt — occurredAt. История PreferenceRevision позволяет доказать opt-in до события;
current opt-in/access проверяются снова. Не хранить весь fanout в одном broker message или одной
транзакции; batch size ограничивается измеренной ёмкостью и не влияет на состав исторической аудитории.

Первая публикация получает стабильный occurrenceRef в той же Materials transaction. Existing
Material модель остаётся mutable; publication occurrence не является версией тела или restore
history. Migration фиксирует отсутствие новых событий для ранее опубликованных материалов:
republication после cutover не становится ложной первой публикацией.

Шаблоны первой версии versioned и принадлежат Notifications. Закрытые категории/kinds выбираются
по authoritative source, не caller text. Они формируют plain text и email subject из нормализованных
данных; ссылки только на configured Platform origin, и он обязан быть HTTPS везде, кроме
петлевого адреса стенда, у которого сертификата нет. Изменённый материал требует обновить
ещё не начатую command по protocol revision rules, если заголовок/ссылка стали неактуальны.
Нельзя просто подменить payload ранее поставленной команды или послать новый ID после unknown.

Purchase service email follows the [#1401 recipient policy](../runbooks/billing-contact.md#адрес-для-чека-и-служебных-писем).
Order bindings use delivery v2 in the existing email-subscription lane; verified-contact, material and Telegram commands retain delivery v1.
Both shapes and their shared deadlines, authorization and recovery rules live in the [protocol](../contracts/notifications-v1/protocol.md#order-email-delivery-v2--1401).

Notifications сохраняет сведения о неподключённом/неподтверждённом канале; не выдаёт его за sent.
Доставки каналов независимы, но смена binding в том же канале не снимает запрет повторного
потенциально начатого send. Preference UI и правило opt-in описаны в shared snapshot; доступ
к настройкам не требует платной подписки. Физическая недоступность Telegram не равна opt-out.

## Billing и community

Эта specification заменяет `billing` notice intent/sender ownership из #403: Billing оставляет
source facts, notice occurrence и due reminder; Notifications владеет Notification/Delivery,
шаблонами и отправкой через каналы. Кабинет Billing показывает собственные поводы, а состояния
доставок читаются endpoint Notifications: обратной зависимости Billing на Notifications нет, и у
доставки остаётся один владелец. Следующие charge attempts не ждут успеха уведомлений.

Community entitlement и его permit остаются в telegram-membership и отдельном billing-v1 corpus.
Общая шина не превращает notification в выдачу права. Один paid event может дать два независимых
последствия: entitlement projector и Notification. Ошибка одного не откатывает подтверждённый факт.
Существующий communications API сохраняет campaigns/funnels и свой scheduling, без автоматической
миграции в Notifications. Его Telegram send capacity согласуется в #56.

## Сообщение о продаже

Подтверждённая разовая покупка даёт повод `sale_recorded` в той же транзакции, что и оплата.
Получатели: каждый Account с правом `billing:manage` или `platform:admin`. Новых
администраторов это не добавляет: список читается из существующих прав Accounts. Канал один:
Telegram, по связи и доступности бота, как у остальных сообщений. Письма нет.
Перед каждой отправкой Notifications снова проверяет право получателя. Без права отправка
отклоняется с `access_denied`.

Текст содержит продукт, списанную сумму, применённую скидку или промокод, время по Москве,
Telegram покупателя и ссылку на карточку оплаты в разделе продаж. Telegram покупателя (имя и
`@username`, по которому Telegram открывает профиль) показывается по решению владельца от
13.11.2026 (#2085), чтобы автор мог сразу написать покупателю. Это заменяет прежнее решение #1950
не показывать данные покупателя. Если Telegram не привязан или профиль не прочитан, строка говорит
об этом. Адрес заказа в текст не входит.

Скидка фиксируется в поводе, а Telegram читается по текущей привязке при каждой сборке. Если
привязку не удалось прочитать, источник временно недоступен: отправка ждёт и повторяется. Если
недоступен только профиль в Telegram, сообщение уходит со строкой «профиль не прочитан».
Подготовленное с этой строкой сообщение можно отправить и после восстановления профиля, если
покупатель всё ещё связан с Telegram и остальной текст соответствует текущим данным продажи.
Чтение профиля оставляет время на проверку адресата и выдачу разрешения в пределах срока запроса
Telegram. Команду с устаревшими данными профиля заменяют после подтверждения, что отправка не
началась, пока повод актуален, право получателя действует и его привязка совпадает.
Повод продажи исключён из истории покупок покупателя.

## Отзыв об уроке

Сохранённый отзыв становится поводом для одного личного сообщения в Telegram. Получатель задан
аккаунтом оператора с подтверждённой связью с действующим ботом. Сообщение содержит ссылку на урок
и отправленный текст. Имя, email и идентификатор ученика в сообщение не добавляются. Предпочтения
анонсов не участвуют в доставке.

Уведомления забирают сохранённые отзывы в рабочем цикле. Доставка ждёт настройку получателя и его
связь с ботом в пределах семи дней со времени отзыва. Перед отправкой Platform заново проверяет
получателя, ссылку и связь. Смена привязки после постановки команды отменяет эту доставку.
Отзыв остаётся сохранённым при любом исходе. Telegram
повторяет попытку после подтверждённого временного отказа. После неизвестного результата
автоматического повтора нет. Порядок включения описывает
[конфигурация уведомлений](../runbooks/runtime-configuration.md#notifications-transport).

## Проверка и реализация

`apps/backend/test/unit/notification-contract-artifacts.test.ts` проверяет положительные и
отрицательные wire examples, digest integrity и обязательные scenario references. Это fitness
формы двух источников/двух каналов, не runtime replay или очередь на mock.

- #435: [RabbitMQ transport runtime](../runbooks/notification-transport.md), source outbox staging,
  durable pending inbox/checkpoint, lifecycle/ACL/backpressure; real broker crash tests. Business
  facts, audience jobs and channel effects are integrated by the following tickets.
- #436: core/facets/email, PostgreSQL uniqueness/rollback/concurrency и positive/negative module guards.
- #410 (поставлено): Billing events/reminders через общий модуль; `NotificationSources.resolve`
  отвечает подтверждёнными фактами Billing, а `billing.notice-ready` проходит оба канала.
  Границы поводов описаны в [billing v1](subscription-billing-v1.md#текущая-поставка-410).
- #494 поставил opt-in переключатели каналов «Новые материалы» поверх
  `readPreferences`/`changePreferences`. При упрощении кабинета в одну страницу (2026-10-19)
  отдельный раздел и переключатели убраны из интерфейса. Сохранённые предпочтения и API остаются;
  старый `/account/notifications` направляет в `/account`.
- #437 (поставлено): Materials записывает анонс первой публикации, его revision и строку outbox в
  той же транзакции, что и саму публикацию, и отвечает на `material.published` фасетом
  `resolveAnnouncement`. Анонс принадлежит Material, а не месту в руководстве: повторная
  публикация, переименование, перестановка и включение в другое руководство второго анонса не
  создают, а материал, впервые опубликованный до этой поставки, анонса не получает. Изменившийся
  заголовок живого анонса выпускает следующую revision, снятие с публикации закрывает повод.
  Собственные настройки каналов поставлены в #494.
- Telegram #56: real consumer/inbox/effect ledger, shared bot limits и result relay.
- #438 (поставлено): оба источника доходят до обоих каналов и возвращают результаты на реальных
  PostgreSQL и RabbitMQ. Platform и провайдер Telegram держат раздельные базы и делят только
  брокер; провайдер синтетический, но верен контракту и спрашивает preflight перед каждой попыткой.
  Проверены оба продукта продажи, жизненный цикл подписки двух тарифов, права библиотеки и
  отдельного руководства, отличие выдачи права от покупки, разрыв связи канала, отложенный ответ
  канала и независимость лент источников. Разбор видов доказательства —
  [evidence #438](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-438/README.md). Credentialed доказательство обоих каналов
  остаётся отдельным шагом и требует конкретного разрешения владельца. #413 использует эту приёмку
  для billing DEMO.

Самостоятельные schema checks выполняются без чужого checkout/network. Полная проверка этого
артефакта — `pnpm docs:check` и `pnpm check`; persistence/infrastructure runtime не изменены.
Развёртывание RabbitMQ, production HA, реальные контакты и отправки здесь не проверены.

## Telegram-анонсы открытой ленты

Для новых материалов author choice и аудитория BotContact заменяют Account-путь Telegram
по [Public material announcements v1](../contracts/runtime/material-announcements.md).
Wire bundle v1, email, служебные сообщения и исторические Account-анонсы сохраняют свои контракты.
