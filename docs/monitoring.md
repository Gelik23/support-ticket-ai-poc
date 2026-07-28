# Мониторинг

Цель наблюдения — доказать не «модель отвечает», а то, что безопасно сокращаются трудозатраты и время ответа без ухудшения опыта.

## Метрики

| Слой | Метрики |
|---|---|
| Технический | входной RPS, p50/p95/p99 hot-path, 5xx/timeouts, consumer lag и oldest-message age, DLQ, saturation, availability, duplicate send |
| ML/data | доли intent/risk/language/channel, confidence/entropy, OOD rate, PSI/JS divergence, calibrated error на delayed labels, retrieval Recall@5, no-hit rate |
| LLM/safety | request/error/timeout, input/output tokens, groundedness sample, blocked outputs, PII leakage, prompt-injection flags, fallback rate |
| Продукт | SLA first response ≤15 мин, automation/containment, operator handle time, CSAT (baseline 4,2), reopen (9%), wrong-route transfer, complaint/escalation |
| Экономика | ₽/тикет и ₽/успешно resolved, дневной spend, avoided minutes/capacity, benefit after reopen/rework |

Все разрезы доступны по model/prompt/policy/KB version, intent, channel, language и incident state. Кардинальные user/ticket ids не кладутся в labels метрик.

## Стартовые алерты

- hot-path p95 > 500 мс 10 минут или error rate >1% 5 минут;
- oldest generation job >10 минут обычно / >2 минут для SLA-priority, либо DLQ >0;
- high-risk auto-close >0 — paging и автоматический kill switch;
- LLM fallback >10% 15 минут, daily spend >80% бюджета или ₽/resolved >2× недельной медианы;
- intent share / no-hit / OOD меняется >3σ против сопоставимого часа за 4 недели;
- reopen +2 п.п. или CSAT −0,15 у canary против control с достаточной выборкой — остановка расширения.

Пороги после 2–4 недель baseline пересматриваются; низкообъёмные safety события не ждут статистической значимости.

## Drift или деградация модели

Различаем три сигнала. Если входные распределения меняются, но качество на фиксированном golden set стабильно — вероятен data/concept drift или инцидент. Если golden/canary quality падает при стабильных данных — regression модели, prompt, KB или сервинга; сравниваем версии и откатываем last-known-good. Если меняются и вход, и outcome — запускаем размеченную стратифицированную выборку и shadow-сравнение champion/challenger. Incident flag и change-point detection отделяют массовый сбой от постепенного drift; ручной аудит 100–300 тикетов в неделю даёт delayed truth.

## Контроль стоимости и эффекта

Gateway пишет токены, модель, cache hit, latency и стоимость к `ticket_id`; budgets задаются на день, tenant и интент. При 80% бюджета включается более дешёвая модель/шаблон, при 100% — circuit breaker без нарушения risk policy. Главный north-star пилота — безопасно сэкономленные минуты операторов на resolved-without-reopen тикет, а не число LLM-вызовов. Еженедельный review сопоставляет canary и holdout по SLA, CSAT, reopen и полной стоимости с учётом ручных исправлений.

