"""Project routes. All require a valid JWT."""
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import get_current_user
from app.crud import projects as projects_crud
from app.crud import users as users_crud
from app.db import get_db
from app.models.project import ProjectCreate, ProjectOut

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project",
)
async def create_project(
    payload: ProjectCreate,
    current_user: dict = Depends(get_current_user),
) -> ProjectOut:
    db = get_db()

    # Validate that every supplied member id is a real user.
    member_ids: list[ObjectId] = []
    for member in payload.members:
        if not ObjectId.is_valid(member):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid member id: {member}",
            )
        if await users_crud.get_by_id(db, member) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Member user not found: {member}",
            )
        member_ids.append(ObjectId(member))

    project = await projects_crud.create(
        db, payload, owner_id=current_user["_id"], member_ids=member_ids
    )
    return ProjectOut(**project)


@router.get("", response_model=list[ProjectOut], summary="List projects (paginated)")
async def list_projects(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
) -> list[ProjectOut]:
    db = get_db()
    projects = await projects_crud.list_all(db, skip=skip, limit=limit)
    return [ProjectOut(**p) for p in projects]


@router.get("/{project_id}", response_model=ProjectOut, summary="Get one project")
async def get_project(
    project_id: str,
    current_user: dict = Depends(get_current_user),
) -> ProjectOut:
    db = get_db()
    project = await projects_crud.get_by_id(db, project_id)
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return ProjectOut(**project)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project",
)
async def delete_project(
    project_id: str,
    current_user: dict = Depends(get_current_user),
) -> None:
    db = get_db()
    deleted = await projects_crud.delete(db, project_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return None
