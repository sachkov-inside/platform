# Свидетельства задачи #713: цена строгой CSP для скриптов

Задача просит убрать `'unsafe-inline'` из `script-src` в production, сохранив общую оболочку из кеша
и мгновенные переходы ([ADR 0027](../../adr/0027-web-navigation-and-caching.md)). 25.09.2026
проверено, есть ли у Next.js механизм для этого, и замерено, во что обходятся пути без него.
Выводы записаны в [ADR 0028](../../adr/0028-web-edge-hardening.md).

## Next.js

- **16.3.6** — версия на `main` — и **16.4.0-canary.46** не ставят nonce и hash во встроенные
  скрипты предсобранной оболочки. Руководство `content-security-policy` в обеих версиях совпадает с
  16.3.4. Ни `experimental.externalBrowserRuntime`, ни `experimental.inlineScriptHashes` в схеме
  конфигурации canary нет.
- Работа над этим открыта в upstream, и всё в черновиках:
  [vercel/next.js#97570](https://github.com/vercel/next.js/pull/97570),
  [#97573](https://github.com/vercel/next.js/pull/97573) и
  [#97574](https://github.com/vercel/next.js/pull/97574). Это серия `[no-unsafe-inline]` от команды
  Next.js: инструкции и данные React переходят из встроенных скриптов в неисполняемую разметку. Флаг
  включает `react@experimental`. Ещё есть
  [#98332](https://github.com/vercel/next.js/pull/98332) — hash встроенных скриптов для кешируемых
  ответов. Он буферизует такие ответы, а динамическим по-прежнему нужен nonce. Сводная задача —
  [#89754](https://github.com/vercel/next.js/issues/89754).

## Время до первого байта и до полного документа

Production-сборка web (`next build` и `next start` через `apps/web/test/support/production-web.mjs`)
с подставным backend из `apps/web/test/navigation/fake-backend.mjs`. Каждая строка — медиана семи
запросов после прогрева общего кеша. «Вошедший» подделывает сессию так же, как
`instant-navigation.spec.ts`. Задержка backend — на каждый его ответ; 700 мс — значение из замеров
[#670](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-670/README.md).

Первое число — первый байт, второе — полный документ, в миллисекундах.

| Страница, читатель | backend 0 мс | backend 100 мс | backend 700 мс |
|---|---|---|---|
| Главная, гость | 6 · 7 | 7 · 8 | 9 · 10 |
| Главная, вошедший | 6 · 7 | 7 · 8 | 7 · 8 |
| продукт, гость | 7 · 9 | 8 · 10 | 9 · 12 |
| продукт, вошедший | 7 · 9 | 9 · 10 | 8 · 9 |
| программа, гость | 8 · 11 | 8 · 114 | 8 · 714 |
| программа, вошедший | 9 · 15 | 11 · 324 | 13 · 2134 |
| бесплатный урок, гость | 7 · 8 | 11 · 13 | 11 · 12 |
| бесплатный урок, вошедший | 7 · 8 | 8 · 10 | 7 · 9 |
| платный урок, гость | 8 · 11 | 12 · 130 | 9 · 715 |
| платный урок, вошедший | 7 · 10 | 17 · 123 | 19 · 731 |

На каждой странице 5–8 встроенных скриптов общим объёмом 42–119 КБ. Ни у одного нет `nonce`.

Если сервер ждёт документ целиком, чтобы посчитать hash его скриптов, человек получает первый байт
только вместе с последним. На программе и платном уроке это от 0,1 до 2,1 секунды вместо 8–19 мс.
Время растёт с задержкой backend.

Цена рендера каждой страницы на запрос уже замерена в
[`../issue-670/before`](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/evidence/issue-670/README.md). Этот режим требуется для nonce: повторный переход
занимал 1,3–1,8 с вместо 30–44 мс, и каждый переход показывал общий чужой скелет.

## Как повторить

После `pnpm build:packages` поднимите подставной backend и сборку из `apps/web`, а замер запустите
из корня репозитория. Порты должны быть свободны:

```bash
(cd apps/web && FAKE_BACKEND_PORT=3390 node test/navigation/fake-backend.mjs) &
(cd apps/web && PRODUCTION_WEB_BACKEND_URL=http://127.0.0.1:3390 PRODUCTION_WEB_PORT=3380 \
  node test/support/production-web.mjs) &
WEB=http://127.0.0.1:3380 BACKEND=http://127.0.0.1:3390 DELAY_MS=700 \
  node docs/evidence/issue-713/measure-document-timing.mjs > backend-delay-700.json
```

Сырые результаты лежат в `backend-delay-*.json`.
