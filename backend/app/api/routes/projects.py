from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_or_create_session, require_csrf
from app.core.database import get_db
from app.schemas.project import (
    DeleteAllResponse,
    ProjectCreate,
    ProjectListResponse,
    ProjectRename,
    ProjectResponse,
    ProjectUpdate,
)
from app.services.project_service import ProjectService
from app.services.session_service import ResolvedSession

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=ProjectListResponse)
def list_projects(
    q: str | None = Query(default=None, max_length=200),
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
) -> ProjectListResponse:
    return ProjectService(db).list_projects(resolved.user_session.id, query=q)


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_csrf)],
)
def create_project(
    payload: ProjectCreate,
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    return ProjectService(db).create_project(resolved.user_session.id, payload)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    return ProjectService(db).get_project(resolved.user_session.id, project_id)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    dependencies=[Depends(require_csrf)],
)
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    return ProjectService(db).update_project(resolved.user_session.id, project_id, payload)


@router.patch(
    "/{project_id}/rename",
    response_model=ProjectResponse,
    dependencies=[Depends(require_csrf)],
)
def rename_project(
    project_id: str,
    payload: ProjectRename,
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    return ProjectService(db).rename_project(resolved.user_session.id, project_id, payload.title)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_csrf)],
)
def delete_project(
    project_id: str,
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
) -> Response:
    ProjectService(db).delete_project(resolved.user_session.id, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "",
    response_model=DeleteAllResponse,
    dependencies=[Depends(require_csrf)],
)
def delete_all_projects(
    resolved: ResolvedSession = Depends(get_or_create_session),
    db: Session = Depends(get_db),
) -> DeleteAllResponse:
    return ProjectService(db).delete_all_projects(resolved.user_session.id)
