from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.models import Memory


DATE_PATTERN = re.compile(
    r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
    r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4}\b",
    re.IGNORECASE,
)
BUDGET_PATTERN = re.compile(r"(?:\$|USD\s*)\s?\d+(?:,\d{3})*(?:\.\d+)?(?:\s?(?:k|m|million|thousand))?", re.IGNORECASE)
STATUS_VALUES = (
    "approved",
    "blocked",
    "cancelled",
    "canceled",
    "delayed",
    "on track",
    "ready",
    "failed",
    "passed",
    "paused",
)


class ConflictClassification(BaseModel):
    is_conflict: bool
    conflict_type: str
    subject: str
    old_value: str | None = None
    new_value: str | None = None
    explanation: str
    confidence: float = Field(ge=0.0, le=1.0)
    suggested_action: str = "accept_new"


@dataclass
class Claim:
    subject: str
    claim_type: str
    value: str | None
    confidence: float = 0.75


class ConflictDetector:
    conflict_types = {
        "value_change",
        "date_change",
        "budget_change",
        "status_change",
        "ownership_change",
        "policy_change",
        "direct_negation",
        "no_conflict",
    }

    def extract_claim(self, content: str) -> Claim:
        lowered = content.lower()
        date_match = DATE_PATTERN.search(content)
        budget_match = BUDGET_PATTERN.search(content)

        if "vegaspay" in lowered and "launch" in lowered:
            subject = "VegasPay product launch date"
        elif "api key" in lowered or "deployment key" in lowered:
            subject = "temporary deployment API key"
        elif "owner" in lowered or "owned by" in lowered:
            subject = self._noun_phrase(content, "ownership decision")
        elif "policy" in lowered:
            subject = self._noun_phrase(content, "policy")
        else:
            subject = self._noun_phrase(content, "general memory")

        if date_match:
            return Claim(subject=subject, claim_type="date", value=self._normalize_spaces(date_match.group(0)), confidence=0.92)
        if budget_match:
            return Claim(subject=subject, claim_type="budget", value=self._normalize_spaces(budget_match.group(0)), confidence=0.9)
        for status in STATUS_VALUES:
            if re.search(rf"\b{re.escape(status)}\b", lowered):
                return Claim(subject=subject, claim_type="status", value=status, confidence=0.78)
        if "not " in lowered or "no longer" in lowered:
            return Claim(subject=subject, claim_type="negation", value="negated", confidence=0.72)
        return Claim(subject=subject, claim_type="value", value=self._summary_value(content), confidence=0.65)

    def detect(self, new_memory: Memory, candidates: list[Memory]) -> list[ConflictClassification]:
        conflicts: list[ConflictClassification] = []
        for old in candidates:
            if old.id == new_memory.id or old.status in {"rejected", "superseded", "forgotten"}:
                continue
            classification = self._deterministic(old, new_memory)
            if classification.is_conflict:
                conflicts.append(classification)
        return conflicts

    def classify_json_or_fallback(
        self,
        raw_json: str,
        *,
        old_memory: Memory,
        new_memory: Memory,
    ) -> ConflictClassification:
        try:
            data = json.loads(raw_json)
            parsed = ConflictClassification.model_validate(data)
            if parsed.conflict_type not in self.conflict_types:
                raise ValueError("unsupported conflict type")
            return parsed
        except (json.JSONDecodeError, ValidationError, ValueError):
            return self._deterministic(old_memory, new_memory)

    def _deterministic(self, old: Memory, new: Memory) -> ConflictClassification:
        old_subject = (old.claim_subject or "").lower()
        new_subject = (new.claim_subject or "").lower()
        same_subject = old_subject and new_subject and old_subject == new_subject
        if not same_subject:
            return self._no_conflict(new)

        old_type = old.claim_type or "value"
        new_type = new.claim_type or "value"
        old_value = (old.claim_value or "").strip()
        new_value = (new.claim_value or "").strip()
        if old_type == new_type and old_value and new_value and old_value.lower() != new_value.lower():
            conflict_type = {
                "date": "date_change",
                "budget": "budget_change",
                "status": "status_change",
                "negation": "direct_negation",
            }.get(new_type, "value_change")
            return ConflictClassification(
                is_conflict=True,
                conflict_type=conflict_type,
                subject=new.claim_subject or "memory claim",
                old_value=old.claim_value,
                new_value=new.claim_value,
                explanation=(
                    f"Both memories discuss {new.claim_subject} but assign incompatible values: "
                    f"{old.claim_value} versus {new.claim_value}."
                ),
                confidence=0.96 if conflict_type == "date_change" else 0.86,
                suggested_action="accept_new",
            )
        if old_type == "negation" or new_type == "negation":
            return ConflictClassification(
                is_conflict=True,
                conflict_type="direct_negation",
                subject=new.claim_subject or "memory claim",
                old_value=old.claim_value,
                new_value=new.claim_value,
                explanation="One memory directly negates a prior memory about the same subject.",
                confidence=0.78,
                suggested_action="accept_new",
            )
        return self._no_conflict(new)

    def _no_conflict(self, memory: Memory) -> ConflictClassification:
        return ConflictClassification(
            is_conflict=False,
            conflict_type="no_conflict",
            subject=memory.claim_subject or "memory claim",
            explanation="The memories are complementary or unrelated.",
            confidence=0.7,
            suggested_action="dismiss",
        )

    def _summary_value(self, content: str) -> str:
        return self._normalize_spaces(content[:160])

    def _noun_phrase(self, content: str, fallback: str) -> str:
        clean = self._normalize_spaces(content)
        return clean[:80] if clean else fallback

    def _normalize_spaces(self, value: str) -> str:
        return re.sub(r"\s+", " ", value.replace(",", "")).strip()

