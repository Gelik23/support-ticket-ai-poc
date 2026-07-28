from __future__ import annotations

import json
from pathlib import Path

from .models import Ticket
from .pipeline import TicketPipeline


SCENARIOS = (
    (
        "happy path",
        Ticket("demo-happy", "chat", "Не могу войти, забыл пароль аккаунта", "user-101"),
        True,
    ),
    (
        "risky fallback",
        Ticket(
            "demo-risky",
            "email",
            "У меня дважды списали деньги с карты 4111 1111 1111 1111, верните платёж",
            "user-202",
        ),
        True,
    ),
    (
        "LLM unavailable",
        Ticket("demo-degraded", "app", "Забыл пароль и не могу войти", "user-303"),
        False,
    ),
)


def main() -> None:
    audit_path = Path("audit/demo-decisions.jsonl")
    audit_path.unlink(missing_ok=True)
    pipeline = TicketPipeline(audit_path)
    for label, ticket, llm_available in SCENARIOS:
        result = pipeline.process(ticket, llm_available=llm_available)
        print(f"\n=== {label} ===")
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    print(f"\nAudit log: {audit_path}")


if __name__ == "__main__":
    main()

