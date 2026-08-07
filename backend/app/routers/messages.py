from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_message_or_404, require_team_member
from app.errors import AppError
from app.models import Message, User
from app.schemas import MessageCreateIn, MessageOut

router = APIRouter(tags=["chat"])


@router.post(
    "/teams/{team_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED
)
def send_message(
    team_id: int,
    payload: MessageCreateIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_team_member),
):
    # Pydantic max_length=1000 already rejects longer input as VALIDATION_ERROR;
    # 명시적으로 TOO_LONG 코드가 필요하므로 여기서 재검증한다 (design.md 에러 표준)
    if len(payload.content) > 1000:
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "TOO_LONG",
            "메시지는 1000자 이내로 입력하세요",
            {"limit": 1000, "actual": len(payload.content)},
        )

    message = Message(team_id=team_id, user_id=user.id, content=payload.content)
    db.add(message)
    db.commit()
    db.refresh(message)
    return MessageOut.model_validate(message)


@router.get("/teams/{team_id}/messages", response_model=list[MessageOut])
def list_messages(
    team_id: int,
    since: datetime | None = Query(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_team_member),
):
    query = db.query(Message).filter(Message.team_id == team_id)
    if since is not None:
        if since.tzinfo is not None:
            since = since.astimezone(timezone.utc).replace(tzinfo=None)
        query = query.filter(Message.created_at > since)
    messages = query.order_by(Message.created_at.asc()).all()
    return [MessageOut.model_validate(m) for m in messages]


@router.delete("/messages/{message_id}", status_code=status.HTTP_200_OK)
def delete_message(
    message_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    message = get_message_or_404(message_id, db)
    if message.user_id != user.id:
        raise AppError(
            status.HTTP_403_FORBIDDEN, "NOT_OWNER", "본인 메시지만 삭제 가능"
        )
    db.delete(message)
    db.commit()
    return {}
