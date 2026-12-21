# Подготовка production VPS

Этот runbook описывает комплект, подготовленный в #239 и дополненный ограниченным deployment
interface в #243, для будущей одноразовой настройки production VPS. Сама VPS в этих задачах не
изменяется: owner сначала переустановит её, а затем применит комплект в owner-gated задаче #244.
Обычные release и deploy не должны повторно provision-ить хост.

Не запускайте provisioning script на текущем сервере до clean reinstall и явного GO в #244. Он
устанавливает системные пакеты, включает firewall и сервисы и занимает выделенные Platform пути.

## Production-сервер

Исходный сервер `201.24.126.23` подтверждён 5 сентября 2026 года в
[#244](https://github.com/sachkov-inside/platform/issues/244). 20 октября владелец перенёс рабочую
площадку в Амстердам. Текущее состояние и условия возврата описаны в
[runbook переноса](production-amsterdam.md):

| Параметр | Значение |
|---|---|
| Провайдер | Timeweb Cloud |
| Имя в панели | Wise Finch, AMS |
| IPv4 | `147.45.166.174` |
| Административный доступ | `ssh root@147.45.166.174`, по SSH-ключу |
| Выбранная ОС после переустановки | Ubuntu 26.04 LTS |
| Публичные домены | `sachkov.dev`, `www.sachkov.dev`, `inside.sachkov.dev`, `auth.sachkov.dev` |

Адрес определяет целевой сервер, но не доказывает готовность приложения. Фактическую версию ОС,
ключ хоста, DNS/TLS и состояние сервисов проверяют перед настройкой. Секреты и приватные SSH-ключи
в этом документе не хранятся.

## Что лежит в комплекте

| Путь | Назначение |
|---|---|
| `infra/production/host/provision-host.sh` | Единственная команда первичной подготовки чистой Ubuntu VPS |
| `infra/production/host/Caddyfile` | Безопасный Caddy baseline без публичных application routes |
| `infra/production/host/install-caddy.sh` | Официальный amd64 пакет Caddy с закреплёнными версией и SHA-256 |
| `infra/production/host/inside-deploy` | Root-owned gateway для двух допустимых forced SSH commands |
| `infra/production/host/configure-deploy-key.sh` | Идемпотентная установка одного ограниченного deployment key |
| `infra/production/host/journald-size.conf` | Предел журнала systemd 500 МБ |
| `config/production/foundation/*.env.example` | Шаблоны конфигурации и секретов без реальных значений |
| `infra/production/database/` | Долгоживущий PostgreSQL 18 + pgBackRest, backup timers и restore entrypoint |
| `infra/production/logto/` | Отдельный долгоживущий Logto stack |
| `infra/production/secrets/README.md` | Подготовка age recipients и доставка env через SOPS |

Application Compose, release artifacts и регулярный deploy принадлежат #236, #235 и #243. Этот
комплект не добавляет GitHub Actions jobs, не создаёт тестовый VPS и не содержит production
credentials.

## Что делает provisioning script

Команда рассчитана на чистую Ubuntu 24.04 или 26.04 LTS. Для production выбран выпуск 26.04 LTS:

```bash
sudo infra/production/host/provision-host.sh
```

Она:

1. Проверяет запуск от `root`, Ubuntu 24.04 или 26.04 LTS и отсутствие чужих данных в managed paths.
2. Устанавливает из Ubuntu repositories Docker Engine, Compose v2, Buildx, OpenSSH, UFW, age и
   `util-linux` с командой `flock`, использующей блокировку ядра. Caddy устанавливает отдельно
   через `install-caddy.sh` из официального Caddy stable repository: версия и checksum принадлежат
   этому скрипту. Комплект рассчитан на amd64.
3. Создаёт заблокированного по паролю пользователя `inside-deploy`. Его sudoers rule разрешает
   только root-owned `inside-deploy` gateway и сохраняет только `SSH_ORIGINAL_COMMAND`.
4. Создаёт отдельные root-owned пути для server configuration, staged Releases и deployment
   journal; устанавливает `jq`, gateway и установщик ключа.
5. Копирует долгоживущие database/Logto definitions в `/opt/inside/foundation`, устанавливает
   Caddy baseline, backup command и systemd units.
6. Включает Docker, SSH, Caddy и UFW; наружу разрешены только TCP 22, 80 и 443, а также UDP 443.
   Публичный Caddy listener использует HTTP/1.1, HTTP/2 и HTTP/3. После исправления
   серверного дефекта обновлением Caddy в #399 HTTP/3 включён по решению владельца.
   HTTP/2 и HTTP/1.1 сохраняют доступность для клиентов и сетей без QUIC. Разрешение
   UDP в firewall само по себе не доказывает работоспособность HTTP/3.
7. Устанавливает `/etc/docker/daemon.json` из `docker-daemon.json`. Он направляет pull образов
   Docker Hub (образ брокера) через публичное зеркало `mirror.gcr.io`: анонимный лимит Docker Hub
   считается по адресу сервера и в Workspace #184 остановил выкладку на шаге `pull`. Изменение
   зеркала на работающем сервере применяется `systemctl reload docker` без перезапуска
   контейнеров; проверка — `docker info --format '{{json .RegistryConfig.Mirrors}}'`. Тот же файл
   ограничивает журналы контейнеров, см. [ротацию журналов](#ротация-журналов-контейнеров).
8. Устанавливает `/etc/systemd/journald.conf.d/inside-size.conf` из `journald-size.conf` и
   перезапускает `systemd-journald`: журнал systemd занимает не больше 500 МБ, см.
   [предел журнала systemd](#предел-журнала-systemd).

Скрипт не определяет размер VPS, не создаёт SSH key, DNS, buckets или credentials, не запускает
PostgreSQL/Logto и не включает backup timers. Эти решения и действия выполняются в #244. После
первого успешного запуска marker `/etc/inside/host-provisioned` позволяет безопасно повторить
команду для обновления только принадлежащих комплекту файлов.

## Ротация журналов контейнеров

Docker пишет журнал каждого контейнера драйвером `json-file`. `docker-daemon.json` задаёт хосту
ротацию по умолчанию: новый файл начинается после 20 МБ, хранятся пять файлов, то есть до 100 МБ
на контейнер. Одно значение хоста покрывает все контейнеры сервера: Platform, брокер, PostgreSQL,
Logto и контейнеры Telegram. Поэтому production Compose-файлы Platform не задают `logging`, иначе
сервис обошёл бы ограничение; это проверяет `scripts/production-foundation-contract.test.mjs`.
Поиск из [журнала backend](backend-logs.md) работает как прежде, но видит только хранимые файлы.

Применение на работающем сервере — отдельный шаг с подтверждением владельца. Docker закрепляет
параметры журнала за контейнером при его создании, а `log-opts` не перечитываются по
`systemctl reload docker`. Поэтому нужны перезапуск Docker и пересоздание контейнеров:

1. Сохранить текущий `/etc/docker/daemon.json`, подготовить рядом новый из
   `infra/production/host/docker-daemon.json` и проверить его:
   `sudo dockerd --validate --config-file <подготовленный файл>`. Затем атомарно заменить им
   `/etc/docker/daemon.json` с правами `644`.
2. В спокойное окно выполнить `sudo systemctl restart docker`. Сайт и вход недоступны, пока
   контейнеры останавливаются со своим `stop_grace_period` и поднимаются снова по
   `restart: unless-stopped`. Работающие контейнеры после этого сохраняют прежние параметры.
   Сразу после перезапуска выполнить
   [проверку контейнеров Telegram](https://github.com/sachkov-inside/inside-telegram/blob/main/docs/operations/production.md#проверка-после-перезапуска-docker-или-сервера):
   01.10.2026 relay бота после такого перезапуска не поднялся, и бот остался без связи с Telegram
   ([inside-telegram#126](https://github.com/sachkov-inside/inside-telegram/issues/126)).
3. Пересоздать долгоживущие контейнеры foundation, по одному:

   ```bash
   for stack in database:postgres logto:logto; do
     sudo docker compose \
       --env-file /etc/inside/foundation/compose.env \
       --file "/opt/inside/foundation/infra/production/${stack%%:*}/compose.yaml" \
       up --detach --wait --no-deps --force-recreate "${stack##*:}"
   done
   ```

   Процессы Platform получат ограничение при следующей выкладке: новый выпуск пересоздаёт их.
   Брокер выкладку переживает, поэтому его пересоздают командой из
   [изменения настройки без нового выпуска](production-release.md#изменение-настройки-без-нового-выпуска)
   со службой `rabbitmq` вместо `api billing-worker`. Контейнеры Telegram пересоздаются по
   правилам своего репозитория.
4. Проверить, что у каждого работающего контейнера ротация задана:

   ```bash
   sudo docker ps --quiet \
     | xargs sudo docker inspect --format '{{.Name}} {{json .HostConfig.LogConfig}}'
   ```

   В каждой строке ожидаются `"max-size":"20m"` и `"max-file":"5"`. Контейнер без них ещё не
   пересоздан.

## Предел журнала systemd

Без настройки journald хранит до 10% диска, но не больше 4 ГБ, на том же диске, что и база.
`journald-size.conf` ограничивает журнал 500 МБ (`SystemMaxUse=500M`); старые записи удаляются
первыми. На production предел поставлен вручную 12.11.2026 при очистке диска, тем же файлом.

На работающем сервере без повторной подготовки:

```bash
sudo install -d -m 755 /etc/systemd/journald.conf.d
sudo install -m 644 infra/production/host/journald-size.conf /etc/systemd/journald.conf.d/inside-size.conf
sudo systemctl restart systemd-journald.service
systemd-analyze cat-config systemd/journald.conf | grep '^SystemMaxUse='
journalctl --disk-usage
```

Перезапуск journald не останавливает приложения и контейнеры: журналы контейнеров пишет Docker в
свои файлы.

## Очистка старых application images

`infra/production/host/inside-image-cleanup.py` управляет только immutable references образов
`ghcr.io/sachkov-inside/platform-backend`, `platform-web` и `inside-telegram`.
По умолчанию команда печатает план без удаления; `--apply` удаляет выбранные references через
`docker image rm` без `--force`. Общие `system prune`, очистка контейнеров, volumes, файлов
выпусков, env и журналов выкладки в эту процедуру не входят. Ротация журналов контейнеров
настраивается отдельно, как описано выше.

Сохраняются образы всех контейнеров, включая остановленные; `current`, `previous` и
`rolledBackFrom` из состояния обоих приложений; связанный с ними `rollback.targetVersion`;
минимум три последних образа каждого repository и все образы моложе семи дней. Возраст считается
от Docker `Created`, а не от времени скачивания. Образ с обычным тегом либо ссылкой другого
repository исключается из очистки. Digest references, которые containerd повторяет в `RepoTags`,
обычным тегом не считаются. Размеры кандидатов логические: общие слои означают, что сумма не равна
реально освобождённому месту. Команда печатает свободное место до и после запуска.

Очистка держит обе блокировки `operation.lock` от чтения состояния до завершения удаления.
Занятая блокировка означает безопасный пропуск. Отсутствующие или некорректные state/operation,
несовпадение версии, незавершённая или неуспешная операция, неизвестная связь rollback либо
отсутствие защищённого образа останавливают очистку с ненулевым кодом. Перед каждым удалением
повторно проверяются контейнеры. Не обходите отказ через ручной глобальный prune: сначала
восстановите согласованное состояние штатной процедурой выкладки.

На работающем сервере установите комплект из принятой версии репозитория:

```bash
sudo bash infra/production/host/install-image-cleanup.sh
sudo /usr/bin/python3 -B /usr/local/libexec/inside/inside-image-cleanup.py
```

Установщик не запускает очистку и не включает timer. После проверок и ревью по [правилам сдачи](../agents/ship.md) проверьте план, затем выполните первый запуск и включите timer:

```bash
sudo systemctl start inside-image-cleanup.service
sudo systemctl enable --now inside-image-cleanup.timer
sudo journalctl -u inside-image-cleanup.service --no-pager
sudo systemctl list-timers inside-image-cleanup.timer
df -h /
```

На production timer включён 12.11.2026: первый запуск удалил 77 образов и освободил 25,7 ГБ.

Перезапуск приложения, Docker и сервера не нужен; планового перерыва в работе нет. Timer запускает
очистку ежедневно в 04:30–05:00 UTC; `Persistent=true` восполняет пропущенный запуск. Неактивные
операции не блокируют рабочие приложения, но на время очистки gateway отклонит новую выкладку:
повторите её после освобождения блокировок. Таймаут сервиса — 15 минут.

Остановить автоматическую очистку можно командой
`sudo systemctl disable --now inside-image-cleanup.timer`; уже работающий service останавливается
отдельно: `sudo systemctl stop inside-image-cleanup.service`. Ранее удалённые образы это не
восстановит. При необходимости исторический образ повторно скачивается из GHCR по digest;
защищённые текущие и recovery-образы должны оставаться локально. Очистка не изменяет допустимое
окно или совместимость отката.

## Docker Compose

Ubuntu supplies Docker Engine, Buildx and a fallback `docker-compose-v2` package. The project
installer [install-docker-compose.sh](../../infra/production/host/install-docker-compose.sh) owns
the active official Compose 5.7.1 plugin on Linux. CI uses the same installer. Its two architecture
checksums are fixed before executing the download. The package-managed plugin is preserved.
The [compatibility report](../research/2026-11-13-stack-update/compose-toolchain.md) explains why
the bundled CI version cannot parse the runtime inspection contract.

On an existing host, hold the production lock and both deployment operation locks. Record the
current plugin path, version and checksum, and save any previous file at the destination root-only.
Run only the installer from the checked source, without repeating provisioning:

```bash
sudo bash infra/production/host/install-docker-compose.sh /usr/local/lib/docker/cli-plugins
docker compose version
docker info --format '{{json .ClientInfo.Plugins}}'
```

Require the active Compose version to match 5.7.1 and the selected path to be the installed file.
Check current Compose models and container identities before any service operation. Installing
the plugin does not restart Docker or containers. To return, restore the saved destination file,
or remove only the new override when it did not previously exist, then verify the packaged plugin
is selected. Do not overwrite `/usr/libexec/docker/cli-plugins/docker-compose` or change credentials.

## Отдельное обновление Caddy baseline

Для изменения протоколов на уже работающем сервере не запускайте provisioning повторно.
Сверьте `/etc/caddy/Caddyfile` с `infra/production/host/Caddyfile`, сохраните текущий файл
и подготовьте новый рядом с ним. Импорт `/srv/inside/runtime/caddy/*.caddy` и существующие
маршруты остаются на месте. Перед заменой выполните `caddy adapt --adapter caddyfile`
и `caddy validate --adapter caddyfile` с `--config`, указывающим на подготовленный файл.
Убедитесь, что у публичного listener `:443` протоколы `h1`, `h2` и `h3`, а версия
Caddy соответствует проверенному официальному пакету из `install-caddy.sh`.

После разрешённой атомарной замены `/etc/caddy/Caddyfile` выполните
`caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile`. Проверьте фактическую
конфигурацию через локальный admin API, валидный TLS и HTTP 200 для главной страницы,
Logto discovery, страницы Telegram-входа и её скрипта. Ответы по HTTP/2 должны объявлять h3
в `Alt-Svc`. Повторите принудительный HTTP/3-запрос с доступным QUIC, включая первый
запрос после reload: фактический протокол должен быть H3, статус и тело — корректными.
В сети с заблокированным QUIC отдельно проверьте клиент с разрешённым fallback:
он должен успешно ответить по HTTP/2. Таймаут клиента в режиме только H3 в такой
сети не заменяет проверку автоматического переключения.
Если reload или проверка маршрутов не прошли, верните сохранённый baseline и повторите
reload. Не перезапускайте Logto, Platform или PostgreSQL ради этого изменения.

При аварийном возврате к `h1 h2` у браузера может остаться `Alt-Svc` на 30 дней.
Проверьте переход на TCP на сети владельца: скорость переключения зависит от клиента
и сети, а закрытие UDP listener не гарантирует быстрого отказа через VPN.
Не выдавайте лабораторный fallback за доказательство работы Safari на его iPhone.

## Обновление пакета Caddy на работающем сервере

В #399 Ubuntu Caddy `2.6.2-14` заменена официальной `2.11.4`. Старый пакет сочетал
старую Caddy с новой quic-go без согласованного закрытия listener после reload.
Первичный разбор — [#397](https://github.com/sachkov-inside/platform/issues/397),
проверку установленной версии описывает [отчёт #399](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/research/issue-399-caddy-upgrade.md).
Итоговый публичный baseline — `h1 h2 h3`: после проверки исправленной сборки
владелец выбрал доступность HTTP/3 на обоих доменах с сохранением TCP-протоколов.
Проверенный VPN-маршрут не устанавливает QUIC-соединение, но H2 fallback работает.

`install-caddy.sh` проверяет SHA-256 и metadata официального `.deb`, устанавливает его
с сохранением изменённого Caddyfile и фиксирует версию в
`/etc/apt/preferences.d/inside-caddy`. Системные обновления не должны незаметно заменить
проверенную сборку дистрибутивным backport. Сам скрипт не управляет приёмкой, блокировкой
или откатом; это часть отдельной разрешённой операции на действующем сервере.
Обновление версии требует изменения version/checksum в скрипте и повторной проверки ниже.

Предпочтение владельца — актуальные стабильные официальные версии и стандартизованные
протоколы. Для Caddy это проверяемое обновление закреплённого пакета; поддержка HTTP/2
и HTTP/1.1 сохраняет доступность в сетях, где HTTP/3 недоступен.

Порядок отдельного обновления:

1. Получить разрешение владельца и эксклюзивный `flock` на
   `/var/lib/inside/deployments/operation.lock` на всё время изменения и проверки.
   Не повторять полный provisioning ради обновления Caddy.
2. Сохранить текущие Caddyfile, пакет для отката, существующий apt pin и сведения о
   systemd unit/drop-ins. Проверить здоровье действующих маршрутов. Бэкапы с данными
   сервера остаются в root-only каталоге, не попадают в Git.
3. Загрузить пакет по URL из скрипта и проверить его SHA-256 до запуска бинарного файла.
   Извлечь кандидат через `dpkg-deb -x`, проверить конфигурацию от имени `caddy` и наличие
   используемых модулей. Сравнить маршруты старого и нового `caddy adapt`: автоматически
   созданные идентификаторы `group` могут переименовываться, но связи между группами,
   правила, upstream и протоколы должны сохраниться.
4. Выполнить `bash infra/production/host/install-caddy.sh`. Установка пакета может
   перезапустить только Caddy. Проверить пакет, фактически работающий бинарный файл,
   systemd service, неизменность Caddyfile и маршрутов admin API.
5. Повторить проверки главной, discovery, Telegram-страницы и скрипта, затем минимум
   два reload. Проверять первый запрос после каждого reload и фактический протокол,
   статус и тело ответа. Перед возвратом H3 использовать изолированный QUIC-сценарий
   и ограниченный публичный опыт; HTTP 200 по H2 не считается доказательством H3.
6. При неуспехе установки или здоровья восстановить прежний pin (или удалить только
   созданный этой операцией), Caddyfile и сохранённый пакет через
   `apt-get install --yes --allow-downgrades -o Dpkg::Options::=--force-confold <backup.deb>`.
   Перезапустить Caddy и проверить маршруты. При серверном дефекте H3 или неработающем автоматическом fallback
   можно вернуть baseline `h1 h2` и выполнить reload, сохранив исправленный пакет.
   Изолированный QUIC timeout в отдельной сети при успешном H2 fallback не требует
   отключать HTTP/3 для остальных клиентов.

В #399 пакет и конфигурация для отката сохранены в
`/var/lib/inside/deployments/caddy-399-backup`. Откат реально выполнился при первой
слишком строгой проверке автоматических имён `group`; после уточнения сравнения
новая сборка установлена и принята. Logto, Platform и PostgreSQL не перезапускались.

## Порядок применения в #244

После owner-approved clean OS reinstall:

1. Доставить на VPS проверенный checkout, содержащий merged #239, и прочитать diff скрипта.
2. Запустить `sudo infra/production/host/provision-host.sh`.
3. Создать отдельный Ed25519 key для GitHub Environment, доставить только public key по уже
   подтверждённому административному каналу и установить его:

   ```bash
   sudo /usr/local/libexec/inside/configure-deploy-key /root/inside-deploy.pub
   sudo -u inside-deploy ssh-keygen -l -f /home/inside-deploy/.ssh/authorized_keys
   ```

   `authorized_keys` содержит `restrict` и forced command. Ключ не даёт shell, forwarding, PTY или
   прямой Docker/sudo interface. Private key, точная host key строка и hostname переходят только в
   secrets `PRODUCTION_SSH_PRIVATE_KEY`, `PRODUCTION_SSH_HOST_KEYS` и `PRODUCTION_SSH_HOST` будущего
   GitHub Environment `Production`.

4. Скопировать application env templates, кроме генерируемого release identity, и заменить все
   placeholders реальными значениями:

   ```bash
   for template in config/compose/production/*.env.example; do
     [[ "$(basename "$template")" == runtime.env.example ]] && continue
     target="/etc/inside/runtime/$(basename "${template%.example}")"
     sudo install -m 600 -o root -g root "$template" "$target"
   done
   ```

5. Скопировать foundation env templates и заменить все placeholders реальными значениями:

   ```bash
   for template in config/production/foundation/*.env.example; do
     target="/etc/inside/foundation/$(basename "${template%.example}")"
     sudo install -m 600 -o root -g root "$template" "$target"
   done
   ```

   `compose.env` — единый источник имён Compose projects, shared database network, loopback port и
   активного PostgreSQL volume. Остальные `.env` файлы передаются только внутрь контейнеров.

6. Подготовить host/offline age recipients и доставить secrets по
   [инструкции](../../infra/production/secrets/README.md). Файлы `postgres.env`,
   `logto-database.env` и `pgbackrest.env` должны быть заполнены только через защищённый канал.
7. До запуска контейнеров проверить Compose templates без вывода раскрытой конфигурации:

   ```bash
   sudo docker compose \
     --env-file /etc/inside/foundation/compose.env \
     --file /opt/inside/foundation/infra/production/database/compose.yaml \
     config --quiet
   sudo docker compose \
     --env-file /etc/inside/foundation/compose.env \
     --file /opt/inside/foundation/infra/production/logto/compose.yaml \
     config --quiet
   ```

8. Создать отдельный backup bucket/service account и запустить database stack:

   ```bash
   sudo docker compose \
     --env-file /etc/inside/foundation/compose.env \
     --file /opt/inside/foundation/infra/production/database/compose.yaml \
     up --detach --build --wait postgres
   sudo docker compose \
     --env-file /etc/inside/foundation/compose.env \
     --file /opt/inside/foundation/infra/production/database/compose.yaml \
     --profile operations run --rm pgbackrest \
     --stanza=production stanza-create
   sudo docker compose \
     --env-file /etc/inside/foundation/compose.env \
     --file /opt/inside/foundation/infra/production/database/compose.yaml \
     --profile operations run --rm pgbackrest \
     --stanza=production check
   ```

9. После успешной database check запустить отдельный Logto stack:

   ```bash
   sudo docker compose \
     --env-file /etc/inside/foundation/compose.env \
     --file /opt/inside/foundation/infra/production/logto/compose.yaml \
     up --detach --build --wait
   ```

   Logto опубликован только на `127.0.0.1:3301`. Публичный `auth.sachkov.dev`, TLS и отсутствие
   Logto Console проверяются в #244 после настройки DNS/Caddy.

10. Выполнить первый full backup и только после успешных `stanza-create`, `check` и backup включить
   расписание:

   ```bash
   sudo systemctl start inside-pgbackrest-backup@full.service
   sudo systemctl enable --now \
     inside-pgbackrest-full.timer \
     inside-pgbackrest-diff.timer \
     inside-pgbackrest-incr.timer
   systemctl list-timers 'inside-pgbackrest-*'
   ```

Расписание хранится в UTC: full — каждое воскресенье, differential — в остальные дни,
incremental — каждые шесть часов. WAL архивируется непрерывно. Retention parameter задаёт четыре
full, но source #1627 отключает автоматический expire в config и backup helper для сохранения
истории. Это не удаляет отдельные expire jobs или provider lifecycle. Переход #1627 применён
21.10.2026: расписание создаёт backups в repo2, WAL продолжает поступать в repo1 и repo2,
старая история сохранена. Фактические receipts, ограничения и порядок будущих изменений описаны
в [переходе repository](pgbackrest-repository-transition.md). После первоначальной проверки
#243 может доставить application release, а #244 выполнить первый cutover.

PostgreSQL service использует `init: true`: Docker init собирает завершившиеся фоновые процессы
асинхронного pgBackRest. Если PostgreSQL сам работает PID 1, ошибка такого процесса может попасть
в его обработчик `untracked child process` и вызвать повторное восстановление базы. Это правило
проверяет `scripts/production-foundation-contract.test.mjs`.

При обновлении существующей foundation остановите Logto и application traffic, доставьте новую
версию database Compose и выполните `up --detach --no-build --force-recreate --wait postgres` с теми
же foundation env и database volume. Проверьте `HostConfig.Init=true` у нового контейнера и
`pgbackrest --stanza=production check`, затем верните Logto и application traffic. Volume не
удаляйте; одного `restart` недостаточно для изменения init-настройки контейнера.

## Обновление Logto

Новая версия или ревизия форка Logto меняет `infra/identity/logto/*` и тег образа в
`infra/production/logto/compose.yaml`. Обновление занимает около двух минут простоя входа: от
пересоздания контейнера Logto до его healthcheck. Сайт и учебный MCP остаются доступны, но новый
вход и обновление токенов в это время не проходят.

1. Соберите образ вне сервера. У VPS 4 ГБ памяти без swap, а сборка выполняет typecheck upstream и
   собирает Experience. Рядом с работающими процессами Platform это грозит OOM. Сборка на рабочей
   машине с той же Dockerfile даёт тот же образ:

   ```bash
   tag=inside/logto-production:<version>-<fork-revision>
   docker buildx build --platform linux/amd64 -t "$tag" --load infra/identity/logto
   docker save "$tag" | gzip | ssh root@147.45.166.174 'gunzip | docker load'
   ```

2. Доставьте файлы foundation из проверенного commit `main`: каталоги `infra/identity/logto`,
   `infra/production/logto` и `infra/production/database` в `/opt/inside/foundation/infra/`.
   При доставке database исключите действующий `pgbackrest.conf`: после #1627 он содержит
   принятую multi-repository конфигурацию, а tracked файл является исходным repo1 template.
   Не перезаписывайте live-файл этим шаблоном. Его изменения доставляются отдельным проверенным
   diff по [порядку перехода repository](pgbackrest-repository-transition.md).
3. Сделайте свежий backup: `systemctl start inside-pgbackrest-backup@incr.service`. Alteration
   меняет схему базы `logto`, и путь назад без backup требует `node packages/cli/bin/logto.js db alt rollback`.
4. Примените стек без сборки на сервере:

   ```bash
   sudo docker compose \
     --env-file /etc/inside/foundation/compose.env \
     --file /opt/inside/foundation/infra/production/logto/compose.yaml \
     up --detach --no-build --wait
   ```

   Сервис `logto-migrations` выполняет seed и `alteration deploy` закреплённой версии, затем
   Compose пересоздаёт `logto`. Прежний образ остаётся на сервере для отката.
5. Проверьте discovery `https://auth.sachkov.dev/oidc/.well-known/openid-configuration`: issuer
   `https://auth.sachkov.dev/oidc`. Затем войдите на `https://sachkov.dev`. Учебный доступ
   после обновления настраивает и проверяет
   [learner access](learning-practice-review.md#universal-learner-access-938).

## Права подключения Logto

Logto использует не только `logto_owner`, но и созданные seed роли
`logto_tenant_logto_default` и `logto_tenant_logto_admin`. Обе входят в группу
`logto_tenant_logto`. После отзыва `CONNECT` у `PUBLIC` недостаточно оставить
право одному владельцу базы: процесс Logto продолжит работать, но JWKS,
discovery и вход начнут возвращать HTTP 500. Такой отказ исправлен в
[Platform #355](https://github.com/sachkov-inside/platform/issues/355).

После seed и каждого изменения прав подключения выполните read-only проверку
из проверенного checkout:

```bash
sudo docker exec -i inside-production-database-postgres-1 \
  psql -U postgres -d postgres \
  < infra/production/database/verify-logto-database-access.sql
```

Проверка требует доступ владельца и обеих рабочих ролей к `logto`, а также
отсутствие доступа у `platform` и, если она создана, `telegram_owner`. Она ничего
не исправляет. Имена соответствуют production foundation из этого runbook.
Новая foundation до изоляции баз имеет default PostgreSQL grants и эту проверку
не проходит: изоляция и разрешения рабочих ролей проверяются вместе.

Если причина отказа — потерянный `CONNECT` у рабочих ролей, сначала проверьте
состав существующей группы, сделайте свежий backup и в разрешённое окно верните
только её право на собственную базу:

```sql
GRANT CONNECT ON DATABASE logto TO logto_tenant_logto;
```

Не возвращайте `CONNECT` для `PUBLIC` и не выдавайте рабочим ролям superuser.
Затем повторите SQL-проверку и проверьте HTTP 200 с корректным содержимым у
JWKS/discovery, состояние Logto и настоящий вход. Для regression proof на
изолированной восстановленной копии отзовите group grant: проверка должна
отказать; верните grant — должна пройти. Production для отрицательного теста
не используется.

## Восстановление базы

Restore — ручная аварийная операция, а не CI job. Сначала переведите application в maintenance
через механизм #243 и остановите Logto и PostgreSQL:

```bash
sudo docker compose \
  --env-file /etc/inside/foundation/compose.env \
  --file /opt/inside/foundation/infra/production/logto/compose.yaml \
  down
sudo docker compose \
  --env-file /etc/inside/foundation/compose.env \
  --file /opt/inside/foundation/infra/production/database/compose.yaml \
  stop postgres
sudo grep '^FOUNDATION_POSTGRES_VOLUME=' /etc/inside/foundation/compose.env
```

Последняя команда фиксирует имя повреждённого volume в incident notes; не удаляйте его. Создайте
новое уникальное имя с обязательным recovery prefix и переключите на него `compose.env`:

```bash
recovery_volume="inside-production-postgres-data-recovery-$(date -u +%Y%m%d%H%M%S)"
sudo sed -i \
  "s/^FOUNDATION_POSTGRES_VOLUME=.*/FOUNDATION_POSTGRES_VOLUME=$recovery_volume/" \
  /etc/inside/foundation/compose.env
sudo docker volume create "$recovery_volume"
```

Теперь restore service подключает только новый volume. Его entrypoint откажется работать, если
имя не начинается с `inside-production-postgres-data-recovery-`. Выберите target по pgBackRest
metadata и выполните restore, например до указанного времени:

```bash
sudo docker compose \
  --env-file /etc/inside/foundation/compose.env \
  --file /opt/inside/foundation/infra/production/database/compose.yaml \
  --profile operations run --rm restore \
  --stanza=production \
  --repo=1 \
  --type=time \
  --target='YYYY-MM-DD HH:MM:SS.US+00' \
  --target-action=promote \
  restore
```

Запустите PostgreSQL с тем же `compose.env`, проверьте repository и сделайте новый full backup:

```bash
sudo docker compose \
  --env-file /etc/inside/foundation/compose.env \
  --file /opt/inside/foundation/infra/production/database/compose.yaml \
  up --detach --force-recreate --wait postgres
sudo docker compose \
  --env-file /etc/inside/foundation/compose.env \
  --file /opt/inside/foundation/infra/production/database/compose.yaml \
  --profile operations run --rm pgbackrest \
  --stanza=production check
sudo systemctl start inside-pgbackrest-backup@full.service
sudo docker compose \
  --env-file /etc/inside/foundation/compose.env \
  --file /opt/inside/foundation/infra/production/logto/compose.yaml \
  up --detach --wait
```

`--force-recreate` обязателен: старый stopped container всё ещё подключён к повреждённому volume и
не должен быть запущен повторно. До возврата application traffic отдельно проверьте обе базы
(`inside` и `logto`) и WAL archiving. Старый volume остаётся отдельным и удаляется только по
последующему owner decision. Credentialed recovery proof проводится на реальной подготовленной
инфраструктуре в #244, а не на каждом pull request.

## Восстановление после потери VPS

Если потерян весь хост, repository pgBackRest в bucket остаётся источником данных. Порядок такой:

1. Переустановить VPS и после явного owner GO выполнить provisioning из проверенного checkout.
2. Offline age identity расшифровать сохранённые SOPS secrets. Создать identity нового хоста,
   добавить его recipient и заново зашифровать те же значения для host + offline recipients.
3. Установить расшифрованные env в `/etc/inside/foundation` с owner `root:root` и mode `0600`.
   Пароли нельзя генерировать заново до restore: восстановленный PostgreSQL содержит старые роли.
4. В `compose.env` сразу указать новое имя вида
   `inside-production-postgres-data-recovery-<UTC timestamp>` и создать этот Docker volume.
5. Не запускать обычный первичный путь `postgres` + `stanza-create`: stanza уже существует в
   backup repository. Сначала выполнить `restore` в новый recovery volume командой из раздела выше.
6. Запустить PostgreSQL с `--force-recreate --wait`, выполнить `pgbackrest check` и проверить базы
   `inside` и `logto`, роли и WAL archiving.
7. Запустить Logto, затем application release через #243 и только после health proof вернуть
   traffic.
8. Выполнить новый full backup. Повреждённый/старый volume и старые credentials удалять только по
   отдельному owner decision.

Этот сценарий использует тот же bucket, stanza `production`, Compose network и recovery guard, что
и обычный restore; отличие только в том, что Docker host и host age identity создаются заново.
