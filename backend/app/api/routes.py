from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.database import get_db
from app.models import AuditEvent, Conflict, Memory, Project
from app.schemas.api import (
    AuditEventRead,
    ConflictRead,
    DecisionRequest,
    DecisionResponse,
    DemoSeedResponse,
    GraphResponse,
    HealthResponse,
    MemoryCreate,
    MemoryCreateResponse,
    MemoryRead,
    ProjectCreate,
    ProjectRead,
    RecallRequest,
    RecallResponse,
)
from app.services.cognee_memory import CogneeAdapterError, CogneeMemoryAdapter
from app.services.decision_service import DecisionService
from app.services.graph_service import governance_graph
from app.services.memory_service import MemoryService, load_conflicts
from app.services.project_service import dataset_name_for, get_or_create_project
from app.services.recall_service import RecallService


router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    settings = get_settings()
    db.execute(func.count(Project.id).select())
    try:
        cognee_health = CogneeMemoryAdapter(settings).health()
    except CogneeAdapterError as exc:
        cognee_health = {
            "mode": settings.cognee_mode,
            "available": False,
            "real_ready": False,
            "error": str(exc),
            "missing": settings.real_cognee_missing,
            "llm_provider": settings.llm_provider,
            "llm_model": settings.llm_model,
        }
    return HealthResponse(
        ok=bool(cognee_health.get("available")),
        app=settings.app_name,
        cognee=cognee_health,
        database=settings.database_url,
    )


@router.post("/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)) -> Project:
    existing = db.query(Project).filter(Project.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=409, detail="Project already exists")
    project = Project(name=payload.name, dataset_name=dataset_name_for(payload.name), description=payload.description)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects", response_model=list[ProjectRead])
def list_projects(db: Session = Depends(get_db)) -> list[Project]:
    return db.query(Project).order_by(Project.created_at.desc()).all()


@router.post("/memories", response_model=MemoryCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_memory(payload: MemoryCreate, db: Session = Depends(get_db)) -> MemoryCreateResponse:
    try:
        memory, conflicts = await MemoryService().create_memory(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return MemoryCreateResponse(memory=MemoryRead.model_validate(memory), conflicts=conflicts)


@router.get("/memories", response_model=list[MemoryRead])
def list_memories(
    db: Session = Depends(get_db),
    status_filter: str | None = Query(default=None, alias="status"),
    q: str | None = None,
) -> list[Memory]:
    query = db.query(Memory)
    if status_filter:
        query = query.filter(Memory.status == status_filter)
    if q:
        query = query.filter(Memory.content.ilike(f"%{q}%"))
    return query.order_by(Memory.created_at.desc()).all()


@router.get("/memories/{memory_id}", response_model=MemoryRead)
def get_memory(memory_id: str, db: Session = Depends(get_db)) -> Memory:
    memory = db.get(Memory, memory_id)
    if not memory:
        raise HTTPException(status_code=404, detail="Memory not found")
    return memory


@router.delete("/memories/{memory_id}")
async def delete_memory(memory_id: str, db: Session = Depends(get_db)) -> dict:
    try:
        result = await MemoryService().forget_memory(db, memory_id)
        result["memory"] = MemoryRead.model_validate(result["memory"]).model_dump(mode="json")
        return result
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/recall", response_model=RecallResponse)
async def recall(payload: RecallRequest, db: Session = Depends(get_db)) -> RecallResponse:
    try:
        return await RecallService().recall(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/conflicts", response_model=list[ConflictRead])
def list_conflicts(db: Session = Depends(get_db), status_filter: str | None = Query(default=None, alias="status")):
    return load_conflicts(db, status_filter)


@router.get("/conflicts/{conflict_id}", response_model=ConflictRead)
def get_conflict(conflict_id: str, db: Session = Depends(get_db)) -> Conflict:
    conflict = (
        db.query(Conflict)
        .options(joinedload(Conflict.old_memory), joinedload(Conflict.new_memory))
        .filter(Conflict.id == conflict_id)
        .first()
    )
    if not conflict:
        raise HTTPException(status_code=404, detail="Conflict not found")
    return conflict


@router.post("/conflicts/{conflict_id}/accept-new", response_model=DecisionResponse)
async def accept_new(conflict_id: str, payload: DecisionRequest, db: Session = Depends(get_db)) -> dict:
    try:
        return await DecisionService().accept_new(db, conflict_id, payload.reason)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/conflicts/{conflict_id}/keep-old", response_model=DecisionResponse)
async def keep_old(conflict_id: str, payload: DecisionRequest, db: Session = Depends(get_db)) -> dict:
    try:
        return await DecisionService().keep_old(db, conflict_id, payload.reason)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/conflicts/{conflict_id}/merge", response_model=DecisionResponse)
async def merge(conflict_id: str, payload: DecisionRequest, db: Session = Depends(get_db)) -> dict:
    try:
        return await DecisionService().merge(db, conflict_id, payload.reason, payload.merged_content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/conflicts/{conflict_id}/dismiss", response_model=DecisionResponse)
def dismiss(conflict_id: str, payload: DecisionRequest, db: Session = Depends(get_db)) -> dict:
    try:
        return DecisionService().dismiss(db, conflict_id, payload.reason)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/graph", response_model=GraphResponse)
def graph(db: Session = Depends(get_db)) -> GraphResponse:
    return governance_graph(db)


@router.get("/audit-events", response_model=list[AuditEventRead])
def audit_events(db: Session = Depends(get_db)) -> list[AuditEvent]:
    return db.query(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(200).all()


@router.post("/demo/reset")
def demo_reset(db: Session = Depends(get_db)) -> dict:
    for model in (AuditEvent, Conflict, Memory, Project):
        db.query(model).delete()
    db.commit()
    store = get_settings().fallback_store
    if store.exists():
        store.unlink()
    return {"ok": True, "message": "ForkMind demo state reset."}


@router.post("/demo/seed", response_model=DemoSeedResponse)
async def demo_seed(db: Session = Depends(get_db)) -> DemoSeedResponse:
    project = get_or_create_project(db, project_name="VegasPay")
    product_memory, _ = await MemoryService().create_memory(
        db,
        MemoryCreate(
            project_id=project.id,
            agent_name="Product Agent",
            content="The VegasPay product launch is scheduled for June 30, 2026. Marketing has prepared the campaign for that date.",
            source="Product planning meeting",
        ),
    )
    engineering_memory, conflicts = await MemoryService().create_memory(
        db,
        MemoryCreate(
            project_id=project.id,
            agent_name="Engineering Agent",
            content="The VegasPay product launch has moved to July 3, 2026 because the payment integration failed final testing.",
            source="Engineering release review",
        ),
    )
    conflict = conflicts[0] if conflicts else None
    decision = None
    if conflict:
        decision = await DecisionService().accept_new(
            db,
            conflict.id,
            "Engineering release review is the latest and includes the release-blocking reason.",
        )
    db.refresh(project)
    return DemoSeedResponse(
        project=project,
        product_memory=product_memory,
        engineering_memory=engineering_memory,
        conflict=conflict,
        decision=decision,
    )
