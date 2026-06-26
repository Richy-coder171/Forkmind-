from __future__ import annotations

import re

from sqlalchemy.orm import Session

from app.models import Memory
from app.schemas.api import RecallRequest, RecallResponse, SupportingMemory
from app.services.audit import record_audit
from app.services.cognee_memory import CogneeMemoryAdapter
from app.services.conflict_detector import ConflictDetector
from app.services.project_service import get_or_create_project


class RecallService:
    def __init__(self, adapter: CogneeMemoryAdapter | None = None) -> None:
        self.adapter = adapter or CogneeMemoryAdapter()
        self.detector = ConflictDetector()

    async def recall(self, db: Session, payload: RecallRequest) -> RecallResponse:
        project = get_or_create_project(db, project_id=payload.project_id, project_name=payload.project_name)
        cognee_result = await self.adapter.recall(
            query=payload.query,
            dataset_name=project.dataset_name,
            session_id=payload.session_id,
            top_k=10,
        )
        recalled = self._memories_from_recall(db, cognee_result.items, project.id)
        if not recalled:
            claim = self.detector.extract_claim(payload.query)
            recalled = (
                db.query(Memory)
                .filter(
                    Memory.project_id == project.id,
                    Memory.status.notin_(["forgotten", "rejected"]),
                    Memory.claim_subject == claim.subject,
                )
                .order_by(Memory.approved_at.desc().nullslast(), Memory.created_at.desc())
                .limit(10)
                .all()
            )
        current = self._select_current(payload.query, recalled)
        previous = self._previous(db, current) if current else None
        answer = self._compose_answer(payload.query, current, previous)
        support = [self._support(memory) for memory in recalled if memory.status != "forgotten"]
        if current and all(item.id != current.id for item in support):
            support.insert(0, self._support(current))
        source_agents = sorted({memory.agent_name for memory in recalled if memory.agent_name})
        sources = sorted({memory.source for memory in recalled if memory.source})
        statuses = sorted({memory.status for memory in recalled if memory.status})
        record_audit(
            db,
            action="recall_completed",
            entity_type="project",
            entity_id=project.id,
            project_id=project.id,
            summary="Cognee recall completed for user query.",
            metadata={"items_returned": len(cognee_result.items), "query": payload.query[:120]},
        )
        db.commit()
        return RecallResponse(
            answer=answer,
            current_memory=self._support(current) if current else None,
            supporting_memories=support,
            source_agents=source_agents,
            sources=sources,
            approval_statuses=statuses,
            previous_superseded_memory=self._support(previous) if previous else None,
            reason_for_change=self._reason_for_change(current),
            confidence=current.confidence if current else 0.35,
            cognee_dataset=project.dataset_name,
            retrieval_details=[
                {
                    "data_id": item.data_id,
                    "score": item.score,
                    "metadata": item.metadata,
                    "source": item.source,
                }
                for item in cognee_result.items
            ],
        )

    def _memories_from_recall(self, db: Session, items, project_id: str) -> list[Memory]:
        ids = {item.metadata.get("memory_id") for item in items if item.metadata.get("memory_id")}
        data_ids = {item.data_id for item in items if item.data_id}
        if not ids and not data_ids:
            return []
        return (
            db.query(Memory)
            .filter(
                Memory.project_id == project_id,
                Memory.status != "forgotten",
                (Memory.id.in_(ids)) | (Memory.cognee_data_id.in_(data_ids)),
            )
            .order_by(Memory.approved_at.desc().nullslast(), Memory.created_at.desc())
            .all()
        )

    def _select_current(self, query: str, memories: list[Memory]) -> Memory | None:
        active = [memory for memory in memories if memory.status not in {"forgotten", "rejected", "superseded"}]
        approved = [memory for memory in active if memory.status == "approved"]
        proposed = [memory for memory in active if memory.status == "proposed"]
        if "api key" in query.lower():
            secret_candidates = [memory for memory in active if "api key" in memory.content.lower()]
            return secret_candidates[0] if secret_candidates else None
        if approved:
            return sorted(approved, key=lambda memory: memory.approved_at or memory.created_at, reverse=True)[0]
        if proposed:
            return sorted(proposed, key=lambda memory: memory.created_at, reverse=True)[0]
        return active[0] if active else None

    def _previous(self, db: Session, current: Memory | None) -> Memory | None:
        if not current:
            return None
        if current.superseded_memory_id:
            previous = db.get(Memory, current.superseded_memory_id)
            if previous:
                return previous
        if current.claim_subject:
            return (
                db.query(Memory)
                .filter(
                    Memory.project_id == current.project_id,
                    Memory.id != current.id,
                    Memory.claim_subject == current.claim_subject,
                    Memory.status == "superseded",
                )
                .order_by(Memory.created_at.desc())
                .first()
            )
        return None

    def _compose_answer(self, query: str, current: Memory | None, previous: Memory | None) -> str:
        lowered = query.lower()
        if "api key" in lowered and not current:
            return "No active retrievable memory contains a temporary deployment API key."
        if not current:
            return "ForkMind did not find an active approved memory for that question."
        if "vegaspay" in lowered and "launch" in lowered:
            current_value = current.claim_value or "the approved date"
            if previous and previous.claim_value:
                reason = self._because_reason(current.content) or current.decision_reason or "the newer evidence was approved"
                return f"The current launch date is {current_value}. It was moved from {previous.claim_value} because {reason}."
            return f"The current launch date is {current_value}."
        if "api key" in lowered:
            return current.content
        if current.status == "approved":
            return f"The approved memory says: {current.content}"
        return f"The best available memory says: {current.content}"

    def _because_reason(self, content: str) -> str | None:
        match = re.search(r"\bbecause\s+(.+?)(?:\.|$)", content, flags=re.IGNORECASE)
        if not match:
            return None
        return match.group(1).strip()

    def _reason_for_change(self, current: Memory | None) -> str | None:
        if not current:
            return None
        return self._because_reason(current.content) or current.decision_reason

    def _support(self, memory: Memory | None) -> SupportingMemory | None:
        if not memory:
            return None
        return SupportingMemory(
            id=memory.id,
            content=memory.content,
            agent_name=memory.agent_name,
            source=memory.source,
            status=memory.status,
            confidence=memory.confidence,
            dataset_name=memory.dataset_name,
            cognee_data_id=memory.cognee_data_id,
        )

