# ML/LLM-дизайн

## Разделение задач

| Задача | Первый baseline | Целевой подход | Почему |
|---|---|---|---|
| PII и критический risk | regex + словари + правила | внутренний NER + rules ensemble | recall и объяснимость важнее красоты |
| Intent / routing | TF-IDF + logistic regression | компактный multilingual encoder, обученный внутри | <500 мс, дешёво, калибруется |
| Дубликаты/инциденты | MinHash/частоты | streaming embeddings + clustering | обнаружение всплесков без LLM на каждый тикет |
| Поиск знания | BM25 | hybrid BM25 + embeddings + reranker | устойчивость к формулировкам и точные ссылки |
| Черновик ответа | утверждённый шаблон | LLM с RAG и constrained output | нужен только после retrieval, асинхронно |
| Финальный risk decision | policy engine | policy engine + human | LLM не должен сам разрешать auto-close |

PoC реализует правила, keyword intent и Jaccard retrieval: этого достаточно проверить control flow. Векторная БД и внешний API намеренно не нужны для локального запуска.

## Модели и данные

Первая production-модель intent — обученная внутри на 3–6 месяцах исторических тикетов: текст после PII redaction, канал, язык, финальная очередь и resolution. Не используем response text как вход, чтобы избежать leakage. TF-IDF/logreg — обязательный дешёвый baseline. Кандидаты encoder: открытая multilingual sentence-transformers/ruBERT-подобная модель с зафиксированной лицензией и model card; выбираются по offline quality, p95 latency на целевом CPU, RAM и calibration, не по размеру.

Для embeddings сначала оценивается открытая multilingual embedding model на собственном retrieval set. LLM может быть self-hosted или approved API через gateway; выбор по grounded-answer rate, safety, latency, цене за успешно решённый тикет и требованиям residency. Название поставщика не зашивается в доменную логику.

Разметка начинается со стратифицированной выборки по каналам, языкам, очередям, времени и инцидентам. Два аннотатора размечают intent/risk/answerability по гайдлайну, спор решает эксперт; измеряются Cohen's kappa и доля разногласий. Метки операторов очищаются от routing habits. Отдельный time-based holdout и incident holdout исключают optimistic leakage; hard negatives добавляются после error analysis.

## Offline и online проверка

Основные технические метрики:

- risk: recall high-risk ≥ 99% на curated safety set; false-negative rate рассматривается по категориям;
- routing: macro-F1, per-class recall и top-2 accuracy; ECE/Brier score для confidence;
- retrieval: Recall@5 и nDCG@5; обязательная актуальная статья в top-5 ≥ 95% для auto-eligible intent;
- generation: groundedness/citation correctness, policy violation rate, PII leakage, human accept/edit rate;
- система: p95 hot-path ≤ 500 мс и доля fallback.

Порог не выбирается только по F1: строится risk/coverage curve. Auto-close допускается, когда на отложенной выборке нижняя граница качества не хуже ручного baseline, а high-risk leakage равен нулю в safety set. Сначала shadow mode, затем operator-draft A/B, затем 1–5% auto-close только для одного интента. Canary сравнивается по reopen, CSAT, complaint rate и time-to-first-response.

## Low confidence и запреты

Низкая уверенность, disagreement rules/model, слабый retrieval, устаревшая KB или новый out-of-distribution кластер → `manual_triage`. Confidence калибруется temperature/isotonic на свежем validation set; threshold различается по интентам и стоимости ошибки. LLM не используется на горячем пути, для определения права на возврат, блокировки аккаунта, юридических решений, работы с полными реквизитами и как единственный safety-фильтр. Prompt injection трактуется как недоверенный пользовательский текст, а retrieved documents допускаются только из подписанной KB.

