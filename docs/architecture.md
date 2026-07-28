# Целевая архитектура

## Решение и границы

Горячий путь до маршрутизации не вызывает LLM и имеет бюджет p95 ≤ 500 мс. Он нормализует вход, удаляет PII, оценивает тему/риск и либо немедленно направляет тикет оператору, либо ставит разрешённую задачу генерации в очередь. Ответ пользователю создаётся асинхронно. Источник истины — ticketing system; каждый автоматический шаг получает idempotency key и сохраняется в неизменяемый audit trail.

```mermaid
flowchart LR
    A["Chat / email / web / app"] --> B["API gateway + channel adapters"]
    B --> C["Normalize, validate, redact PII"]
    C --> D["Fast classifier + risk policy"]
    D -->|"high risk / low confidence"| H["Operator queue"]
    D -->|"eligible"| Q["Kafka: response jobs"]
    D --> E[("Ticket DB")]
    D --> U[("Immutable audit log")]
    Q --> R["Hybrid retrieval"]
    R --> K[("Versioned KB + vector index")]
    R --> G["LLM gateway"]
    G --> S["Safety + grounding checks"]
    S -->|"pass + policy allows"| T["Send / auto-close"]
    S -->|"fail / timeout"| H
    H --> T
    G -.->|"budget / outage"| F["Approved template or operator"]
    F --> T
    T --> E
    T --> U
```

## Поток данных

1. Адаптер присваивает `ticket_id`, приводит канал к общей схеме и сохраняет оригинал в региональном зашифрованном хранилище с ограниченным доступом.
2. Синхронный preprocessor валидирует поля, дедуплицирует повторную доставку, маскирует PII и вычисляет признаки. Risk rules исполняются до любого внешнего вызова.
3. Быстрая внутренняя модель возвращает intent, confidence и очередь. Policy engine учитывает категорию, confidence, статус инцидента, канал и kill switch. Результат виден оператору и попадает в аудит.
4. Только eligible-тикет ставится в партиционированную очередь. Worker делает hybrid retrieval по опубликованной версии KB, затем через gateway вызывает LLM с redacted context, лимитом токенов, timeout и allowlist модели.
5. Post-check проверяет ссылки на KB, запрещённые обещания, утечки PII и соответствие intent. Автоответ разрешён только узкой allowlist-категории; иначе это черновик для оператора.
6. Отправка идемпотентна. Feedback (правка оператора, reopen, CSAT, фактический resolution) связывается с версиями model/prompt/KB/policy.

## Компоненты и хранилища

| Компонент | Назначение | Масштабирование / отказ |
|---|---|---|
| Adapters + gateway | единый контракт, auth, rate limit | stateless, multi-AZ |
| Fast triage service | PII, intent, risk, route | CPU replicas; локальный model artifact |
| Kafka/аналог | развязка и поглощение пиков | partitions по tenant/ticket; DLQ |
| Generation workers | retrieval, prompt, post-check | autoscale по lag; отдельный concurrency limit |
| LLM gateway | budgets, retries, provider isolation | circuit breaker; один retry с jitter |
| Ticket DB | статус и workflow | транзакции, outbox, backups |
| KB/index | утверждённые знания и embeddings | version pinning; last-known-good snapshot |
| Audit store | доказательство решения | append-only/WORM, retention и RBAC |

## Нагрузка и деградация

Среднее — 2,3 тикета/с, всплеск 10–20 тыс. за 10 минут — 17–33 тикета/с. Проектный запас hot path — 100 тикетов/с; генераторы масштабируются отдельно, а backpressure ограничивает LLM concurrency и суточный бюджет. При отставании очереди приоритет получают SLA/risk, типовые тикеты получают подтверждение приёма. При сбое LLM: классификация и маршрутизация продолжаются; разрешённый интент получает утверждённый шаблон, остальные — оператору. При сбое модели — правила и manual triage; при сбое KB — last-known-good, но без генеративного auto-close.

## Human-in-the-loop

Всегда вручную: disputed payments/refunds, account compromise, legal/threat/self-harm, жалобы на безопасность, запросы субъектов данных и любой policy mismatch. Оператор видит redacted original, top evidence, confidence, причины риска и версии артефактов; может исправить intent/ответ. Эти правки — сигнал для анализа, но не автоматически истинная обучающая метка.

