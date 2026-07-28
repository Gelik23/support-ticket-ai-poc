# Саморевью

## Самая слабая часть

Качество ML не доказано на реальных данных: keyword classifier и Jaccard retrieval демонстрируют control flow, но будут ломаться на опечатках, многоязычии, сарказме и смешанных интентах. Latency test на локальном baseline не доказывает production p95 под нагрузкой. PII regex также не даёт нужного recall и не должен быть единственной защитой.

## Предположения и нерешённые риски

- 40% типовых не означает 40% безопасно автоматизируемых; в расчёте принято лишь 25% от типовых.
- KB считается актуальной, версионируемой и имеющей владельцев; реальный governance неизвестен.
- Неизвестны языки, taxonomy, skew каналов, доступность outcome labels и требования data residency.
- Остаются adversarial phrasing, indirect PII, correlated incident errors, automation bias операторов и возможная дискриминация по языку/каналу.

## Ещё два дня

Собрал бы обезличенную выборку 1–5 тыс. тикетов, утвердил taxonomy/annotation guide и измерил TF-IDF baseline с calibration и error slices. Добавил бы FastAPI boundary, contract tests, небольшой load test, incident duplicate clustering и HTML/CLI review ошибок. Retrieval получил бы versioned mini-evaluation set и negative cases; policy — property-based/adversarial tests. Экономика пересчиталась бы из реальных volume и handle-time distributions.

## До production

Нужны security/privacy/legal review, DPIA/retention/RBAC, threat model и red-team; HA message bus/outbox/idempotency/DLQ; model registry, signed artifacts, staged deploy/rollback/kill switch; реальный audit/WORM store; owner/SLO/runbooks/on-call; shadow → operator assist → canary с holdout. Также обязательны регулярная разметка, drift review, bias slices, provider contract и disaster exercises.

## Что не автоматизировать полностью

Спорные платежи и возвраты, компрометацию аккаунта, legal/regulatory запросы, угрозы и self-harm, обращения субъектов персональных данных, нестандартные компенсации и случаи без подтверждённого знания. LLM может дать оператору evidence-based draft, но не принимать необратимое решение.

## Когда остановить проект

Остановил бы auto-close и вернулся к operator-assist, если в пилоте произойдёт хотя бы один подтверждённый high-risk auto-close/PII leak; canary даст рост reopen >1 п.п., падение CSAT >0,1 или значимый рост жалоб против control; менее 5% потока окажется safely eligible; стоимость превысит 30 ₽ за safely-resolved тикет; либо saved operator time не материализуется из-за rework. Полностью остановил бы проект, если после двух итераций эти guardrails не выполняются или нет возможности получить надёжный ground truth и аудит.

