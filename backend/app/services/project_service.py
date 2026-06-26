import re

from sqlalchemy.orm import Session

from app.models import Project


def dataset_name_for(project_name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", project_name.lower()).strip("_")
    return f"forkmind_{slug or 'project'}"


def get_or_create_project(db: Session, *, project_id: str | None = None, project_name: str | None = None) -> Project:
    if project_id:
        project = db.get(Project, project_id)
        if not project:
            raise ValueError("Project not found")
        return project
    if not project_name:
        raise ValueError("project_id or project_name is required")
    existing = db.query(Project).filter(Project.name == project_name).first()
    if existing:
        return existing
    project = Project(name=project_name, dataset_name=dataset_name_for(project_name))
    db.add(project)
    db.flush()
    return project

