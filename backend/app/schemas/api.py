from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


AgentName = Literal["Product Agent", "Engineering Agent", "Finance Agent"]
MemoryStatus = Literal[
    "proposed",
    "active",
    "approved",
    "rejected",
    "superseded",
    "forgotten",
    "processing",
    "failed",
]
ConflictStatus = Literal[
    "open",
    "resolved_keep_old",
    "resolved_accept_new",
    "resolved_merge",
    "dismissed",
]


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    dataset_name: str
    description: str | None = None
    created_at: datetime


class MemoryCreate(BaseModel):
    project_id: str | None = None
    project_name: str | None = Field(default=None, max_length=160)
    content: str = Field(min_length=1, max_length=2000)
    agent_name: AgentName
    session_id: str | None = Field(default=None, max_length=220)
    source: str | None = Field(default=None, max_length=1000)
    confidence: float = Field(default=0.82, ge=0.0, le=1.0)


class MemoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    cognee_data_id: str | None = None
    dataset_name: str
    content: str
    agent_name: str
    project_id: str
    session_id: str
    source: str | None = None
    claim_subject: str | None = None
    claim_type: str | None = None
    claim_value: str | None = None
    status: str
    created_at: datetime
    approved_at: datetime | None = None
    superseded_memory_id: str | None = None
    confidence: float
    cognee_operation_status: str
    permanence: str
    improve_result: str | None = None
    forget_result: str | None = None
    decision_reason: str | None = None


class MemoryCreateResponse(BaseModel):
    memory: MemoryRead
    conflicts: list["ConflictRead"] = []


class ConflictRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    old_memory_id: str
    new_memory_id: str
    status: str
    conflict_type: str
    subject: str | None = None
    old_value: str | None = None
    new_value: str | None = None
    explanation: str
    confidence: float
    suggested_action: str | None = None
    decision_reason: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None
    old_memory: MemoryRead | None = None
    new_memory: MemoryRead | None = None


class DecisionRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)
    merged_content: str | None = Field(default=None, max_length=2000)


class DecisionResponse(BaseModel):
    conflict: ConflictRead
    approved_memory: MemoryRead | None = None
    superseded_memory: MemoryRead | None = None
    cognee_improve_status: str | None = None
    verification: dict[str, Any] = {}


class RecallRequest(BaseModel):
    project_id: str | None = None
    project_name: str | None = Field(default=None, max_length=160)
    query: str = Field(min_length=1, max_length=1000)
    session_id: str | None = Field(default=None, max_length=220)


class SupportingMemory(BaseModel):
    id: str
    content: str
    agent_name: str
    source: str | None = None
    status: str
    confidence: float
    dataset_name: str
    cognee_data_id: str | None = None


class RecallResponse(BaseModel):
    answer: str
    current_memory: SupportingMemory | None = None
    supporting_memories: list[SupportingMemory] = []
    source_agents: list[str] = []
    sources: list[str] = []
    approval_statuses: list[str] = []
    previous_superseded_memory: SupportingMemory | None = None
    reason_for_change: str | None = None
    confidence: float
    cognee_dataset: str
    retrieval_details: list[dict[str, Any]] = []


class GraphNode(BaseModel):
    id: str
    label: str
    type: str
    status: str | None = None


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    label: str


class GraphResponse(BaseModel):
    graph_source: str
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str | None = None
    action: str
    entity_type: str
    entity_id: str | None = None
    summary: str
    metadata_json: str | None = None
    created_at: datetime


class HealthResponse(BaseModel):
    ok: bool
    app: str
    cognee: dict[str, Any]
    database: str


class DemoSeedResponse(BaseModel):
    project: ProjectRead
    product_memory: MemoryRead
    engineering_memory: MemoryRead
    conflict: ConflictRead | None = None
    decision: DecisionResponse | None = None


MemoryCreateResponse.model_rebuild()
ConflictRead.model_rebuild()
DecisionResponse.model_rebuild()
