import random
import re
import string

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_team_member
from app.errors import AppError
from app.models import Team, User
from app.schemas import MemberOut, TeamCreateIn, TeamJoinIn, TeamOut

router = APIRouter(prefix="/teams", tags=["team"])

INVITE_CODE_RE = re.compile(r"^[A-Z]{4}-[0-9]{4}$")


def _generate_invite_code(db: Session) -> str:
    for _ in range(20):
        code = "".join(random.choices(string.ascii_uppercase, k=4)) + "-" + "".join(
            random.choices(string.digits, k=4)
        )
        if db.query(Team).filter(Team.invite_code == code).first() is None:
            return code
    raise RuntimeError("초대코드 생성 재시도 초과")


@router.post("", response_model=TeamOut, status_code=status.HTTP_201_CREATED)
def create_team(
    payload: TeamCreateIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    team = Team(name=payload.name, invite_code=_generate_invite_code(db), owner_id=user.id)
    db.add(team)
    db.flush()

    user.team_id = team.id
    db.commit()
    db.refresh(team)
    return TeamOut.model_validate(team)


@router.post("/join", response_model=TeamOut)
def join_team(
    payload: TeamJoinIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not INVITE_CODE_RE.match(payload.invite_code):
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "VALIDATION_ERROR",
            "초대코드 형식이 올바르지 않습니다 (예: ABCD-1234)",
        )

    if user.team_id is not None:
        raise AppError(
            status.HTTP_409_CONFLICT, "ALREADY_IN_TEAM", "이미 팀에 소속되어 있습니다"
        )

    team = db.query(Team).filter(Team.invite_code == payload.invite_code).first()
    if team is None:
        raise AppError(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "해당 초대코드를 찾을 수 없습니다")

    user.team_id = team.id
    db.commit()
    db.refresh(team)
    return TeamOut.model_validate(team)


@router.get("/{team_id}", response_model=TeamOut)
def get_team(
    team_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_team_member),
):
    team = db.get(Team, team_id)
    if team is None:
        raise AppError(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "해당 항목을 찾을 수 없습니다")
    return TeamOut.model_validate(team)


@router.get("/{team_id}/members", response_model=list[MemberOut])
def list_members(
    team_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_team_member),
):
    team = db.get(Team, team_id)
    members = db.query(User).filter(User.team_id == team_id).order_by(User.created_at).all()
    return [
        MemberOut(
            id=m.id,
            email=m.email,
            role="owner" if m.id == team.owner_id else "member",
            created_at=m.created_at,
        )
        for m in members
    ]


@router.delete("/{team_id}/leave", status_code=status.HTTP_200_OK)
def leave_team(
    team_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_team_member),
):
    user.team_id = None
    db.commit()
    return {}
