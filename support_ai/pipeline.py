from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from .data import KNOWLEDGE_BASE, RISK_PATTERNS, TOPIC_KEYWORDS
from .models import Decision, KnowledgeItem, Ticket


TOKEN_RE = re.compile(r"[a-zа-яё0-9]+", re.IGNORECASE)
PII_PATTERNS = {
    "email": re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
    "phone": re.compile(r"(?<!\d)(?:\+?7|8)[\s()-]*\d{3}[\s()-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}(?!\d)"),
    "card": re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"),
}


def _tokens(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text.lower()))


def _redact(text: str) -> tuple[str, tuple[str, ...]]:
    found: list[str] = []
    redacted = text
    for kind, pattern in PII_PATTERNS.items():
        if pattern.search(redacted):
            found.append(kind)
            redacted = pattern.sub(f"<{kind.upper()}_REDACTED>", redacted)
    return redacted, tuple(found)


class TicketPipeline:
    """Deterministic offline approximation of the target triage pipeline."""

    policy_version = "policy-2026-07-28"
    model_version = "keyword-baseline-v1"

    def __init__(self, audit_path: str | Path = "audit/decisions.jsonl") -> None:
        self.audit_path = Path(audit_path)

    def classify(self, text: str) -> tuple[str, float]:
        words = _tokens(text)
        scores = {topic: len(words & keywords) for topic, keywords in TOPIC_KEYWORDS.items()}
        topic, hits = max(scores.items(), key=lambda item: item[1])
        ordered = sorted(scores.values(), reverse=True)
        if hits == 0:
            return "other", 0.20
        if len(ordered) > 1 and ordered[0] == ordered[1]:
            return topic, 0.49
        return topic, min(0.55 + 0.15 * hits, 0.95)

    def assess_risk(self, text: str, pii_types: tuple[str, ...]) -> tuple[str, tuple[str, ...]]:
        lowered = text.lower()
        reasons = [name for name, patterns in RISK_PATTERNS.items() if any(p in lowered for p in patterns)]
        if "card" in pii_types:
            reasons.append("payment_pii")
        if reasons:
            return "high", tuple(reasons)
        if pii_types:
            return "medium", ("pii_present",)
        return "low", ()

    def retrieve(self, text: str, topic: str) -> tuple[KnowledgeItem | None, float]:
        query = _tokens(text)
        best: KnowledgeItem | None = None
        best_score = 0.0
        for item in KNOWLEDGE_BASE:
            if topic not in item.allowed_topics:
                continue
            document = _tokens(f"{item.title} {item.text}")
            score = len(query & document) / max(1, len(query | document))
            # Topic routing is itself evidence in this tiny baseline.
            score += 0.35
            if score > best_score:
                best, best_score = item, score
        return best, min(best_score, 1.0)

    def process(self, ticket: Ticket, *, llm_available: bool = True) -> Decision:
        if not ticket.id.strip():
            raise ValueError("ticket.id must not be empty")
        started = time.perf_counter()
        redacted_text, pii_types = _redact(ticket.text)
        topic, confidence = self.classify(redacted_text)
        risk, reasons = self.assess_risk(ticket.text, pii_types)
        article, retrieval_score = self.retrieve(redacted_text, topic)

        eligible = risk == "low" and confidence >= 0.70 and article is not None and retrieval_score >= 0.35
        if risk == "high":
            route, draft = "operator_review", None
        elif not eligible:
            route, draft = "manual_triage", None
        elif not llm_available:
            # Safe degradation: approved static content, never an invented answer.
            route = "auto_reply"
            draft = f"Здравствуйте! {article.text}"
        else:
            route = "auto_reply"
            draft = f"Здравствуйте! По вашему обращению подходит инструкция «{article.title}». {article.text}"

        decision = Decision(
            ticket_id=ticket.id,
            topic=topic,
            confidence=round(confidence, 3),
            risk=risk,
            risk_reasons=reasons,
            pii_detected=bool(pii_types),
            retrieved_article_id=article.id if article else None,
            retrieval_score=round(retrieval_score, 3),
            route=route,
            draft=draft,
            auto_closed=route == "auto_reply",
            policy_version=self.policy_version,
            model_version=self.model_version,
            latency_ms=round((time.perf_counter() - started) * 1000, 3),
        )
        self._audit(ticket, redacted_text, decision)
        return decision

    def _audit(self, ticket: Ticket, redacted_text: str, decision: Decision) -> None:
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "ticket_id": ticket.id,
            "user_ref": hashlib.sha256(ticket.user_id.encode()).hexdigest()[:16],
            "channel": ticket.channel,
            "redacted_text": redacted_text,
            "decision": decision.to_dict(),
        }
        with self.audit_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False) + "\n")
