# Production Workshop v1 case-first foundation

Статус: **superseded** для product/application delivery документом
[Workshop Tracks and Laboratories](./workshop-tracks.md). Successor снят с плана 16.09.2026, а
Мастерская отменена [ADR 0033](https://github.com/sachkov-inside/platform/blob/0d60a4da243edd8ba19b92f99394e58586d0b7d9/docs/adr/0033-product-tariff-payment-model.md).

Код, contracts и оценщик удалены в [#1063](https://github.com/sachkov-inside/platform/issues/1063).
Описание foundations ниже относится к состоянию до удаления.

Дата изменения статуса: 2026-10-07.

Successor Workshop contract также отложен относительно текущего этапа Materials/Series;
[current MVP brief](../product/platform-mvp-brief.md) определяет сегодняшний delivery scope.

## Почему документ заменён

Первоначальная specification задавала один `Partner Webhooks` Case как весь первый Workshop
journey: отдельный beta grant, managed GitHub Assignment, локальный Go evaluator, exact source
archive и terminal `Passed`/`Needs work`.

Владелец подтвердил другую первую продуктовую границу в
[Workspace #108](https://github.com/sachkov-inside/workspace/issues/108): Workshop входит в
активную подписку, состоит из тематических Tracks и соединяет Materials, Laboratories и Production
Cases. Первый Track посвящён Kafka, а evaluation выбирается только после готового CaseSpec.

Поэтому этот файл больше не является authority для новых product, schema, API или UI решений.
История исходного контракта сохранена в Git и в
[Platform #258](https://github.com/sachkov-inside/platform/issues/258).

## Сохранённые foundations

Завершённые результаты могут быть переиспользованы после проверки против новой specification:

- [#263](https://github.com/sachkov-inside/platform/issues/263) — Workshop Module foundation,
  bounded WorkshopEntitlement и protected Case Materials;
- [#265](https://github.com/sachkov-inside/platform/issues/265) — versioned contracts и Go
  evaluator foundation;
- [#261](https://github.com/sachkov-inside/platform/issues/261) — C#/.NET и Python
  `Partner Webhooks` assets как historical content specimen.

Открытые delivery tickets прежнего vertical slice закрыты как `not planned`. Это не откатывает
смёрженный код и не объявляет его текущим Kafka solution.

## Authority сохранённого Workshop направления

- Historical shared product contract, now preserved in Platform:
  [`production-workshop-v1.md`](https://github.com/sachkov-inside/platform/blob/6d7396ec6ff17446d2c73c936eb6b8117dd89d60/docs/history/workspace/specifications/production-workshop-v1.md).
- Platform application contract: [`workshop-tracks.md`](./workshop-tracks.md).
- Delivery graph и evaluation decision: задачи удалены 16.09.2026 вместе со снятием Workshop с плана.
