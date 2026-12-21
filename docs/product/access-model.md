# Модель доступа к контенту sachkov.dev

## Единая выдача доступа (решение владельца 23.10.2026)

Текущее решение принято в [вопросе «Что человек получает»](https://github.com/sachkov-inside/platform/issues/1655#issuecomment-6366511165).
Оно заменяет описания тарифов, вариантов подписки и отдельных настраиваемых наборов прав ниже,
а также прежние формулировки в ADR 0033, ADR 0034 и ADR 0037 в перечисленных здесь частях.

- Человек получает конкретный Product целиком и бессрочно: покупкой, подтверждённой активацией
  прежнего курса через бота или выдачей владельца. Отдельного выбора тарифа или набора прав нет.
- Тарифы и их настройка исключены из целевой модели. Подписки и подписочный доступ к платформе
  или сообществу полностью отменены, а не оставлены в режиме ожидания включения.
- У одного Account один доступ к конкретному Product с историей получения и изменений.
  Покупка, активация ботом и выдача владельца приводят к тому же доступу. Повторная активация
  или ручная выдача не создаёт второе право и не запускает срок заново. Повторной покупки
  ради продления сопровождения нет.
- Доступ включает будущие опубликованные материалы этого продукта. Другие будущие продукты
  приобретаются отдельно.
- В документах обещание сопровождения ограничено тремя календарными месяцами, чтобы не обещать
  постоянную личную поддержку на всю жизнь. Для покупки срок идёт с подтверждения оплаты,
  для бесплатной активации и ручной выдачи с момента фактической выдачи доступа. Истечение
  этого срока ничего автоматически не отключает и не вызывает предложения продления.
  Материалы и группа остаются доступны. Срок сопровождения указывается в оферте и документах,
  но не рекламируется на страницах продукта, Главной, оплаты и индивидуальной платёжной ссылки.
  Эти страницы могут упоминать помощь автора и отсылать к оферте, не обещая бессрочного
  сопровождения. Снимки условий и принятые редакции документов сохраняют исходные сроки.
- Владелец подтвердил, что реальных получателей ещё не было. Предположение о сохранении ранее
  обещанных кому-то шести месяцев снято. Это факт со слов владельца, а не аудит production данных.
- Возврат происходит по личному обращению: владелец обсуждает его, выполняет через Т-Банк
  и вручную отменяет доступ. Банковский результат и отзыв доступа являются разными действиями.
- Закрытие продаж не отзывает полученный продукт. Отзыв доступа является отдельной операцией
  владельца; обычное снятие с продажи или витрины не запускает её. После ручного отзыва бот
  не может автоматически вернуть доступ; владелец восстанавливает его отдельным действием.
- Закрытие продаж останавливает новые покупки. Первая бесплатная активация прежним участником
  и ручная выдача владельцем продолжают работать.

Это явно пересматривает предыдущие ответы в том же вопросе о сохранении условий выбранного
тарифа и о возможной повторной покупке ради нового срока. Единая выдача доступа остаётся,
но она относится прямо к продукту. Материалы и сообщество входят в полученный продукт;
сопровождение не является отдельной продажей для продления доступа.

Итоговый словарь различает Product Access (один доступ Account к Product), Product Purchase
(факт покупки) и Account Rights (текущий вывод о доступных продуктах). Это разные значения,
а не три параллельных основания. Tariff Assignment, Direct Right и Lifetime Access Grant
исключены как отдельные понятия; прежние независимые AccessGrant заменяются единым доступом
с историей источников.

Продуктовый код, реальные настройки продажи и банковские операции эта документальная работа
не меняет. Расхождения исполнения перечислены в итоговом комментарии вопроса и войдут в
спецификацию рефакторинга.

Если прежняя запись доказывает только отзыв доступа, дата первой выдачи остаётся неизвестной.
Явное восстановление не заменяет её датой отзыва или восстановления. Подтверждённая оплата
даёт дату банковского факта, сохраняя запрет до явного восстановления. Отклонённая бесплатная
активация не считается выдачей и не запускает обещание сопровождения.

## Инвентарь доступа владельца

Список Product Access владельца продолжает чтение в постоянном порядке Account, затем Product.
Курсор принадлежит тем же фильтрам Account и Product и тому же порядку; смена, добавление или
удаление фильтра требует нового первого запроса. Разный регистр записи UUID не меняет фильтр.
Размер страницы можно менять без потери продолжения. Неверный или чужой для этих фильтров курсор
отклоняется, а не возвращает ложный пустой список. Курсор не является историческим receipt.

## Прямая продажа продукта

Продаётся один Product целиком по его цене. Тариф, выбор варианта оплаты и согласие на
регулярные списания не являются частью покупки. Получившему продукт человеку не предлагают
купить его снова ради продления. Незавершённую оплату можно продолжить, а после окончательного
отказа начать новую попытку, поскольку продукт ещё не приобретён.

До оплаты покупатель получает расчёт суммы с применимой скидкой. Используется одна наиболее
выгодная подходящая акция; скидки не складываются. Расчёт не является оплатой, принятием
оферты или резервированием последнего применения акции. Перед началом оплаты действительность
расчёта и возможность применить скидку проверяются снова.

Условия начатой покупки сохраняют продукт, согласованную сумму, скидку, принятую редакцию
документа и адрес чека. Последующее изменение цены не переписывает эту покупку. Принятие
условий входа в аккаунт не заменяет явное принятие условий конкретной покупки.

Обычный адрес покупки с промокодом не является отдельной индивидуальной ссылкой. Индивидуальная
Payment Link создаётся владельцем, сохраняет цену одного продукта, может иметь срок и быть
отозвана, допускает одну успешную оплату. Она передаваема и сама по себе не доказывает личность
покупателя. Дополнительная акция к её сохранённой цене не применяется.

Для архивного продукта новую Payment Link создать нельзя. Владелец может отозвать существующую
ссылку с закрытой продажей, в том числе после архива продукта или цены либо смены состава.
Отзыв не открывает продажу и сохраняется после восстановления продукта из архива. Ссылку
с начатой оплатой отозвать нельзя, пока платёж не завершится отказом (решение владельца
13.11.2026, [#1902](https://github.com/sachkov-inside/platform/issues/1902)).

Закрытие продаж запрещает новые оплаты по всем путям, включая индивидуальные ссылки.
Личная ссылка не является исключением владельца из этого состояния. Закрытием продаж считается архив
цены или продукта. Снятие цены с публикации только убирает её с витрины: ссылка продаёт по
сохранённой цене, и правки текущей цены её не меняют (решение владельца 31.10.2026). Уже отправленные в банк
попытки продолжают сверяться по сохранённым условиям, чтобы не потерять реальный результат
и не повторить списание. Бесплатная активация и ручная выдача остаются доступны.

Подтверждённый платёж и завершённая выдача доступа являются разными фактами. Возврат из банка
в браузер, ожидание результата или авторизация суммы не выдаются за успешную оплату. Потеря
ответа не запускает повторное списание: система выясняет исход уже начатой попытки и отдельно
доводит выдачу доступа после подтверждения.

Возврат денег выполняет владелец через Т-Банк после личного обращения. Платформа сохраняет
достоверный банковский результат; отзыв Product Access остаётся отдельным ручным действием.

## Набор и состояние продажи

Product Intake обозначает конкретный набор с постоянной идентичностью. Изменение названия,
даты старта или плашки продажи не создаёт новый набор. Следующий набор получает собственную
идентичность; записи ожидания сохраняются у прежнего и не переносятся автоматически.

Product Sales State обозначает текущие название, этап, дату старта и следующее событие на
странице продукта. Оно не является списком учеников или идентичностью набора. Владелец
переключает этап и цену явно; календарная дата не меняет их автоматически. Приём оплаты
определяется состоянием продажи продукта на сервере, включая индивидуальные ссылки.

Список ожидания создаётся только явным действием Account для одного набора. Обычный вход
или запуск бота не записывают человека. Отказ и повторная запись изменяют то же участие
с сохранением истории. Получивший продукт человек исключается из действующей аудитории
ожидания; его прежние события сохраняются.

Подтверждение записи и сообщение об открытии продаж являются разными поводами. Изменение
этапа не рассылает сообщение автоматически. Запуск сообщения об открытии требует отдельного
действия владельца и не расширяет согласие человека до общего маркетинга.

Архив сохраняет доступ получивших продукт, но закрывает его публичное обнаружение и новые
покупки или записи ожидания. История наборов и ожидания не удаляется вместе с витриной.

## Сообщество и Telegram

Каждый Product Access включает участие в сообществе продукта бессрочно, независимо от источника
получения. Product Community связывает продукт с группой; несколько продуктов могут вести в
одну группу. Отзыв одного продукта не закрывает группу, если остаётся другой действующий
Product Access к ней. Три месяца обещания сопровождения не являются сроком членства.

Platform владеет Account, Product Access и выводом CommunityEntitlement. Подтверждённая связь
Telegram определяет адресата, но не создаёт права. Telegram владеет доказательством своей
идентичности, наблюдением членства, ограничениями входа и исполнением команды провайдеру.
Присутствие в общей группе не заменяет проверку прежнего курса по отдельному Activation Source.

Состояние доставки в backend и принятая инструкция в Telegram являются разными записями
восстановления. Они сохраняют идентичность операции, актуальную связь и последовательность
изменений. Принятие команды не доказывает вступления. Запоздавшая команда прежней связи
не даёт входа новой Telegram identity; отвязка сохраняет историю для завершения старых эффектов.

Ограничение модерации или неизвестного внешнего происхождения не снимается покупкой, повторной
активацией или восстановлением Product Access. Оно не отзывает материалы и не сокращает обещание
сопровождения. Неизвестный ответ провайдера остаётся неизвестным, а не превращается в отсутствие
человека или разрешение входа. Действующее исполнение ограничено нынешней группой; поддержку
нескольких Telegram групп эта карта не добавляет.

Удаление live Tribute не делает историческое подтверждённое техническое исключение запретом
модератора. Такие записи и журнал решений остаются читаемыми; восстановление допуска различает
известное техническое удаление, решение модератора и неизвестную внешнюю причину.

## Факты обучения и сохранение истории

Эта карта сохраняет решения [карты учебного пути](https://github.com/sachkov-inside/platform/issues/1042).
Она не вводит оценок, блокировок перехода, хранения ответов квиза или нового помощника.

| Факт | Что означает |
| --- | --- |
| ReadingState | Ручная отметка Account у Material, общая для всех его размещений |
| Открытие Material | Отдельные первое и последнее открытия доступной опубликованной версии, без автоматической отметки «прочитано» |
| Product Learning Started | Необнуляемый факт первого такого открытия Material, принадлежащего Product, даже вне программы |
| Product Progress | Текущий расчёт по уникальным опубликованным Material программы; повторы, дополнительные ссылки и задания не увеличивают знаменатель |
| Bookmark и VideoPlaybackProgress | Сохранение материала и позиции конкретного Video, без выдачи доступа и отметки прочтения |
| Task Submission | Неизменяемая сдача по точной Task Version; новая сдача добавляет историю |
| Task Review Progress | Изменяемый ход текущей самопроверки агента, отдельно от сохранённой сдачи |
| Self-check Attempt | Расчёт по сохранённым отчётам агента за всю историю Account и Task, без сброса при новой версии требований |
| Author Feedback | Отдельный комментарий автора и отметка просмотра, без оценки или принятия задания |

Попытка самопроверки оценивается по обязательным критериям той версии, на которую была сдача.
Ручная форма без структурированного Review Report и повтор того же запроса не создают новую
попытку. Изменение программы меняет текущий прогресс, а не переписывает факты чтения.

Отзыв Product Access не удаляет эти личные факты и историю. Account продолжает читать свои
сохранённые сдачи, отчёты по их собственным версиям требований и отдельный ответ автора.
История другого Account при этом не открывается. Сохранение не открывает защищённый
контент: чтение, отметка «прочитано», новая сдача и запись позиции видео проверяют текущий доступ.
Снять отметку прочтения или закладку можно и после отзыва. Положение видео связано с Video,
поэтому замена записи не наследует прежнюю позицию.

Архивирование Product не отзывает Product Access. Получивший продукт Account продолжает читать
его опубликованные Tasks через HTTP и MCP, включая задания, перенесённые из Practice. Их файлы
остаются доступны по авторизованным HTTP адресам.
Программа архива, в том числе бесплатные Tasks, скрыта от гостей и Accounts без доступа к Product.
Ссылки на Tasks в архиве следуют тому же правилу. Отзыв закрывает новое чтение и сдачу, сохраняя
собственную историю. Видимость самостоятельных Materials по Content Access это правило не меняет.

## Аудитория и сообщения

BotContact и Contactability принадлежат Telegram. Решение владельца 23.10.2026: после `/start`
бот может отправлять маркетинговые сообщения без отдельного согласия. Предложение требовать
явное согласие отклонено. Прежнее различие между разрешением отправки и отдельным событием
явного выбора остаётся важным для истории: запуск бота не переписывается как такое событие.
`/stop` выключает маркетинг, отказ проверяется снова перед отправкой. Повторный запуск,
разблокировка и привязка Account не отменяют отказ. `/resume` разрешает будущие сообщения,
без восстановления накопленной очереди. Общий режим отправки приложения остаётся отдельной
эксплуатационной настройкой, эта карта его не включает.

Sales Funnel является отчётом Platform по людям, впервые вошедшим за выбранный период,
а Communication Sequence является цепочкой сообщений Telegram. Broadcast обозначает отдельный
явный запуск по выбранной аудитории. Метка первого входа, открытие ссылки, прочтение материала,
покупка и доказанная причина покупки не являются одним событием.

Platform владеет членством Product Waitlist и текущей допустимостью его аудитории. Подтверждение
записи остаётся сервисным сообщением о конкретной записи, независимо от Marketing Preference.
Объявление открытия набора проверяет действующее
ожидание и актуальную связь повторно перед отправкой; общая маркетинговая аудитория не подменяет
этот узкий повод.

В Platform запись Tracking Hit является очередью передачи наблюдения перехода; в Telegram
сохраняются приём события и аналитика сообщения. Аналогично исходящее подтверждение ожидания
и принятая Telegram доставка являются разными стадиями. Их журналы сохраняются, а повтор
того же события не считается новым переходом или сообщением.

Событие продукта, Notification и Notification Delivery разделены. Оплата, подтверждение записи,
вход в сообщество и маркетинг не объединяются в общий разрешающий флаг. Анонс первой публикации
не повторяется при переносе Material, изменении текста или повторной публикации.

## Отмена прежней подписочной модели

Подписки, продление, сохранение разрешения на будущие списания, приглашения купить подписку,
источники Tribute и переходный доступ по наличию в общей группе исключены из целевой модели.
Наблюдаемое присутствие в Telegram не создаёт Product Access.

Сохраняются разовая покупка и её восстановление, подтверждённая активация прежнего курса,
связь Telegram с Account и исполнение доступа к сообществу. Наблюдения реального состояния
человека в группе нужны для этого исполнения, но не являются источником прав на материалы.
Прежний курс активируется непосредственно как Product, без тарифа или подписки.

Удаление механизма не стирает Accounts, принятия документов и достоверную финансовую историю.
Исторические факты не запускают продление, не дают подписочный доступ и не сохраняют
отключённую подписочную возможность для будущего включения.

Прежние права и условия покупки сохранены в [модели до 23.10.2026](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/product/access-model.md#историческая-модель-до-решения-23102026).

## Historical payment review

Only saved Product capabilities, or a saved materials benefit with explicit Product coverage,
provide content authority for an already sent one-time payment. Support or community coverage,
whole-platform coverage and Material membership never create new lifetime Product rights.
Unmappable confirmed purchases retain their immutable financial facts and enter a durable
`review_required` fulfillment disposition. Recovery does not repeatedly retry that disposition.
A confirmed payment whose Account no longer exists enters the same disposition with reason
`account_deleted` (#1930): Account Rights cannot issue to a missing Account, so a retry cannot help.
The purchase records `fulfillment_review_required` once, and the unapplied outbox row keeps the
watchdog's fulfillment signal raised until the owner resolves it.
Per-Product payment source identities preserve owner withdrawal across a partially completed replay.

An authenticated `PARTIAL_REFUNDED` or `PARTIAL_REVERSED` observation records the exact observed
provider fields without interpreting `Amount` as a refunded amount. Refund totals remain unknown (`null`) and automatic
payment reconciliation pauses for review. A partial refund can only return captured money, so an
authenticated `PARTIAL_REFUNDED` for an unconfirmed one-time purchase proves capture (#1921,
invariant 1). The purchase is confirmed with its saved fulfillment, binds the observed PaymentId when
the Init answer was lost, and records `payment_confirmed_by_partial_refund` for the owner's review
list and the watchdog. A later payment of the same Product is then a second payment. The
confirmation records the purchase amount, never the notification `Amount`. A `PARTIAL_REVERSED`
releases only part of a hold and does not prove capture. An unconfirmed purchase with that
observation is closed together with its reservation and records `partial_refund_released`, so it
no longer holds the Product and the owner's review list shows it (#1929). Neither observation
revokes access. An independently verified exact `CONFIRMED` can finish saved fulfillment; an exact
full `REFUNDED` can resolve the financial amount.
Late partial observations cannot erase an already proven full refund. Current provider evidence
does not establish partial-notification Amount semantics, so no difference or zero is fabricated.
See the [provider refund scenario](https://developer.tbank.ru/eacq/scenarios/cancel_confirm/).

A bank decline (`REJECTED`, `AUTH_FAIL`, `CANCELED`, `DEADLINE_EXPIRED` or `REVERSED`) marks the
attempt failed in Platform, but the provider can still capture the same PaymentId: on the payment
form the buyer can pick another method after a declined one, such as a card after installments.
An exactly verified `CONFIRMED` or full `REFUNDED` of that PaymentId therefore confirms a failed
one-time attempt and issues its saved fulfillment. Recovery and the owner's reconciliation ask the
bank about a failed one-time attempt with a known PaymentId. Since #1932 Init sends
[`RedirectDueDate`](https://developer.tbank.ru/eacq/api/init) 60 minutes after the request, so
the form closes with `DEADLINE_EXPIRED` then instead of the terminal's default lifetime (one day
unless `REDIRECT_TIMEOUT` says otherwise). Recovery asks for two hours after creation: the form
lifetime plus a one-hour margin for a delayed Init, an authorization that started before the deadline
and clock difference (`paymentFormRecheckMilliseconds`). The confirmation retires
the same Account's unpaid repeat attempts for the same Product or the same Payment Link, so the
buyer cannot pay twice through the newer form in Platform. Each such attempt whose Init could have
reached the bank records `bank_cancel_requested`. A purchase at another price records the same
mark for a replaced open attempt whose Init was sent (#1925, see the
[billing specification](../specifications/subscription-billing-v1.md)). An attempt without a stored
form address, whose unpaid form the bank still reports `NEW` or `FORM_SHOWED`, is retired with the
same mark by the first bank answer at least 2 minutes after creation (`form_address_lost`, #1926).
Since #1932 only an attempt whose address Platform never received is retired this way: storing the
address from the Init answer writes the permanent mark `form_address_received`, and intermediate
statuses (3-D Secure, authorization, undecided or unrecognized statuses) no longer erase the stored
address. Outside the transaction, the background
reconciliation and the owner's `payments.reconcile` close its bank form with the provider's
[Cancel](https://developer.tbank.ru/eacq/api/cancel) for the full amount (#1923, owner decision of
31.10.2026). Cancel is sent only when GetState, read immediately before it, reports `NEW` or
`FORM_SHOWED` for that order's PaymentId. A paid payment is never cancelled on purpose: refunds stay
in the bank's dashboard (#1420). Recovery asks the bank about such an attempt within the same
two-hour window after `bank_cancel_requested`, because Init precedes the mark and the form lives
60 minutes after Init. A failed Cancel is sent again within that window. `bank_cancel_confirmed` records the bank status
that closed the form: `CANCELED` after Cancel, or `DEADLINE_EXPIRED`, `REVERSED`, `CONFIRMED`,
`REFUNDED` or `PARTIAL_REFUNDED` without it. A confirmation of a paid form always writes it, so a
cancel is open exactly while `bank_cancel_requested` has neither `bank_cancel_confirmed` nor
`bank_payment_absent`. Reconciliation, the owner's review list and the watchdog share that rule
(`isBankCancelOpen` in `domain/payment-events.ts`). A buyer can still pay between that GetState
and Cancel; the bank then returns the money, and `bank_cancel_returned_payment` records it for the
owner's review list and the watchdog. Since #1932 a full return (`REFUNDED` or `REVERSED`) is also
an ordinary refund row with the basis `automatic_cancel`, written by Platform without an owner
decision, so the purchase's refund history, its `refundedKopecks` and the owner's `refunds.read` show
it. The row carries what remains of the purchase amount after recorded refunds; a repeated
observation, or a full refund already recorded from a `REFUNDED` notification, adds no row. When that event is recorded first, a later `CONFIRMED` or
`REFUNDED` of that attempt grants no access and retires none of the buyer's current attempts, and
the attempt stays failed. The bank can also notify `CONFIRMED` before it processes the Cancel; the
attempt is then already confirmed with access, and the refund reaches the owner through the event,
its watchdog signal and the `automatic_cancel` refund row, so access stays the owner's decision. In that order the confirmation
itself closes the mark with `bank_cancel_confirmed` (status `CONFIRMED`). In the first order the
bank's `REFUNDED` closes the mark with `bank_cancel_confirmed`, which keeps the PaymentId and status.
When the retired attempt's Init answer was lost, reconciliation finds its PaymentId with CheckOrder. For an order without payments
the provider answers `Success:false` with `ErrorCode` `335` (order not found, observed on the live
terminal on 2026-10-31); Platform reads it as an empty payment list. If CheckOrder finds no payment
for 30 minutes, `bank_payment_absent` closes the mark instead, because there is no form to cancel
(#1922). A repeat attempt with an unknown
outcome is first checked with the bank. An unpaid form retires and is cancelled; a paid one is
confirmed as a second payment. Held funds stay in reconciliation. A Payment
Link is transferable, so another Account's attempt is never retired. While any of these attempts
holds the link, the confirmed attempt keeps its reservation failed. A bank decline of the last
holder confirms that reservation in the same transaction; recovery confirms it when the link was
released another way. Every one-time confirmation checks for a second
payment: an earlier paid purchase of the same Product by the same Account, or of the same Payment
Link. It also checks Product acquisition through Account Rights on the same transaction handle under
the Account entitlement lock: access the Account already holds from any source (manual issuance,
Course activation, an earlier purchase), active or owner-revoked, also makes the payment a second
one (#1930). Such a confirmation records `duplicate_payment_review` with `paidPurchaseRefs` and
`heldProductIds` for the owner's refund decision.

The provider's [status reference](https://developer.tbank.ru/eacq/intro/developer/operation-statuses)
lists 23 payment statuses; notifications and GetState accept all of them (#1930). `3DS_CHECKING` and
`3DS_CHECKED` keep an open attempt waiting: `pending`, or `authorized` once the hold is known.
`ATTEMPTS_EXPIRED` is a decline like `DEADLINE_EXPIRED`. `PAY_CHECKING`, `CONFIRM_CHECKING`,
`REVERSING`, `REFUNDING` and `ASYNC_REFUNDING` mean the bank has not decided, so the attempt becomes
`unknown` for reconciliation. A signed status outside the
reference, made of `A-Z`, `0-9` and `_` and at most 64 characters, is acknowledged with `OK`. It moves
an open attempt to `unknown` and records `bank_status_unrecognized` once. A confirmed or failed
purchase keeps its state. Signature and terminal checks apply to every status; the amount must
match the purchase for every status except the two partial returns.

Fresh purchase admission and dispatch read Product acquisition state through Account Rights on the
same transaction handle under the Account entitlement lock. Both active and owner-revoked lifetime
state prevent another sale. Already sent attempts continue their saved recovery without another Init.
Unsent historical recurring attempts retire once, independently of current terminal configuration.

## Lifetime access provenance and reader rollout

A buyer's active Product grounds are a read projection of one lifetime Account/Product state.
They list each distinct factual origin (`paid`, `manual`, `course_activation`, `legacy`, or
`unknown`) without creating separate grants or choosing an origin by priority. Revocation hides
all active grounds for that state. Migration provenance requires an exact original grant and its
recorded Account/Product mapping; an orphan or unprovable origin remains `unknown`.
The owner preview counts the unified state once even when it shows several factual origins.
Owner action history exposes the persisted action UUID; source additions can share an access
revision and must not use that revision as a UI identity.

The retained activation-v1 own-access wire now permits `course_activation` and `unknown`, and
its historical first-acquisition timestamp can be null. Deploy readers and strict decoders that
accept these values before enabling the expanded writer. #1712 must prove mixed-version restore
and old-reader behavior before rollout. Retaining the contract-version literal alone does not
make an old strict decoder compatible; this branch does not claim production publication.
