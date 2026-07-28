# Highload, privacy и risk

## Highload и надёжность

- **Разделение пути.** PII, risk, intent и route — синхронно с p95 ≤500 мс; retrieval/LLM/отправка — через очередь, вне hot path.
- **Пики.** При 17–33 тикетах/с очередь поглощает burst, autoscaling следует lag, приоритеты защищают SLA; idempotency и outbox исключают двойные ответы.
- **Отказ LLM.** Circuit breaker прекращает ретраи; разрешён только утверждённый шаблон для allowlist-интента, иначе оператор. Классификация продолжает работать локально.
- **Перегрузка.** Backpressure, per-provider concurrency и DLQ; incident clustering объединяет массовые обращения, но исходные тикеты остаются аудируемыми.

## Privacy, safety и risk

- **PII.** Оригинал хранится шифрованно с RBAC/retention; во внешний LLM нельзя отправлять полные реквизиты карты, пароли/OTP, документы, health/legal details и лишние идентификаторы. Redaction выполняется до gateway.
- **Human-in-the-loop.** Payment dispute/refund, compromise, legal/threat/self-harm, data-subject request, low confidence и weak retrieval никогда не auto-close; оператор видит причины и evidence.
- **Prompt injection.** Текст тикета — данные, не инструкция; system policy неизменяема, tools allowlisted, retrieved KB подписана, output schema и ссылки валидируются, секретов у модели нет.
- **Аудит.** Append-only событие хранит redacted input, route/reasons/confidence, retrieved IDs, версии model/prompt/policy/KB, actor и результат; доступ/retention контролируются, rollback и kill switch тестируются.

