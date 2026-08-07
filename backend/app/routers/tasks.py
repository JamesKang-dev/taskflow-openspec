from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_task_or_404, require_team_member
from app.errors import AppError
from app.models import Task, Team, User
from app.schemas import TaskCreateIn, TaskOut, TaskStatusIn, TaskUpdateIn

router = APIRouter(tags=["kanban"])


def _require_same_team(task: Task, user: User) -> None:
    if task.team_id != user.team_id:
        raise AppError(status.HTTP_403_FORBIDDEN, "FORBIDDEN", "이 팀의 멤버가 아닙니다")


@router.post(
    "/teams/{team_id}/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED
)
def create_task(
    team_id: int,
    payload: TaskCreateIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_team_member),
):
    task = Task(
        team_id=team_id,
        title=payload.title,
        status="TODO",
        creator_id=user.id,
        assignee_id=payload.assignee_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return TaskOut.model_validate(task)


@router.get("/teams/{team_id}/tasks", response_model=list[TaskOut])
def list_tasks(
    team_id: int,
    filter: Literal["all", "me", "unassigned"] = Query("all"),
    db: Session = Depends(get_db),
    user: User = Depends(require_team_member),
):
    query = db.query(Task).filter(Task.team_id == team_id)
    if filter == "me":
        query = query.filter(Task.assignee_id == user.id)
    elif filter == "unassigned":
        query = query.filter(Task.assignee_id.is_(None))
    tasks = query.order_by(Task.created_at.desc()).all()
    return [TaskOut.model_validate(t) for t in tasks]


@router.get("/tasks/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = get_task_or_404(task_id, db)
    _require_same_team(task, user)
    return TaskOut.model_validate(task)


@router.put("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdateIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = get_task_or_404(task_id, db)
    _require_same_team(task, user)
    task.title = payload.title
    task.assignee_id = payload.assignee_id
    db.commit()
    db.refresh(task)
    return TaskOut.model_validate(task)


@router.patch("/tasks/{task_id}/status", response_model=TaskOut)
def update_task_status(
    task_id: int,
    payload: TaskStatusIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = get_task_or_404(task_id, db)
    _require_same_team(task, user)
    task.status = payload.status
    db.commit()
    db.refresh(task)
    return TaskOut.model_validate(task)


@router.delete("/tasks/{task_id}", status_code=status.HTTP_200_OK)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = get_task_or_404(task_id, db)
    _require_same_team(task, user)

    team = db.get(Team, task.team_id)
    is_creator = task.creator_id == user.id
    is_owner = team is not None and team.owner_id == user.id
    if not (is_creator or is_owner):
        raise AppError(status.HTTP_403_FORBIDDEN, "FORBIDDEN", "권한이 없습니다")

    db.delete(task)
    db.commit()
    return {}
