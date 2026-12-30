from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.project import Project
from app.repositories.project_repo import ProjectRepository
from app.schemas.analysis import AnalysisResult
from app.schemas.project import (
    DeleteAllResponse,
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectSummary,
    ProjectUpdate,
)


def _derive_description(analysis: AnalysisResult) -> str:
    overview = analysis.project_overview.strip().replace("\n", " ")
    if len(overview) <= 220:
        return overview
    return overview[:217].rstrip() + "..."


def _to_summary(project: Project) -> ProjectSummary:
    raw = project.analysis_json or {}
    return ProjectSummary(
        id=project.id,
        title=project.title,
        description=project.description,
        is_demo=project.is_demo,
        confirmed_count=len(raw.get("confirmed", [])),
        unclear_count=len(raw.get("unclear", [])),
        missing_count=len(raw.get("missing", [])),
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def _to_response(project: Project) -> ProjectResponse:
    return ProjectResponse(
        id=project.id,
        title=project.title,
        description=project.description,
        original_request=project.original_request,
        analysis=AnalysisResult.model_validate(project.analysis_json),
        is_demo=project.is_demo,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


class ProjectService:
    """Enforces session ownership and manages saved brief lifecycle."""

    def __init__(self, db: Session) -> None:
        self.repo = ProjectRepository(db)

    def list_projects(self, session_id: str, query: str | None = None) -> ProjectListResponse:
        rows = self.repo.list_by_session(session_id, query=query)
        return ProjectListResponse(
            items=[_to_summary(p) for p in rows],
            total=len(rows),
        )

    def get_project(self, session_id: str, project_id: str) -> ProjectResponse:
        project = self.repo.get_by_id_and_session(project_id, session_id)
        if not project:
            raise NotFoundError("Project not found.", code="project_not_found")
        return _to_response(project)

    def create_project(self, session_id: str, payload: ProjectCreate) -> ProjectResponse:
        project = self.repo.create(
            session_id=session_id,
            title=payload.title,
            description=_derive_description(payload.analysis),
            original_request=payload.original_request,
            analysis_json=payload.analysis.model_dump(mode="json"),
            is_demo=payload.is_demo,
        )
        return _to_response(project)

    def update_project(
        self,
        session_id: str,
        project_id: str,
        payload: ProjectUpdate,
    ) -> ProjectResponse:
        project = self.repo.get_by_id_and_session(project_id, session_id)
        if not project:
            raise NotFoundError("Project not found.", code="project_not_found")
        updated = self.repo.update(
            project=project,
            title=payload.title,
            description=_derive_description(payload.analysis),
            analysis_json=payload.analysis.model_dump(mode="json"),
            original_request=payload.original_request,
        )
        return _to_response(updated)

    def rename_project(self, session_id: str, project_id: str, title: str) -> ProjectResponse:
        project = self.repo.get_by_id_and_session(project_id, session_id)
        if not project:
            raise NotFoundError("Project not found.", code="project_not_found")
        updated = self.repo.rename(project=project, title=title)
        return _to_response(updated)

    def delete_project(self, session_id: str, project_id: str) -> None:
        project = self.repo.get_by_id_and_session(project_id, session_id)
        if not project:
            raise NotFoundError("Project not found.", code="project_not_found")
        self.repo.delete(project)

    def delete_all_projects(self, session_id: str) -> DeleteAllResponse:
        count = self.repo.delete_all_for_session(session_id)
        return DeleteAllResponse(deleted_count=count)
