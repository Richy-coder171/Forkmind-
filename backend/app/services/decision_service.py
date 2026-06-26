from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Conflict, Memory
from app.services.audit import record_audit
from app.services.cognee_memory import CogneeMemoryAdapter
from app.services.conflict_detector import ConflictDetector
from app.services.memory_service import mark_approved


class DecisionService:
    def __init__(self, adapter: CogneeMemoryAdapter | None = None, detector: ConflictDetector | None = None) -> None:
        self.adapter = adapter or CogneeMemoryAdapter()
        self.detector = detector or ConflictDetector()

    async def accept_new(self, db: Session, conflict_id: str, reason: str | None) -> dict:
        conflict = self._open_conflict(db, conflict_id)
        old = db.get(Memory, conflict.old_memory_id)
        new = db.get(Memory, conflict.new_memory_id)
        if not old or not new:
            raise ValueError("Conflict memories not found")
        mark_approved(new, reason)
        new.superseded_memory_id = old.id
        old.status = "superseded"
        old.decision_reason = reason
        conflict.status = "resolved_accept_new"
        conflict.resolved_at = datetime.utcnow()
        conflict.decision_reason = reason
        improve = await self.adapter.improve(dataset_name=new.dataset_name, session_ids=[new.session_id])
        new.improve_result = json.dumps(improve.raw, default=str)
        new.cognee_operation_status = improve.status
        verification = await self.adapter.recall(query=new.claim_subject or new.content, dataset_name=new.dataset_name, top_k=5)
        record_audit(
            db,
            action="approval_accept_new",
            entity_type="conflict",
            entity_id=conflict.id,
            project_id=conflict.project_id,
            summary="New memory approved and older memory superseded.",
            metadata={"approved_memory_id": new.id, "superseded_memory_id": old.id, "improve_status": improve.status},
        )
        db.commit()
        for obj in (conflict, old, new):
            db.refresh(obj)
        return {
            "conflict": conflict,
            "approved_memory": new,
            "superseded_memory": old,
            "cognee_improve_status": improve.status,
            "verification": {"items_returned": len(verification.items), "answer": verification.answer},
        }

    async def keep_old(self, db: Session, conflict_id: str, reason: str | None) -> dict:
        conflict = self._open_conflict(db, conflict_id)
        old = db.get(Memory, conflict.old_memory_id)
        new = db.get(Memory, conflict.new_memory_id)
        if not old or not new:
            raise ValueError("Conflict memories not found")
        if old.status != "approved":
            mark_approved(old, reason)
            improve = await self.adapter.improve(dataset_name=old.dataset_name, session_ids=[old.session_id])
            old.improve_result = json.dumps(improve.raw, default=str)
            old.cognee_operation_status = improve.status
        else:
            improve = None
        new.status = "rejected"
        new.decision_reason = reason
        conflict.status = "resolved_keep_old"
        conflict.resolved_at = datetime.utcnow()
        conflict.decision_reason = reason
        record_audit(
            db,
            action="approval_keep_old",
            entity_type="conflict",
            entity_id=conflict.id,
            project_id=conflict.project_id,
            summary="Existing memory kept and new memory rejected.",
            metadata={"kept_memory_id": old.id, "rejected_memory_id": new.id},
        )
        db.commit()
        for obj in (conflict, old, new):
            db.refresh(obj)
        return {
            "conflict": conflict,
            "approved_memory": old,
            "superseded_memory": new,
            "cognee_improve_status": improve.status if improve else old.cognee_operation_status,
            "verification": {},
        }

    async def merge(self, db: Session, conflict_id: str, reason: str | None, merged_content: str | None) -> dict:
        conflict = self._open_conflict(db, conflict_id)
        old = db.get(Memory, conflict.old_memory_id)
        new = db.get(Memory, conflict.new_memory_id)
        if not old or not new:
            raise ValueError("Conflict memories not found")
        content = merged_content or f"{new.content} Previous context: {old.content}"
        claim = self.detector.extract_claim(content)
        merged = Memory(
            dataset_name=new.dataset_name,
            content=content,
            agent_name="ForkMind",
            project_id=new.project_id,
            session_id=new.session_id,
            source="Human merge decision",
            claim_subject=claim.subject,
            claim_type=claim.claim_type,
            claim_value=claim.value,
            status="approved",
            approved_at=datetime.utcnow(),
            superseded_memory_id=old.id,
            confidence=max(old.confidence, new.confidence),
            permanence="permanent",
            decision_reason=reason,
            cognee_operation_status="merge_pending",
        )
        db.add(merged)
        db.flush()
        remember = await self.adapter.remember(
            content=content,
            dataset_name=merged.dataset_name,
            session_id=merged.session_id,
            metadata={"memory_id": merged.id, "source": merged.source, "status": "approved"},
            self_improvement=False,
        )
        improve = await self.adapter.improve(dataset_name=merged.dataset_name, session_ids=[merged.session_id])
        merged.cognee_data_id = remember.data_id
        merged.cognee_operation_status = improve.status
        merged.improve_result = json.dumps(improve.raw, default=str)
        old.status = "superseded"
        new.status = "superseded"
        conflict.status = "resolved_merge"
        conflict.resolved_at = datetime.utcnow()
        conflict.decision_reason = reason
        record_audit(
            db,
            action="approval_merge",
            entity_type="conflict",
            entity_id=conflict.id,
            project_id=conflict.project_id,
            summary="Conflict resolved by approving a merged memory.",
            metadata={"merged_memory_id": merged.id},
        )
        db.commit()
        for obj in (conflict, merged, old):
            db.refresh(obj)
        return {
            "conflict": conflict,
            "approved_memory": merged,
            "superseded_memory": old,
            "cognee_improve_status": improve.status,
            "verification": {},
        }

    def dismiss(self, db: Session, conflict_id: str, reason: str | None) -> dict:
        conflict = self._open_conflict(db, conflict_id)
        conflict.status = "dismissed"
        conflict.resolved_at = datetime.utcnow()
        conflict.decision_reason = reason
        record_audit(
            db,
            action="conflict_dismissed",
            entity_type="conflict",
            entity_id=conflict.id,
            project_id=conflict.project_id,
            summary="Conflict dismissed by reviewer.",
            metadata={"reason": reason},
        )
        db.commit()
        db.refresh(conflict)
        return {"conflict": conflict, "approved_memory": None, "superseded_memory": None, "verification": {}}

    def _open_conflict(self, db: Session, conflict_id: str) -> Conflict:
        conflict = db.get(Conflict, conflict_id)
        if not conflict:
            raise ValueError("Conflict not found")
        if conflict.status != "open":
            raise ValueError("Conflict is already resolved")
        return conflict

