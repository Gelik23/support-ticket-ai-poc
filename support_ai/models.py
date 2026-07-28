from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal


Route = Literal["auto_reply", "operator_review", "manual_triage"]


@dataclass(frozen=True)
class Ticket:
    id: str
    channel: str
    text: str
    user_id: str


@dataclass(frozen=True)
class KnowledgeItem:
    id: str
    title: str
    text: str
    allowed_topics: tuple[str, ...]


@dataclass(frozen=True)
class Decision:
    ticket_id: str
    topic: str
    confidence: float
    risk: str
    risk_reasons: tuple[str, ...]
    pii_detected: bool
    retrieved_article_id: str | None
    retrieval_score: float
    route: Route
    draft: str | None
    auto_closed: bool
    policy_version: str
    model_version: str
    latency_ms: float

    def to_dict(self) -> dict:
        return asdict(self)

