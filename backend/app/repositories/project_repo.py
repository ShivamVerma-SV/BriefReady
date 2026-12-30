from typing import Any

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.session import utcnow


class ProjectRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_session(self, session_id: str, query: str | None = None) -> list[Project]:
        stmt = select(Project).where(Project.session_id == session_id)
        if query and query.strip():
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Project.title.ilike(pattern),
                    Project.description.ilike(pattern),
                    Project.original_request.ilike(pattern),
                )
            )
        stmt = stmt.order_by(Project.updated_at.desc(), Project.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def get_by_id_and_session(self, project_id: str, session_id: str) -> Project | None:
        stmt = select(Project).where(
            Project.id == project_id,
            Project.session_id == session_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def create(
        self,
        session_id: str,
        title: str,
        description: str,
        original_request: str,
        analysis_json: dict[str, Any],
        is_demo: bool = False,
    ) -> Project:
        now = utcnow()
        project = Project(
            session_id=session_id,
            title=title,
            description=description,
            original_request=original_request,
            analysis_json=analysis_json,
            is_demo=is_demo,
            created_at=now,
            updated_at=now,
        )
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project

    def update(
        self,
        project: Project,
        title: str,
        description: str,
        analysis_json: dict[str, Any],
        original_request: str | None = None,
    ) -> Project:
        project.title = title
        project.description = description
        project.analysis_json = analysis_json
        if original_request is not None:
            project.original_request = original_request
        project.updated_at = utcnow()
        self.db.commit()
        self.db.refresh(project)
        return project

    def rename(self, project: Project, title: str) -> Project:
        project.title = title
        project.updated_at = utcnow()
        self.db.commit()
        self.db.refresh(project)
        return project

    def delete(self, project: Project) -> None:
        self.db.delete(project)
        self.db.commit()

    def delete_all_for_session(self, session_id: str) -> int:
        stmt = delete(Project).where(Project.session_id == session_id)
        result = self.db.execute(stmt)
        self.db.commit()
        return int(result.rowcount or 0)
