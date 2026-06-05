"""Task routes. All require a valid JWT."""
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import get_current_user
from app.crud import projects as projects_crud
from app.crud import tasks as tasks_crud
from app.crud import users as users_crud
from app.db import get_db
from app.models.task import TaskCreate, TaskOut, TaskStatus, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


async def _validate_project(db, project_id: str) -> None:
    if not ObjectId.is_valid(project_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid project_id: {project_id}",
        )
    if await projects_crud.get_by_id(db, project_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project not found: {project_id}",
        )


async def _validate_assignee(db, assignee: str) -> None:
    if not ObjectId.is_valid(assignee):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid assignee id: {assignee}",
        )
    if await users_crud.get_by_id(db, assignee) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assignee user not found: {assignee}",
        )


@router.post(
    "",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a task",
)
async def create_task(
    payload: TaskCreate,
    current_user: dict = Depends(get_current_user),
) -> TaskOut:
    db = get_db()
    await _validate_project(db, payload.project_id)
    if payload.assignee:
        await _validate_assignee(db, payload.assignee)

    task = await tasks_crud.create(db, payload, created_by=current_user["_id"])
    return TaskOut(**task)


@router.get("", response_model=list[TaskOut], summary="List/filter tasks")
async def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    assignee: str | None = Query(default=None),
    due_date: datetime | None = Query(default=None),
    project_id: str | None = Query(default=None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
) -> list[TaskOut]:
    db = get_db()
    tasks = await tasks_crud.list_filtered(
        db,
        status=status_filter.value if status_filter else None,
        assignee=assignee,
        due_date=due_date,
        project_id=project_id,
        skip=skip,
        limit=limit,
    )
    return [TaskOut(**t) for t in tasks]


@router.get("/{task_id}", response_model=TaskOut, summary="Get one task")
async def get_task(
    task_id: str,
    current_user: dict = Depends(get_current_user),
) -> TaskOut:
    db = get_db()
    task = await tasks_crud.get_by_id(db, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return TaskOut(**task)


@router.put("/{task_id}", response_model=TaskOut, summary="Update a task")
async def update_task(
    task_id: str,
    payload: TaskUpdate,
    current_user: dict = Depends(get_current_user),
) -> TaskOut:
    db = get_db()
    existing = await tasks_crud.get_by_id(db, task_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )

    # Only the explicitly provided fields are touched.
    changes_in = payload.model_dump(exclude_unset=True)

    if "project_id" in changes_in and changes_in["project_id"] is not None:
        await _validate_project(db, changes_in["project_id"])
    if "assignee" in changes_in and changes_in["assignee"] is not None:
        await _validate_assignee(db, changes_in["assignee"])

    now = datetime.now(timezone.utc)
    changes: dict = {}
    activity: list[dict] = []

    for field, value in changes_in.items():
        if field == "status" and value is not None:
            new_status = value.value if isinstance(value, TaskStatus) else value
            changes["status"] = new_status
            if new_status != existing.get("status"):
                activity.append(
                    {
                        "action": "status_changed",
                        "detail": f"{existing.get('status')} -> {new_status}",
                        "by": current_user["_id"],
                        "at": now,
                    }
                )
        elif field == "project_id" and value is not None:
            changes["project_id"] = ObjectId(value)
            activity.append(
                {"action": "updated", "detail": "project_id changed",
                 "by": current_user["_id"], "at": now}
            )
        elif field == "assignee":
            changes["assignee"] = ObjectId(value) if value else None
            activity.append(
                {"action": "updated", "detail": "assignee changed",
                 "by": current_user["_id"], "at": now}
            )
        else:
            changes[field] = value
            activity.append(
                {"action": "updated", "detail": f"{field} changed",
                 "by": current_user["_id"], "at": now}
            )

    task = await tasks_crud.update(db, task_id, changes, activity)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return TaskOut(**task)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task",
)
async def delete_task(
    task_id: str,
    current_user: dict = Depends(get_current_user),
) -> None:
    db = get_db()
    deleted = await tasks_crud.delete(db, task_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    return None
