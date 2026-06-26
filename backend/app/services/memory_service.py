from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy.orm import Session, joinedload

from app.models import Conflict, Memory
from app.schemas.api import MemoryCreate
from app.services.audit import record_audit
from app.services.cognee_memory import CogneeAdapterError, CogneeMemoryAdapter
from app.services.conflict_detector import ConflictDetector
from app.services.project_service import get_or_create_project


def stable_session_id(project_name: str, agent_name: str) -> str:
    return "session_" + "_".join(
        part.lower().replace(" ", "_").replace("-", "_") for part in (project_name, agent_name)
    )


class MemoryService:
    def __init__(self, adapter: CogneeMemoryAdapter | None = None, detector: ConflictDetector | None = None) -> None:
        self.adapter = adapter or CogneeMemoryAdapter()
        self.detector = detector or ConflictDetector()

    async def create_memory(self, db: Session, payload: MemoryCreate) -> tuple[Memory, list[Conflict]]:
        project = get_or_create_project(db, project_id=payload.project_id, project_name=payload.project_name)
        claim = self.detector.extract_claim(payload.content)
        session_id = payload.session_id or stable_session_id(project.name, payload.agent_name)
        memory = Memory(
            dataset_name=project.dataset_name,
            content=payload.content,
            agent_name=payload.agent_name,
            project_id=project.id,
            session_id=session_id,
            source=payload.source,
            claim_subject=claim.subject,
            claim_type=claim.claim_type,
            claim_value=claim.value,
            status="processing",
            confidence=payload.confidence,
            cognee_operation_status="remember_start",
        )
        db.add(memory)
        db.flush()
        metadata = {
            "memory_id": memory.id,
            "project_id": project.id,
            "agent_name": payload.agent_name,
            "source": payload.source,
            "claim_subject": claim.subject,
            "claim_type": claim.claim_type,
            "status": "proposed",
        }
        try:
            remember_result = await self.adapter.remember(
                content=payload.content,
                dataset_name=project.dataset_name,
                session_id=session_id,
                metadata=metadata,
                self_improvement=False,
            )
            memory.cognee_data_id = remember_result.data_id
            memory.cognee_operation_status = remember_result.status
            memory.status = "proposed"
        except CogneeAdapterError as exc:
            memory.status = "failed"
            memory.cognee_operation_status = f"remember_failed: {exc}"
            record_audit(
                db,
                action="remember_failed",
                entity_type="memory",
                entity_id=memory.id,
                project_id=project.id,
                summary="Cognee remember operation failed.",
                metadata={"error": str(exc)},
            )
            db.commit()
            db.refresh(memory)
            return memory, []

        record_audit(
            db,
            action="remember_completed",
            entity_type="memory",
            entity_id=memory.id,
            project_id=project.id,
            summary="Memory stored through Cognee session memory.",
            metadata={"cognee_data_id": memory.cognee_data_id, "status": memory.cognee_operation_status},
        )

        candidates = await self._candidate_memories(db, memory)
        classifications = self.detector.detect(memory, candidates)
        conflicts: list[Conflict] = []
        for classification in classifications:
            old = next(
                candidate
                for candidate in candidates
                if (candidate.claim_value or "").lower() == (classification.old_value or "").lower()
            )
            conflict = Conflict(
                project_id=project.id,
                old_memory_id=old.id,
                new_memory_id=memory.id,
                status="open",
                conflict_type=classification.conflict_type,
                subject=classification.subject,
                old_value=classification.old_value,
                new_value=classification.new_value,
                explanation=classification.explanation,
                confidence=classification.confidence,
                suggested_action=classification.suggested_action,
            )
            db.add(conflict)
            conflicts.append(conflict)
            record_audit(
                db,
                action="conflict_detected",
                entity_type="conflict",
                project_id=project.id,
                summary=classification.explanation,
                metadata={"new_memory_id": memory.id, "old_memory_id": old.id},
            )

        db.commit()
        db.refresh(memory)
        for conflict in conflicts:
            db.refresh(conflict)
        return memory, conflicts

    async def forget_memory(self, db: Session, memory_id: str) -> dict:
        memory = db.get(Memory, memory_id)
        if not memory:
            raise ValueError("Memory not found")
        if memory.status == "forgotten":
            return {"memory": memory, "forget_status": "already_forgotten", "verification": {"absent": True}}
        if not memory.cognee_data_id:
            raise ValueError("Memory has no Cognee data_id to forget")
        forget_result = await self.adapter.forget(dataset_name=memory.dataset_name, data_id=memory.cognee_data_id)
        memory.status = "forgotten"
        memory.forget_result = json.dumps(forget_result.raw, default=str)
        memory.cognee_operation_status = forget_result.status
        db.query(Conflict).filter(
            Conflict.status == "open",
            (Conflict.old_memory_id == memory.id) | (Conflict.new_memory_id == memory.id),
        ).update({"status": "dismissed", "decision_reason": "Memory was forgotten."}, synchronize_session=False)
        verification = await self.adapter.recall(query=memory.content[:500], dataset_name=memory.dataset_name, top_k=5)
        absent = all(memory.content not in item.content for item in verification.items)
        record_audit(
            db,
            action="forget_completed",
            entity_type="memory",
            entity_id=memory.id,
            project_id=memory.project_id,
            summary="Memory forgotten through Cognee item-level deletion.",
            metadata={"forget_status": forget_result.status, "verification_absent": absent},
        )
        db.commit()
        db.refresh(memory)
        return {
            "memory": memory,
            "forget_status": forget_result.status,
            "verification": {"absent": absent, "items_returned": len(verification.items)},
        }

    async def _candidate_memories(self, db: Session, memory: Memory) -> list[Memory]:
        recall_query = memory.claim_subject or memory.content
        related = await self.adapter.recall(query=recall_query, dataset_name=memory.dataset_name, top_k=8)
        ids = {item.metadata.get("memory_id") for item in related.items if item.metadata.get("memory_id")}
        data_ids = {item.data_id for item in related.items if item.data_id}
        query = db.query(Memory).filter(
            Memory.project_id == memory.project_id,
            Memory.id != memory.id,
            Memory.status.in_(["proposed", "active", "approved"]),
        )
        if ids or data_ids:
            recalled = query.filter((Memory.id.in_(ids)) | (Memory.cognee_data_id.in_(data_ids))).all()
        else:
            recalled = []
        if not recalled and memory.claim_subject:
            recalled = query.filter(Memory.claim_subject == memory.claim_subject).limit(8).all()
        return recalled


def load_conflicts(db: Session, status: str | None = None) -> list[Conflict]:
    query = db.query(Conflict).options(joinedload(Conflict.old_memory), joinedload(Conflict.new_memory))
    if status:
        query = query.filter(Conflict.status == status)
    return query.order_by(Conflict.created_at.desc()).all()


def mark_approved(memory: Memory, reason: str | None) -> None:
    memory.status = "approved"
    memory.approved_at = datetime.utcnow()
    memory.permanence = "permanent"
    memory.decision_reason = reason

