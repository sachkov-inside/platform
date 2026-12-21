# Production-выпуск: брокер, оплата и совместная выкладка

Этот runbook — Platform-сторона подготовки релиза [Workspace #183](https://github.com/sachkov-inside/workspace/issues/183)
([Platform #527](https://github.com/sachkov-inside/platform/issues/527)). Он описывает, что нужно
подготовить на сервере до выкладки, в каком порядке включать процессы вместе с Telegram и как
проверить результат. Сама выкладка, ротация секретов, реальные платежи и живая приёмка — это
[Workspace #184](https://github.com/sachkov-inside/workspace/issues/184). Мониторинг и сигналы
об отказах — [production monitoring](production-monitoring.md). Порядок деплоя, откат и
readiness описаны в [production delivery](production-delivery.md), восстановление очередей — в
[queue recovery](queue-recovery.md).

Источники базовых образов выпуска, PostgreSQL и RabbitMQ закреплены в
[контракте официальных образов](continuous-integration.md#official-image-inputs).

## Server-owned configuration

Шаблоны `config/compose/production/*.env.example` копируются в `/etc/inside/runtime` тем же циклом,
что в [production delivery](production-delivery.md#server-owned-configuration). Deploy отказывает,
пока в любом файле остаётся `replace-with-`. Группа, которую ещё не включают, удаляется целиком,
а не остаётся с заглушкой: частичная группа останавливает запуск. При совместной выкладке так
удаляются community (`TELEGRAM_COMMUNITY_*`) и активация (`TELEGRAM_ACTIVATION_INGRESS_SECRET`) до
шагов 9 и 10 порядка ниже.

### Изменение настройки без нового выпуска

Процессы читают env-файлы при запуске. После правки файла пересоздайте только процессы, которые его
читают, с образами текущего выпуска. У `api` один экземпляр: на время пересоздания запросы получают
ошибку, поэтому делайте это в спокойное окно.

```bash
state=/var/lib/inside/deployments/state.json
version="$(sudo jq --raw-output .current.version "$state")"
release="/srv/inside/releases/$version"
backend="$(jq --raw-output .images.backend "$release/release-manifest.json")"
web="$(jq --raw-output .images.web "$release/release-manifest.json")"
sudo env \
  PLATFORM_BACKEND_IMAGE_REPOSITORY="${backend%@sha256:*}" PLATFORM_BACKEND_IMAGE_DIGEST="${backend##*@sha256:}" \
  PLATFORM_WEB_IMAGE_REPOSITORY="${web%@sha256:*}" PLATFORM_WEB_IMAGE_DIGEST="${web##*@sha256:}" \
  PLATFORM_RELEASE_ENV_FILE="/var/lib/inside/deployments/release-environments/$version.env" \
  PLATFORM_CONFIG_DIR=/etc/inside/runtime \
  docker compose --env-file /etc/inside/runtime/compose.env --file "$release/runtime/compose.production.yaml" \
    up --detach --wait --no-deps --force-recreate api billing-worker
```

Воркер останавливается с дренажом и отпускает свою блокировку поколения до старта нового.

Одни и те же значения живут в нескольких файлах. Разные направления Telegram никогда не делят секрет:
запуск отклоняет повторно использованный.

| Значение | Файлы Platform | Пара на стороне Telegram |
|---|---|---|
| `TBANK_CONFIG_JSON` | `api.env`, `mcp.env`, `billing-worker.env`, `notifications-worker.env` | — |
| `BILLING_CONTACT_*` | `api.env`, `mcp.env`, `billing-worker.env`, `notifications-worker.env` | — |
| `NOTIFICATIONS_PLATFORM_ORIGIN`, `NOTIFICATIONS_TELEGRAM_SECRET` | `api.env`, `notifications-worker.env` | `NOTIFICATION_AUTHORIZE_SECRET` |
| `TELEGRAM_COMMUNITY_CONTRACT_VERSION=inside.community-entitlement.v2`, `TELEGRAM_COMMUNITY_ENTITLEMENT_*`, `TELEGRAM_COMMUNITY_DISPATCH_SECRET` | `api.env`, `billing-worker.env` | `PLATFORM_COMMUNITY_INTEGRATION_SECRET`, `PLATFORM_COMMUNITY_DISPATCH_SECRET` |
| `TELEGRAM_ACTIVATION_INGRESS_SECRET` | `api.env` | `PLATFORM_ACTIVATION_SECRET` |
| `TELEGRAM_BOT_START_URL` (база ссылки в бот) | `api.env`, `mcp.env` | нет |
| `TELEGRAM_SALES_FUNNEL_INGRESS_SECRET` — необязателен; без него вход событий воронки закрыт | `api.env` | секрет воронки на стороне бота ([inside-telegram#118](https://github.com/sachkov-inside/inside-telegram/issues/118)) |
| `TELEGRAM_LINKING_ENDPOINT`, `TELEGRAM_LINKING_SECRET` | `api.env`, `notifications-worker.env` | `PLATFORM_INTEGRATION_SECRET` |
| `TELEGRAM_COMMUNICATIONS_SECRET` — своё значение, не равное `TELEGRAM_LINKING_SECRET` | `api.env`, `mcp.env` | `PLATFORM_COMMUNICATIONS_SECRET` |
| `TELEGRAM_COMMUNICATIONS_ENDPOINT`, `TELEGRAM_COMMUNICATIONS_BOT_IDENTITY`, `TELEGRAM_AUTHOR_AUTHORIZATION_SECRET`, `TELEGRAM_TRACKING_ORIGIN` | `api.env`, `mcp.env` | `PLATFORM_AUTHOR_AUTHORIZATION_SECRET` |
| Optional `TELEGRAM_COMMUNITY_DISCUSSIONS_ENDPOINT`, `TELEGRAM_COMMUNITY_DISCUSSIONS_SECRET` | `mcp.env` | `PLATFORM_COMMUNITY_DISCUSSIONS_SECRET` |
| `NOTIFICATIONS_BROKER_URLS` | `notifications-worker.env` | свой `NOTIFICATION_AMQP_URL` |

## Broker

Решение, его последствия и путь роста — [ADR 0025](../adr/0025-own-single-node-rabbitmq-broker.md). Это один узел `rabbitmq` в
`compose.production.yaml`: образ закреплён по digest, наружу не публикуется ничего, слушатель один —
AMQPS на `5671`. Топологию он читает из определений при каждом запуске; пользователи приложений
топологию не объявляют. Правила транспорта, ACL и quarantine описаны в
[notification transport](notification-transport.md).

Окружению нужен собственный vhost, например `inside-production`, и пять разных principals:
`platform-billing`, `platform-materials`, `platform-notifications`, `platform-email` и `telegram`.

1. **Пароли.** Для каждого principal создайте отдельный случайный пароль без символов, требующих
   кодирования в URL:

   ```bash
   openssl rand -base64 32 | tr '+/' '-_' | tr -d '='
   ```

   Четыре Platform URL записываются в `NOTIFICATIONS_BROKER_URLS` файла `notifications-worker.env`.
   URL principal `telegram` (`amqps://telegram:<пароль>@rabbitmq:5671/inside-production`) получает
   только Telegram; в файлы Platform он не попадает.

2. **TLS.** Частный CA окружения и сертификат сервера на имя `rabbitmq`. Клиенты проверяют
   сертификат и имя; клиентских сертификатов нет, вход — паролем principal.

   Сертификаты выпускает `infra/production/broker/issue-broker-tls.sh` из проверенного checkout
   выкладываемого SHA; тот же скрипт использует production-smoke. Скрипт проверяет, что сертификат
   сервера подписан CA и выдан на имя `rabbitmq`.

   ```bash
   work="$(mktemp -d)"
   bash infra/production/broker/issue-broker-tls.sh "$work/tls" 3650 825
   sudo install -d -m 0750 -o root -g 101 /etc/inside/runtime/rabbitmq /etc/inside/runtime/rabbitmq/tls
   sudo install -m 0644 -o root -g 101 "$work/tls/ca.pem" "$work/tls/server.pem" /etc/inside/runtime/rabbitmq/tls/
   sudo install -m 0640 -o root -g 101 "$work/tls/server-key.pem" /etc/inside/runtime/rabbitmq/tls/
   ```

   Ключ CA (`"$work/tls/ca-key.pem"`) нужен только для перевыпуска сертификата сервера. Храните его по процедуре
   [подготовки секретов](../../infra/production/secrets/README.md), не в `/etc/inside/runtime`, и
   удалите `"$work"`.

3. **Определения.** Их печатает команда из того backend-образа, который выкладывается, из тех же URL,
   с которыми подключаются процессы. В файл попадают только хэши паролей с солью.

   ```bash
   export NOTIFICATIONS_TELEGRAM_BROKER_URL='<URL principal telegram>'
   sudo --preserve-env=NOTIFICATIONS_TELEGRAM_BROKER_URL docker run --rm \
     --env-file /etc/inside/runtime/notifications-worker.env \
     --env NOTIFICATIONS_TELEGRAM_BROKER_URL \
     --entrypoint node ghcr.io/sachkov-inside/platform-backend@sha256:<digest из release-manifest.json> \
     dist/release/write-notification-broker-definitions.js \
     | sudo install -m 0640 -o root -g 101 /dev/stdin /etc/inside/runtime/rabbitmq/definitions.json
   unset NOTIFICATIONS_TELEGRAM_BROKER_URL
   ```

   Команда отказывает без URL, если principals совпадают, если vhost разный или если адрес не AMQPS,
   и не печатает URL в ошибке.

4. **Права.** Брокер работает пользователем образа (uid 100, gid 101) и читает файлы по группе.
   Deploy проверяет `root:101`: `0640` для `definitions.json` и `server-key.pem`, `0644` для
   `ca.pem` и `server.pem`. `notifications-worker` получает только `ca.pem`.

5. **Telegram.** Значения для host-owned override Telegram (раздел «Сеть до брокера» его
   `docs/operations/production.md`, [Telegram #45](https://github.com/sachkov-inside/inside-telegram/issues/45)):

   | Что | Значение Platform |
   |---|---|
   | Сеть `broker`, `external: true` | `PLATFORM_BROKER_NETWORK`, по шаблону `inside-platform-broker`; её создаёт deploy Platform |
   | Host в `NOTIFICATION_AMQP_URL` | `rabbitmq` — имя в сертификате сервера |
   | Порт и vhost | `5671`, `inside-production` |
   | CA | копия `/etc/inside/runtime/rabbitmq/tls/ca.pem` в `/etc/inside/telegram/broker-ca.pem` |
   | Principal | `telegram`: `configure ^$`, запись только `inside.results.telegram.v1`, чтение только двух очередей `telegram.notifications.*.v1` |
   | Ёмкость очередей | 1000 сообщений и 16384000 байт (1000 × 16 KiB) на очередь, `reject-publish` |

6. **Смена пароля или сертификата.** Обновите URL и файлы, заново выпустите определения и
   пересоздайте только брокер, затем `notifications-worker`. Импорт определений добавляет и обновляет,
   но не удаляет: ненужного пользователя удаляют `rabbitmqctl delete_user`. Пока брокер
   перезапускается, публикация ждёт в outbox PostgreSQL.

7. **Данные.** Очереди лежат в томе `<project>_broker-data`. Никогда не выполняйте `down --volumes`
   для production-проекта: подтверждённые брокером, но ещё не полученные сообщения пропадут.

Обновление RabbitMQ выполняется отдельным обслуживанием foundation под production lock и после
разрешения владельца. Сначала установите root-owned `inside-broker-preflight` из проверенного
checkout, затем обновите gateway `inside-deploy`. Gateway вызывает эту проверку до запуска любого
runtime bundle, включая прежние архивы без собственной защиты. При несовпадении образа с
существующим контейнером, чужом томе, нескольких контейнерах или неизвестном происхождении
существующих данных deployment и rollback останавливаются до maintenance. Эта проверка не
выполняет миграцию брокера.

Для перехода 4.2.4 → 4.4.0 включите все stable feature flags на старой версии и проверьте alarms.
Остановите издателей и потребителей Platform и Telegram, затем брокер. Сохраните холодную копию
его тома с правами, cookie и hostname. Проверьте обновление на отдельной копии, сохранность
подтверждённых сообщений и возврат неподтверждённых сообщений, включение новых stable flags и
перезапуск. `scripts/broker-upgrade-proof.py` проверяет этот путь на собственных синтетических
данных; это не заменяет проверку фактической production-копии. Только после проверки допускается
смена активного брокера и возобновление трафика. Новый формат данных не понижается сменой тега.
Возврат возможен на холодную копию старой версии до возобновления записи; после новых записей
нужен отдельный план восстановления без потери сообщений. Не восстанавливайте старую копию
поверх новых данных и не запускайте старый образ на обновлённом томе.


Один узел даёт долговечность, но не отказоустойчивость: пока он остановлен, уведомления ждут.

## Payment contour

Настройки терминала приходят одним `TBANK_CONFIG_JSON`; схема — `apps/backend/src/config/tbank-config.ts`,
проверенные факты терминала приведены в [issue-402](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/verification/issue-402-tbank-terminal-capability.md).
Одинаковое значение задаётся в `api.env`, `mcp.env`, `billing-worker.env` и `notifications-worker.env`.
Воркер уведомлений использует `bindingEncryptionKey`, чтобы прочитать email покупки, когда отдельный
подтверждённый контакт отсутствует. При смене терминала пересоздайте все четыре процесса с образами
текущего выпуска. Сохраните ключ шифрования существующих покупок.

| Поле | Значение для выпуска | Основание |
|---|---|---|
| `environment` | `production` | рабочий терминал |
| `terminalKey`, `password` | рабочего терминала | только из кабинета, по процедуре секретов |
| `bindingEncryptionKey` | 32 случайных байта в base64, свои для окружения | сохраняет чтение исторического Order Email |
| `minimumKopecks` | `100` | нижняя граница приложения, у банка её нет |
| `maximumKopecks` | `30000000` | разовая операция 300 000 ₽; Долями банк сам показывает только в пределах 4–200 000 ₽ |
| `returnUrl` | `https://sachkov.dev/payment/return` | текущая страница Web; старый hostname перенаправляет браузер |
| `notificationUrl` | `https://inside.sachkov.dev/billing/tbank/notification` | маршрут ниже |
| `receipt` | `{"taxation":"usn_income","tax":"none"}` | УСН «Доходы», без НДС |

Приложение передаёт `NotificationURL`, `SuccessURL` и `FailURL` в каждом `Init`, поэтому страницы
банка по умолчанию не мешают. HTTP-уведомления в кабинете рабочего терминала включает владелец;
запасной адрес — тот же `notificationUrl`.

Для запуска курса заполняйте [техническую форму и preflight](course-release-preflight.md):
URLs и принятые суммы вычисляются из текущего кода и решений, а receipt, limits и capabilities
подтверждаются актуальными фактами рабочего терминала. Значения в примерах не заменяют это evidence.

Правила продажи:

- Для новых платежей нужны терминал, контакт для чека и утверждённая редакция с условиями Product,
  сообщества и трёх календарных месяцев сопровождения. Это [редакция 7](../legal/purchase-v7.md)
  оферты разовой покупки с `commercialModel: product-lifetime-v1` (#1464), она действует с выпуска
  28.10.2026. Образ без неё отвечает на новый платёж `method_unavailable`. Условия редакции 6
  не заменяются меткой задним числом. Если выпуск с редакцией 7 переносится на другой день,
  до выпуска сверьте дату в тексте и в `effectiveFrom`: после публикации текст не правится.
  После выпуска проверьте, что `/legal/purchase` показывает «Версия 7», а `/legal/purchase/v6`
  по-прежнему открывается.
- В `TBANK_CONFIG_JSON` удалены `recurringCardConfirmed`, `cardOnlyHostedConfirmed` и `cardBinding`.
  Перед отдельно разрешённым выпуском удалите эти поля из четырёх файлов, сохранив идентификаторы
  терминала и ключ чтения существующих покупок. Примеры репозитория уже используют новую схему.
- Цена относится прямо к Product. Закрытие продажи и архив запрещают новый платёж, в том числе
  через Payment Link. Уже отправленная попытка сверяется по сохранённым условиям без нового Init.
- `billing.payment-recovery` сохраняет сверку банка и выдачу подтверждённого Product Access.
  Заданий продления, смены карты, Tribute и календарного отключения доступа нет.
- Возврат выполняется вручную в банке. Его подтверждение сохраняется финансовым фактом;
  отзыв Product Access является отдельным действием владельца.
- При включённой цене отсутствие терминала или контакта для чека останавливает запуск `api` и
  `billing-worker`. Сначала закрывайте продажи, затем убирайте настройки оплаты.

### Подготовка разовой покупки курса

Условия и принятые цены курса принадлежат [модели доступа](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/product/access-model.md#срок-прав-задаёт-предложение).
Пакет настройки задаёт отдельный Offer курса и `PaymentOption` с `mode: one_time`.
Существующий тариф «Подписка Inside» для этого не меняйте. Настройка не включает публичную продажу.

1. Через `POST /billing/admin` или владельческие MCP-инструменты сохраните `offers.save`:
   право на продукт, `community` без срока и `support` на три календарных месяца по
   [оферте редакции 7](../legal/purchase-v7.md). Если тариф предназначен
   для активации прежних учеников, задайте `availableForAssignment: true`.
2. Сохраните `paymentOptions.save` с ценой в копейках. Новое предложение остаётся неопубликованным,
   пока отдельная команда `offers.publish` не включит его после public-sale GO.
3. Для технической разовой покупки `Cohort` не нужен. `cohorts.save` с `stage: preorder` требует
   `startsOn` только для отображения потока. Не назначайте дату вместо владельца.
4. Для анкеты сначала сохраните ограниченный этим Offer шаблон `promotions.save`, затем архивируйте
   его через `promotions.archive` **до** публикации Offer. Активный шаблон с `code: null` дал бы
   скидку всем. Срок `startsAt < endsAt` обязателен; если дата окончания неизвестна, пакет ожидает
   её и не создаёт фиктивный срок. Импортируйте ники через `respondents.import` без сохранения в Git.
5. `respondents.issue` копирует архивный шаблон в личную акцию с одноразовым кодом. Публичный путь —
   `/products/<slug>/buy`; личный — тот же адрес с `?promo=<code>`. Код, список и ссылку храните
   только в защищённом канале. Отправка человеку требует разрешения на конкретное сообщение.
6. Когда владелец назначит смену цены, сохраните цену того же `PaymentOption` с его текущей
   `expectedRevision`. `priceAfterStartKopecks` у потока только показывает цену; автоматически
   деньги не меняет. Архивировать Offer при неизменном составе прав не требуется (ADR 0033).

Повторяйте одну команду с тем же `operationId` и тем же payload только для восстановления её ответа.
Перед новой операцией прочитайте текущую ревизию. Проверку оплаты выполняйте на bank-double и локальной
почте с изолированными identities. Реальные платежи, возвраты, сообщения и открытие продажи имеют
отдельные owner gates; техническая проверка их не разрешает.

## Public API routes

`infra/production/runtime/platform.caddy` проксирует в API и MCP ровно эти адреса, по строке на путь.
Метод «любой» значит, что Caddy метод не ограничивает. На POST- или GET-адресе другой метод получает
`404`: под `/integrations/` и `/internal/` пустой ответ Caddy. На остальных путях новый домен
показывает страницу web; старый hostname сначала возвращает 302 на тот же путь нового домена. Остальное поведение
edge описано в
[production delivery](production-delivery.md#проверки-готовности-и-маршрутизация).
Подлинность проверяет API или MCP, у каждого направления свой credential. Таблицу сверяет с Caddy
`scripts/production-runtime-contract.test.mjs`: расхождение метода или пути роняет проверку. Тот же тест
сверяет Caddy с `apps/backend/openapi/platform-api.json`: каждая операция API под `/integrations/` и
`/internal/` и каждый публичный адрес из списка внешних вызовов в тесте должны быть опубликованы.
Адрес, который намеренно не публикуется, тест перечисляет с причиной.

| Метод | Путь | Кто вызывает | Credential | Без него |
|---|---|---|---|---|
| POST | `/integrations/telegram/v1/sign-in/linked-identity` | коннектор Logto | bearer `TELEGRAM_SIGN_IN_INTEGRATION_SECRET` | `401` |
| любой | `/integrations/kinescope/v1/webhook` | Kinescope | Basic `KINESCOPE_WEBHOOK_USERNAME` и `KINESCOPE_WEBHOOK_PASSWORD` | `401 invalid_basic_credentials` |
| любой | `/integrations/kinescope/v1/authorize` | Kinescope DRM | Basic `KINESCOPE_CALLBACK_USERNAME` и `KINESCOPE_CALLBACK_PASSWORD` | `401 invalid_basic_credentials` |
| POST | `/billing/tbank/notification` | банк | подпись `Token` паролем терминала | `400 invalid_notification` |
| POST | `/integrations/telegram/v1/course-activation/binding` | бот Telegram | bearer `TELEGRAM_ACTIVATION_INGRESS_SECRET` | `401 unauthorized` |
| POST | `/integrations/telegram/v1/course-activation/own-access` | бот Telegram | bearer `TELEGRAM_ACTIVATION_INGRESS_SECRET` | `401 unauthorized` |
| POST | `/integrations/telegram/v1/course-activation/attempts` | бот Telegram | bearer `TELEGRAM_ACTIVATION_INGRESS_SECRET` | `401 unauthorized` |
| POST | `/integrations/telegram/v1/course-activation/evidence` | бот Telegram | bearer `TELEGRAM_ACTIVATION_INGRESS_SECRET` | `401 unauthorized` |
| POST | `/integrations/telegram/v1/course-activation/announcement` | бот Telegram | bearer `TELEGRAM_ACTIVATION_INGRESS_SECRET` | `401 unauthorized` |
| GET | `/billing/product-sales-states` | бот Telegram: дата старта потока | нет: публичный факт | `200` |
| POST | `/internal/billing-dispatch/authorize` | Telegram | bearer `TELEGRAM_COMMUNITY_DISPATCH_SECRET` | `401 unauthorized` |
| POST | `/internal/notifications/dispatch/authorize` | Telegram | bearer `NOTIFICATIONS_TELEGRAM_SECRET` | `401 unauthorized` |
| POST | `/integrations/telegram/v2/communications/authorize` | авторское меню бота | bearer `TELEGRAM_AUTHOR_AUTHORIZATION_SECRET` | `401 unauthorized` |
| POST | `/integrations/telegram/v2/communications/waitlist` | бот Telegram: активная аудитория набора и допуск отправки | bearer `TELEGRAM_AUTHOR_AUTHORIZATION_SECRET` | `401 unauthorized` |
| POST | `/integrations/telegram/v2/communications/product-access` | бот Telegram: у кого из получателей рассылки или воронки есть доступ к продукту | bearer `TELEGRAM_AUTHOR_AUTHORIZATION_SECRET` | `401 unauthorized` |
| POST | `/integrations/telegram/v2/communications/materials` | бот Telegram: публичные анонсы ленты и повторная проверка перед отправкой | bearer `TELEGRAM_AUTHOR_AUTHORIZATION_SECRET` | `401 unauthorized` |
| POST | `/integrations/telegram/v2/communications/validate-content` | авторское меню бота | bearer `TELEGRAM_AUTHOR_AUTHORIZATION_SECRET` | `401 unauthorized` |
| POST | `/integrations/telegram/v1/sales-funnel/events` | бот Telegram | bearer `TELEGRAM_SALES_FUNNEL_INGRESS_SECRET` | `401 unauthorized` (без настройки — тоже `401`) |
| любой | `/authoring-api/authoring/*` | перенос из Content (`pnpm authoring:release`) | bearer Logto автора с аудиторией API и право `materials:manage`; префикс снимается до API | `401`, без права — `403` |
| любой | `/mcp` | MCP-клиенты | bearer Logto с аудиторией API | `401` |
| любой | `/.well-known/oauth-protected-resource/mcp` | MCP-клиенты | нет: публичные метаданные | `200` |
| любой | `/mcp/learning` | агенты участников курса | bearer Logto с аудиторией учебного MCP и scope `learning:read`; доступ по аккаунту участника | `401`, без scope — `403` |
| любой | `/.well-known/oauth-protected-resource/mcp/learning` | агенты участников курса | нет: публичные метаданные учебного MCP | `200` |

Edge не ограничивает адрес отправителя: адрес исходящих запросов Telegram и банка репозиторию не
известен. Ограничение по сети — отдельное решение.

## Защищённые файлы через Caddy

С выпуска v52 ([#1766](https://github.com/sachkov-inside/platform/issues/1766)) закрытые картинки
всех ширин, скачиваемые файлы материалов, картинки и файлы заданий, файлы Product и аватар владельца
приходят браузеру с `sachkov.dev`. Браузер не обращается к `*.storage.yandexcloud.net`, поэтому
читатель, у которого хранилище недоступно (VPN, другие страны,
[#1437](https://github.com/sachkov-inside/platform/issues/1437)), видит их так же, как сам сайт.
Обложки и публичные файлы API отдаёт сам и до этого выпуска.

1. Браузер запрашивает адрес web, например `/api/materials/<id>/assets/<id>/images/960?contentVersion=N`.
   Маршрут `@protected_delivery` в `infra/production/runtime/platform.caddy` принимает только пути
   доставки и методы GET и HEAD. Присланный клиентом `X-Inside-Storage-Delivery` Caddy удаляет на
   всех путях, а `X-Inside-Storage-Delivery: edge` ставит только на этом маршруте.
2. BFF передаёт метку API вместе с сессией читателя. API проверяет доступ на каждый запрос, как
   раньше: отказ остаётся прежним (`404`, у аватара без сессии `401`). С доступом и меткой API
   отвечает `204`: тот же краткоживущий подписанный адрес объекта, что раньше уходил в
   перенаправление, лежит в `X-Inside-Storage-Location`, политика кэша для байтов в
   `X-Inside-Storage-Cache-Control`.
3. Caddy перехватывает ответ web (`handle_response`), только если адрес начинается с
   `https://inside-production-protected.storage.yandexcloud.net/`. Путь и строка запроса с
   подписью уходят в хранилище без изменений, `Host` равен имени bucket, как требует подпись.
   Cookie, Authorization, `X-*`, `Sec-*`, Referer, Origin и условные заголовки клиента в хранилище
   не уходят; `Range` и `If-Range` уходят. HEAD читается из хранилища как GET, клиент получает
   только заголовки.
4. Клиент получает байты с `Content-Type`, `Content-Length`, `ETag`, `Content-Disposition` и
   `Content-Range` хранилища, а также `Set-Cookie` от web, если BFF обновил сессию. Служебные
   заголовки, `x-amz-*`, `Server` и `Set-Cookie` хранилища удаляются; Caddy добавляет `nosniff`,
   `Content-Security-Policy: default-src 'none'; sandbox` и `X-Robots-Tag: noindex, nofollow`.
   `Cache-Control` опубликованного материала (адрес содержит `contentVersion`):
   `private, max-age=<секунд>, immutable`, не больше года и не дольше оставшегося срока доступа.
   Предпросмотр, задания, файлы Product и аватар получают `private, no-store`. Выход из аккаунта
   отправляет `Clear-Site-Data: "cache", "storage"`, и браузер забывает сохранённые байты.

Ошибки не раскрывают хранилище: нет объекта (его `404`) даёт пустой `404`, `416` даёт пустой `416`,
любой другой ответ хранилища, его недоступность и адрес другого bucket или хоста дают пустой `502`.
Без метки (локальная разработка, тесты, прямой вызов API) API по-прежнему отвечает `302` на
подписанный адрес. Production CSP `img-src` адресов хранилища не содержит
([ADR 0028](../adr/0028-web-edge-hardening.md)).

Выпуск не меняет файлов сервера: фрагмент Caddy приходит с выпуском. Перехват ждёт адрес в форме
production по умолчанию: виртуальный хост bucket на `storage.yandexcloud.net`, то есть в `api.env`
нет `OBJECT_STORAGE_SIGNED_GET_ENDPOINT`, а `OBJECT_STORAGE_FORCE_PATH_STYLE` отсутствует или равен
`false`. Имя bucket записано в `platform.caddy` и `apps/web/test/production/pass-config.ts`, и
`scripts/production-runtime-contract.test.mjs` требует их совпадения. Перед сменой
`OBJECT_STORAGE_PROTECTED_BUCKET` или формы адреса выпустите эти места заново, иначе каждый
закрытый файл получит `502`.

Локальная проверка точного production-фрагмента с поддельными web и хранилищем:
`CADDY_EXECUTABLE=<caddy 2.11.9> node scripts/fixtures/production-runtime/probe-protected-delivery.mjs`.
После выпуска (только чтение):

- закрытая картинка урока у ученика загружается, когда хранилище с устройства недоступно (например,
  через VPN), и в DevTools приходит с `sachkov.dev`: `200`, `Cache-Control: private, max-age=…, immutable`,
  без `X-Inside-*`; запросов к `*.storage.yandexcloud.net` нет;
- тот же адрес без сессии и с присланным `X-Inside-Storage-Delivery: edge` отвечает `404` без
  `X-Inside-Storage-Location`;
- в [проходе доступа](#проход-доступа-после-выпуска) клетка `assets@browser` отмечена
  `HTTP 200 private с sachkov.dev`; перенаправление в хранилище делает её красной, поэтому проход
  против выпуска до v52 по этой клетке красный.

## Joint rollout with Telegram #45

Номера шагов совпадают с разделом «Совместная выкладка с Platform» в `docs/operations/production.md`
Telegram ([Telegram #45](https://github.com/sachkov-inside/inside-telegram/issues/45)). Здесь — что
делает Platform на каждом шаге.

1. **Подготовка.** Точный SHA и digest образов выпуска Platform, секреты каждой пары из
   [таблицы](#server-owned-configuration), пароли principals и файлы брокера по разделу [Broker](#broker).
2. **Community mutations на паузе.** В `/etc/inside/runtime` нет `TELEGRAM_COMMUNITY_*` и
   `TELEGRAM_ACTIVATION_INGRESS_SECRET`; остальные группы, включая оплату, notifications и
   communications, заполнены. Продажа в каталоге выключена: production пуст.
3. **Backup обеих баз.** Полная копия кластера: `sudo systemctl start inside-pgbackrest-backup@full.service`
   ([foundation](production-foundation.md)), сохранённые конфигурации и прежние digest.
4. **Остановка старых поколений.** Делает deploy Platform: он включает maintenance и дренирует воркеры
   прежнего выпуска до миграций.
5. **Platform.** `deploy vN` ([production delivery](production-delivery.md#run-deployment-or-rollback)):
   образы выпуска и `rabbitmq`, миграции, брокер с определениями, где есть principal `telegram`, затем
   `api`, `mcp`, пять воркеров и `web`, readiness и маршруты Caddy. Сеть `broker` создаётся здесь.
   Проверка: [процессы](#checks-after-rollout) и маршруты из [таблицы](#public-api-routes).
   `notifications-worker` с этого шага публикует и в очереди Telegram. До шага 11 их никто не читает:
   заполненная до своей [ёмкости](notification-transport.md#local-operation) очередь отклоняет
   публикацию, и команды ждут в outbox PostgreSQL без потерь.
6. **Telegram.** Миграции и запуск приложения Telegram с сетью брокера. Platform ничего не меняет.
   Выпуск Telegram принимает вид `access_ending` в `inside.notification-delivery.v1` (#909): с шага 5
   Platform ставит его в очередь подписки, и прежний бот отклонил бы такую команду.
7. **Webhook.** Сторона Telegram.
8. **Привязка и Evidence.** Владелец привязывает Telegram из сессии Platform; маршрут
   `membership-evidence` уже опубликован.
9. **Сообщество.** После того как Telegram включил `TELEGRAM_COMMUNITY_MODE=live`: добавьте в `api.env` и
   `billing-worker.env` три `TELEGRAM_COMMUNITY_*` и `TELEGRAM_COMMUNITY_CONTRACT_VERSION=inside.community-entitlement.v2`,
   затем [пересоздайте](#изменение-настройки-без-нового-выпуска) `api` и `billing-worker`. Проверка:
   `POST /internal/billing-dispatch/authorize` без bearer отвечает `401`, в логе `billing-worker` нет
   `operator_attention`. Проверочная покупка владельца на этом шаге Telegram — реальный платёж на
   рабочем терминале (Workspace #184): перед ней владелец открывает продажу разового продукта
   кнопкой «Открыть продажи» на вкладке «Продажа» страницы продукта
   (`/authoring/products/<productId>?tab=sale`, #1718), а после проверки при необходимости
   закрывает её до шага 12. Вкладка «Тарифы» прежнего `/authoring/access` удалена (#1693, #1721).

   **Удаления из группы включены** по решению владельца 04.10.2026 (спецификация #907). Telegram
   включает `TELEGRAM_COMMUNITY_MODE=live` вместе с `TELEGRAM_COMMUNITY_REMOVALS_ENABLED=true`; прежний
   запрет удалений больше не действует. Platform для этого ничего не меняет: CommunityEntitlement без
   действующего основания уже даёт `denied` в момент границы, без запаса, и бот исполняет удаление.
   Это касается любого доступа с концом: оплаченного, подарочного и ручного. За три дня до границы
   доступа без продления человек получает `access_ending` со ссылкой на оформление Offer, в момент
   границы — `access_expired`. Проверка после включения: список `GET community-entitlements/members-without-right`
   (`platform:admin`) со временем пустеет. У Account с закончившимся доступом
   `GET community-entitlements/<accountId>` показывает последнюю операцию с `access.kind = denied`
   и её `appliedState`. Если список растёт или бот отклоняет операции, Telegram выключает удаления
   (`TELEGRAM_COMMUNITY_REMOVALS_ENABLED=false`), затем операцию разбирают по этому же маршруту.
10. **Активация.** Добавьте `TELEGRAM_ACTIVATION_INGRESS_SECRET` в `api.env` и пересоздайте `api`; затем
    Telegram включает `TELEGRAM_ACTIVATION_ENABLED=true`.
11. **Уведомления.** `notifications-worker` уже подключён к брокеру с шага 5. После включения
    Telegram у очередей `telegram.notifications.subscription.v1` и `telegram.notifications.material.v1`
    появляются consumers (команда в [проверках](#checks-after-rollout)).
12. **Авторское меню и воронки.** Маршруты `communications/authorize`, `validate-content` и `waitlist` опубликованы
    с шага 5; проверка — в разделе «Воронки идут».

Постоянную продажу разового продукта владелец включает после шага 12; приёмка реальными платежами —
Workspace #184.

Тарифы, подписки, приглашения к их покупке и классификации допуска удалены. Исторические записи
не являются правом открыть новую оплату. Course Activation сохраняет старые пути протокола только
для согласованного перехода приложений и восстановления receipts, без подписочного поведения.

## Checks after rollout

Команды читают состояние и ничего не меняют. Имена контейнеров следуют `PLATFORM_COMPOSE_PROJECT`
(`inside-platform-production`).

### Штатная read-only проверка выпуска

После deploy выполните инструмент из проверенного checkout. Он поддерживает текущую Platform schema
после `0082_domain_names` и Telegram activation contract с `products.v1`.
Локально нужны toolchain проекта, установленные pnpm dependencies, Python 3.9+ и SSH-доступ оператора.
На сервере нужны Python 3.9+, Docker, curl,
psql внутри PostgreSQL-контейнера и доступ к server-owned manifest/state/configuration.

```bash
pnpm production:verify --host inside-production --application platform --version v22
pnpm production:verify --host inside-production --application telegram --version v9
# Опционально: counts действующих credentials существующего access-pass application, без значений.
pnpm production:verify --host inside-production --application platform --version v22 --logto-app-id TEST_APP_ID
```

Замените версии фактически выложенными. Version/SHA/digest/schema берутся из выбранного release
manifest, который проверяется канонической схемой до сравнения фактов. Они сверяются со state, образом и живым readiness. Инструмент передаёт исходник через SSH
в памяти; серверные файлы не устанавливает. При наличии checkout с toolchain и pnpm dependencies на host используйте
`python3 scripts/production-verify/verify.py --local --application platform --version v22`.

JSON содержит `passed`, время и список `checks`: `passed`, `failed` или `not_checked` с основанием.
Exit `0` означает, что выполненные обязательные проверки прошли; `not_checked` остаётся явным
ограничением. Exit `1` означает отказ проверки либо невозможность собрать обязательные факты.
Exit `2` означает ошибку аргументов. При первом `failed` инструмент останавливается; оператор
сообщает координатору до дальнейших действий. Инструмент не делает rollback или forward repair.

Platform проверяет процессы, readiness API/Web/MCP, изображения и ревизии, воркеры, маршруты Caddy,
очереди, память, timer и текущий доменный каталог. Пустой POST на `/billing/tbank/notification`
по-прежнему должен вернуть `400 invalid_notification`. Только эта проба посылает
`x-inside-production-verify: bank-webhook-rejection`; HTTPS идёт через loopback Caddy без HTTP proxy.
Правила сигнала и границу доверия маркера описывает [runbook сторожа](production-monitoring.md).
Incompatible rollback запись допустима, когда
она совпадает с manifest; наличие записи не означает разрешённый откат. `rollback=null` означает,
что gateway не предлагает откат, и допустим после rollback или forward repair. Колонки индексов не
считаются колонками таблиц. Формат материалов читается из `materials.materials.format_id`;
историческая таблица `materials.formats` не используется. Опциональная проверка Logto сравнивает
`expires_at` с `now()` PostgreSQL и выводит только количества.

Telegram проверяет app/state/operation, digest/revision/migrations identity, readiness, опубликованные HTTP-маршруты,
metrics/logs, текущие webhook и права бота. Telegram хранит последнюю ошибку доставки webhook до следующей
ошибки. Ошибку не позже окончания успешной выкладки (`updatedAt` в `operation.json`, его gateway пишет после
проверки готовности) проверка пропускает и пишет её время UTC в основании. Более поздняя ошибка, ошибка без даты
или нечитаемое время выкладки дают отказ. Числовой Bot ID сверяется с токеном; логическое
`TELEGRAM_BOT_IDENTITY` не считается числовым ID. Синтетические непривязанные чтения `binding` и
`own-access` проверяют activation с заголовком `x-inside-domain-names: products.v1`.
Конфигурация читается через `loadApplicationConfig` из фактического окружения контейнера,
поэтому пустые значения и комментарии в env-файле не разбираются повторно. Отсутствие cohorts config даёт `not_checked`: приветствие без даты разрешено. Это само по себе
не доказывает отсутствие регрессии; при подозрении сравните прежнюю конфигурацию. Частичная пара
настроек даёт отказ.

SQL работает с `default_transaction_read_only=on` и `statement_timeout=15000`. Инструмент не
создаёт sign-in tokens, binding, activation attempts, покупки или сообщения. Он не меняет webhook,
настройки, права, процесс или базу. Секреты, персональные строки и stderr команд не включаются в JSON.
Пять накопительных счётчиков проверяются с момента старта app; `community_effects_unknown`
показывает текущее значение. Его ноль не доказывает отсутствие прежних неизвестных исходов.
Ненулевой исторический счётчик требует разбора,
а не рестарта ради зелёной проверки.

Для отдельного наблюдения после восстановления добавьте ограниченный интервал:

```bash
pnpm production:verify --host inside-production --application telegram --version v19 --telegram-observe-seconds 30
```

Допустимы 1–60 секунд. Поле `telegramObservation` содержит границы UTC, фактическую длительность,
два снимка и отдельные проверки. Инструмент собирает его перед штатными проверками.
Поэтому отказ накопительного счётчика сохраняет наблюдение в JSON и по-прежнему возвращает exit `1`.
Успешный интервал никогда не заменяет штатный результат. Отказ или недоступность наблюдения также исключает exit `0`.

Наблюдение сравнивает пять счётчиков, контейнер, время старта и число рестартов.
Прирост, уменьшение, пропуск или неконечное значение счётчика означают отказ.
Readiness и здоровье контейнера должны быть исправны в обоих снимках.
Показатели очередей сверки и сообщества, возраста ожидающих работ, доставки evidence
и неизвестных исходов должны быть нулевыми в обоих снимках.
Журнал проверяется только между указанными границами тем же фильтром ошибок, что штатная проверка.
JSON не содержит строки журнала. Ошибка чтения даёт `not_checked` и неуспешное наблюдение.

Два снимка не доказывают непрерывную готовность или отсутствие промежуточного роста очередей.
Показатели отражают последние измерения приложения, а не прямой запрос очередей в базе.
Наблюдение не проверяет `membership_provider_state` и не восстанавливает прежние приросты счётчиков.
Для разбора истории отдельно сопоставьте журнал и `membership_provider_observations` через read-only SQL.
Нулевой прирост без рабочих запросов не доказывает доступность Telegram Bot API.
Выбор полноценного мониторинга остаётся в #1411; этот интервал не меняет его архитектуру.

Инструмент дополняет Production access pass и ручные шаги runbook. Он не подтверждает живой
`/start`, привязку, положительное own-access тестового Account, платежи, восстановление backup
или сохранность данных между двумя выпусками. Эти критерии проверяются отдельно.

`pnpm test:tooling` выполняет unit-тесты без production credentials и Docker.
CI job Integration выполняет SQL-контракты на изолированной PostgreSQL.
С SQL-контрактами выполните `pnpm production:verify:sql-test` только после получения Docker-слота.
Этот тест запускает отдельный PostgreSQL без опубликованных портов и удаляет только свой контейнер
и его volumes даже при отказе. Общий stand и его данные он не трогает.

**Доступ глазами тестовых Accounts.** Job `Production access pass` идёт в `deploy.yml` сам; его
итог и разбор красного результата описаны в разделе
[Проход доступа после выпуска](#проход-доступа-после-выпуска).

**Процессы.** `migrations` завершился, девять процессов и `rabbitmq` — `running` и `healthy`, у
воркеров в логе `"status":"ready"`:

```bash
docker ps --filter label=com.docker.compose.project=inside-platform-production \
  --format '{{.Names}} {{.Status}}'
```

**Бот достаёт до Platform.** Неподписанные запросы доходят до API. Если маршрута в Caddy нет,
`course-activation/binding` отвечает пустым `404`, а `billing/product-sales-states` возвращает страницу web с `404`. Обе команды
печатают тело и код одного ответа:

```bash
curl --silent --request POST --write-out '\n%{http_code}\n' \
  https://inside.sachkov.dev/integrations/telegram/v1/course-activation/binding
# тело с "code":"unauthorized", затем 401
curl --silent --write-out '\n%{http_code}\n' https://inside.sachkov.dev/billing/product-sales-states
# JSON с "items", затем 200
```

**Оплата жива.**

- Неподписанный POST доходит до API и отклоняется, а не попадает на web: тело и код одного ответа —
  problem details с `"code":"invalid_notification"` и `400`. Страница web на этом адресе значила бы, что
  маршрута в Caddy нет.

  ```bash
  curl --silent --request POST --write-out '\n%{http_code}\n' \
    https://inside.sachkov.dev/billing/tbank/notification
  # тело с "code":"invalid_notification", затем 400
  ```

- `api` и `billing-worker` запустились без отказа конфигурации продажи; в логе `billing-worker` нет
  `operator_attention`.
- Продажа продукта открывается кнопкой «Открыть продажи» на вкладке «Продажа» страницы продукта
  (`/authoring/products/<productId>?tab=sale`, #1718); прежний `/authoring/billing` перенаправляет
  в «Платежи».
- Покупка, уведомление банка, возврат и чеки на каждом способе формы проверяются DEMO на тестовом
  терминале и живой приёмкой в #184, не этим списком.

**Письма уходят.**

- Код подтверждения адреса для чека приходит на собственный адрес владельца: это SMTP из
  `BILLING_CONTACT_*`.
- В логе `notifications-worker` нет `delivery_not_configured`, `email_dispatch_failed` и
  `operator_attention`.
- У очередей Platform и Telegram есть получатели, сообщения не копятся:

  ```bash
  docker exec inside-platform-production-rabbitmq-1 \
    rabbitmqctl list_queues --vhost inside-production name messages consumers
  ```

**Воронки идут.**

- Статистика рассылок и `trackingBacklog` читаются MCP-инструментом `communications_statistics_read`.
  Страница `/authoring/communications/broadcasts` с #419 отвечает 404, поэтому проверку ведёт агент
  владельца, подключённый к `/mcp`; у его аккаунта есть право `communications:manage` и связанный
  Telegram. Вход — новый `operationId` (UUID), `expectedRevision: 0` и `payload: {}`. Ответ
  `ok: true` с `trackingBacklog.kind: "ready"` значит, что provider отдал статистику, а процесс `mcp`
  прочитал очередь переходов; `pending` и `oldestAgeSeconds` показывают, копятся ли переходы.
  `kind: "unavailable"` — `mcp` не прочитал таблицу `communications.tracking_hits`. Любой
  `ok: false` — сбой, код в `error.code`: `provider_unavailable` — provider недоступен,
  `link_required` — у аккаунта нет связанного Telegram.
- Разрешение автора без bearer отвечает `401` с `"code":"unauthorized"`. Переход проверяется токеном
  правильного формата, но несуществующим — 43 символа `A`, как в шаге 12 совместной выкладки в
  `docs/operations/production.md` Telegram. Web передаёт такой токен в backend, backend спрашивает
  provider, и `404` с телом «Ссылка не найдена.» означает, что provider ответил. Токен неверного формата
  web отсекает сам: тоже `404`, но с телом «Ссылка недействительна.», поэтому он работу provider не
  доказывает. `503` с телом «Переход временно недоступен. Попробуйте ещё раз.» — provider недоступен
  или не задан `TELEGRAM_TRACKING_ORIGIN`. Обе команды печатают тело и код одного ответа:

  ```bash
  curl --silent --request POST --write-out '\n%{http_code}\n' \
    https://inside.sachkov.dev/integrations/telegram/v2/communications/authorize
  # тело с "code":"unauthorized", затем 401
  curl --silent --write-out '\n%{http_code}\n' \
    "https://sachkov.dev/communications/visit?token=$(printf 'A%.0s' $(seq 43))"
  # Ссылка не найдена., затем 404
  ```

- Запуск воронки и доставка людям проверяются на стороне Telegram в #184.

## Проход доступа после выпуска

Job `Production access pass` (#906) входит в production тестовыми identities и сверяет, что каждая
видит и чего не видит. Перечень identities, вход и секреты описаны в
[тестовых identities production](production-test-identities.md).

**Когда идёт.** `deploy.yml` запускает job после job `deploy` при `deploy` и при `rollback`.
Серверная операция `deploy-release` завершается после проверки готовности `api` и `web`
(`infra/production/deploy/deploy-release`). Исключение — deploy уже активной версии: операция
сразу выходит без изменений и без проверки готовности, а проход идёт против работающего выпуска. Job получает `deployed-sha` — `source.sha` из
`release-manifest.json` выпуска. Без SHA проход после deploy красный. Ручной запуск: GitHub
Actions → `Production access pass` → `Run workflow` на `main`, вход `deployed-sha` по желанию.

**Секреты вызова.** Job `access-pass` в `deploy.yml` задаёт `secrets: inherit` (#942).
В `production-access.yml` job `pass` привязан к `environment: Production`, где хранятся секреты
прохода. Привязка Environment остаётся в вызываемом job; переносить секреты в репозиторий не нужно.
Проверки PR проверяют этот контракт конфигурации; выдачу секретов подтверждает проход после deploy.

**Что проверяет.** Клетки прохода перечислены в `apps/web/test/production/pass-config.ts`; каждая
называется строкой матрицы проверок доступа и транспортом: `browser` (Web/BFF под настоящей
сессией), `learner-mcp`, `owner-mcp`. Ученик A читает тело, картинку и задание Product A и смотрит
основное видео закрытого урока: получает playback session с токеном и лицензию Kinescope. Account без
entitlement, ученик B, expired и anonymous не получают их закрытых bytes и playback session этого
видео. Гость и Account без entitlement (без связанного Telegram) не получают тело и playback session
бесплатного урока курса ([ADR 0042](../adr/0042-free-product-lesson-needs-telegram.md)).
Materials-only и Billing-only открывают свои административные чтения и получают отказ на чужих.
Клетки Product B отложены решением владельца в #905.

Для тестовых email identities браузерный вход передаёт `entry=account-choice` в `/auth/sign-in`.
Этот режим открывает обычный OIDC flow, куда проход добавляет one-time token. Параметр нужен после
перехода основного входа на прямой Telegram flow (#1590); social authorization requests остаются вне
allowlist прохода.

**Только чтение.** Раннер проверяет каждый запрос до отправки (`pass-requests.ts`): GET и HEAD, MCP
POST к названным read-only tools, выдача playback session видео и закрытый перечень операций входа
Logto и BFF. Плееру Kinescope разрешены чтения записи и запрос лицензии: Kinescope спрашивает
authorization backend Platform, который только повторяет решение доступа. Метрики и журналы плеера
(`player-metrics.kinescope.io`, `sentry.kinescope.io`) и сохранение позиции видео не уходят.
Другой запрос раннер отклоняет и не отправляет. Страница сама шлёт записи, например прогресс чтения;
отчёт перечисляет их в разделе запросов вне allowlist, и итог от них не краснеет.
Шаг redirect в браузере Playwright перехватить не даёт: раннер проверяет его после отправки, и шаг
вне allowlist помечен в отчёте «отправлен» и делает итог красным. Запросы Node и context по redirect
не идут.

**Итог.** Artifact `production-access-report-<попытка>` содержит `report.json` и `report.md`: deployed
SHA, ожидание, факт, уровень и статус каждой клетки, отдельные счётчики результата и отсрочек.
[Проверенный объём и условия пересмотра отсрочек](production-test-identities.md#проверенный-объём-и-пересмотр-отсрочек)
определяют зелёный итог. Расхождение, «не проверено», недействующая отсрочка или отсутствие SHA после
deploy делают job красным. Автоматического отката нет: выпуск остаётся в production.

### Разбор красного прохода

1. Откройте `report.md` из artifact run. Cookies, токены и email отчёт не содержит.
2. **«не проверено» с причиной.** Причина — первая строка ошибки теста. Сеть до production
   иногда обрывается: при сетевой причине перезапустите job один раз (`Re-run failed jobs`).
   Identity видит экран условий или не находится в Logto — повторите шаг одноразовой настройки
   из [тестовых identities](production-test-identities.md). Иначе откройте issue с меткой
   `needs-triage` и исправьте проход.
3. **«расхождение», ожидался доступ.** Ученик A потерял доступ к своему Product. Откройте issue с
   меткой `needs-triage` и сообщите владельцу: выпуск закрыл материал оплаченному ученику.
4. **«расхождение», ожидался отказ.** Identity прочитала закрытый материал без права: это утечка.
   Сразу сообщите владельцу в канале, из которого шёл deploy: клетку, ссылку на run и deployed
   SHA. Откройте issue с меткой `needs-triage` и той же информацией. Репозиторий публичный, поэтому
   текст закрытого материала в issue не копируйте. Решение об откате принимает владелец; откат
   описан в [production delivery](production-delivery.md#run-deployment-or-rollback).

```bash
gh issue create --label needs-triage \
  --title "Production access pass: <клетка> — <статус>" \
  --body "Run: <ссылка>. Deployed SHA: <sha>. Клетка, ожидание и факт — из report.md."
```

## VPS resources

Оценка сделана по данным репозитория, к серверу не обращались. Production-сервер: 2 CPU и 3910 MiB
RAM; при замере [#355](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/verification/production-release-355.md) до сборки кандидата было доступно
2061 MiB.

Память процессов снята `pnpm compose:production:smoke` 15.09.2026 сразу после readiness: пустая база,
без нагрузки, Docker Desktop на macOS. На сервере цифры будут того же порядка, но не равны.

| Процесс | Память | Предел |
|---|---:|---|
| `api` | 256 MiB | 512 MiB |
| `mcp` | 260 MiB | 512 MiB |
| `web` | 78 MiB | 512 MiB |
| `material-assets-worker` | 236 MiB | 768 MiB |
| `profile-avatars-worker` | 161 MiB | 512 MiB |
| `video-deletions-worker` | 234 MiB | 512 MiB |
| `billing-worker` (новый) | 223 MiB | 512 MiB |
| `notifications-worker` (новый) | 247 MiB | 512 MiB |
| `rabbitmq` (новый) | 150 MiB | `mem_limit` и порог памяти брокера — в `compose.production.yaml` |
| **Всё приложение и брокер** | **≈1850 MiB** | |

Пределы приложения (#688) — предохранитель: процесс с утечкой памяти или лавиной потоков упирается
в свой `mem_limit` и `pids_limit` (256) и перезапускается, не забирая память PostgreSQL и Logto.
Блок брокера #688 не меняет: `deploy-release` пересоздал бы брокер при выкладке, а он переживает
выпуски. Это не бюджет: сумма пределов больше памяти сервера, одновременный рост всех процессов они не
остановят. Если процесс упирается в предел при обычной работе, `docker inspect` показывает
`OOMKilled: true` — предел поднимают по замеру, а не снимают.

Новые процессы добавляют около 620 MiB в покое и до ≈1,2 GiB, если брокер дорастёт до своего
`mem_limit` (768 MiB). Два варианта, потому что замер #355 не говорит, работала ли тогда Platform:

- доступные 2061 MiB уже учитывали работающую Platform — после выпуска останется около 1,4 GiB, а при
  брокере на пределе около 0,8 GiB;
- Platform тогда не работала — в покое останется около 200 MiB, а при брокере на пределе не хватит
  около 400 MiB. Это нехватка.

Какой вариант верен, покажет только замер на сервере.

CPU в покое этим smoke не измерен: снимок сделан в момент readiness, когда воркеры одновременно
брали по 20–28% CPU. Постоянный расход известен по #355 — проверки здоровья: проверка воркера стоит
0,82 с CPU, проверка API — 0,30 с, интервал у всех 5 с. Пять воркеров дают ≈0,8 CPU, `api`, `mcp` и
`web` ещё ≈0,2 CPU: около одного CPU из двух уходит только на проверки.

Рекомендации в порядке применения:

1. Сразу после выкладки в #184 снять `free -m` и `docker stats --no-stream` на сервере.
2. Если доступно меньше 500 MiB, ограничить память Node у воркеров (`NODE_OPTIONS=--max-old-space-size`)
   или добавить swap 2 GiB. Если нехватка устойчивая — увеличить VPS до 8 GiB RAM.
3. Снизить стоимость проверок здоровья воркеров: реже проверять или проверять дешевле. Это отдельное
   решение: интервал входит в readiness при deploy.

## Limits

- Брокер — один узел без отказоустойчивости; его отказ виден по сигналам
  [сторожа](production-monitoring.md) о контейнере и outbox уведомлений.
- Память и CPU оценены по локальному smoke; реальный запас сервера не измерен.
- Служебные маршруты выпускаются с проверкой по секретам без ограничения адреса отправителя; `remote_ip` добавится позже.
- Проверки этого runbook и production-smoke локальные; production-сервер они не трогают.

## Зафиксированный source и итог выпуска (#1430)

Команда владельца на выпуск фиксирует один commit `main`; release workflow проверяет GitHub
`workflow_dispatch` binding и сохраняет source при последующих изменениях main. Публикация
использует только trusted source evidence с доказанным совпадением полного дерева и исполняет
missing checks. Receipt `release-source-receipt-<producing attempt>` содержит source/tree, provider runs и gaps;
source checks не заменяют проверку image revision/digest и immutable ordinal manifest.

Разрешение на выпуск охватывает публикацию, выкладку и проверку production как один результат.
Перед downtime сообщите ожидаемый перерыв. Сохраняйте обязательные fresh backup и isolated
restore; успешная restore proof не разрешает восстановление production. После выкладки проверьте
выбранную версию, доступность и применимые критические сценарии (login, права, ключевые страницы)
на безопасных тестовых данных. Реальные платежи, outbound messages, продажи и публикация
контента/юридических документов требуют прежних отдельных разрешений.

Итоговый receipt отдельно фиксирует publication, deployment, version/availability и каждый
production scenario: passed, failed или deferred с причиной и evidence. Недоступная тестовая
учётная запись оставляет явный gap. Required verification failure исключает успешный итог,
даже если серверная выкладка завершилась. При отказе запишите фактический deployed state и
подготовьте проверенный recovery plan с совместимостью и допустимым rollback window.
Rollback или repair-forward выполняется только по новой команде владельца; автоматические
down-migrations и restore production database не разрешены.
