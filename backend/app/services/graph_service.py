from sqlalchemy.orm import Session

from app.models import Conflict, Memory, Project
from app.schemas.api import GraphEdge, GraphNode, GraphResponse


def governance_graph(db: Session) -> GraphResponse:
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    projects = db.query(Project).all()
    for project in projects:
        nodes.append(GraphNode(id=f"project-{project.id}", label=project.name, type="project"))
        nodes.append(GraphNode(id=f"dataset-{project.dataset_name}", label=project.dataset_name, type="cognee_dataset"))
        edges.append(
            GraphEdge(
                id=f"project-dataset-{project.id}",
                source=f"project-{project.id}",
                target=f"dataset-{project.dataset_name}",
                label="stored in Cognee dataset",
            )
        )
    memories = db.query(Memory).all()
    agents = sorted({memory.agent_name for memory in memories})
    for agent in agents:
        nodes.append(GraphNode(id=f"agent-{agent}", label=agent, type="agent"))
    for memory in memories:
        nodes.append(GraphNode(id=f"memory-{memory.id}", label=memory.content[:64], type="memory", status=memory.status))
        edges.append(
            GraphEdge(
                id=f"agent-memory-{memory.id}",
                source=f"agent-{memory.agent_name}",
                target=f"memory-{memory.id}",
                label="remembered",
            )
        )
        edges.append(
            GraphEdge(
                id=f"memory-dataset-{memory.id}",
                source=f"memory-{memory.id}",
                target=f"dataset-{memory.dataset_name}",
                label=memory.permanence,
            )
        )
        if memory.superseded_memory_id:
            edges.append(
                GraphEdge(
                    id=f"memory-supersedes-{memory.id}",
                    source=f"memory-{memory.id}",
                    target=f"memory-{memory.superseded_memory_id}",
                    label="supersedes",
                )
            )
    for conflict in db.query(Conflict).all():
        nodes.append(GraphNode(id=f"conflict-{conflict.id}", label=conflict.conflict_type, type="conflict", status=conflict.status))
        edges.append(
            GraphEdge(
                id=f"conflict-old-{conflict.id}",
                source=f"conflict-{conflict.id}",
                target=f"memory-{conflict.old_memory_id}",
                label="old value",
            )
        )
        edges.append(
            GraphEdge(
                id=f"conflict-new-{conflict.id}",
                source=f"conflict-{conflict.id}",
                target=f"memory-{conflict.new_memory_id}",
                label="new value",
            )
        )
    return GraphResponse(
        graph_source="ForkMind governance graph derived from workflow metadata; not raw Cognee graph output.",
        nodes=nodes,
        edges=edges,
    )

