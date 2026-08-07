from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import AppError
from app.models import Message, Task, User
from app.security import TokenExpiredError, TokenInvalidError, decode_access_token

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "TOKEN_EXPIRED", "인증이 만료되었습니다")

    try:
        user_id = decode_access_token(credentials.credentials)
    except TokenExpiredError:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "TOKEN_EXPIRED", "인증이 만료되었습니다") from None
    except TokenInvalidError:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "TOKEN_EXPIRED", "인증이 만료되었습니다") from None

    user = db.get(User, user_id)
    if user is None:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "TOKEN_EXPIRED", "인증이 만료되었습니다")
    return user


def require_team_member(team_id: int, user: User = Depends(get_current_user)) -> User:
    if user.team_id != team_id:
        raise AppError(status.HTTP_403_FORBIDDEN, "FORBIDDEN", "이 팀의 멤버가 아닙니다")
    return user


def get_task_or_404(task_id: int, db: Session) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise AppError(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "해당 항목을 찾을 수 없습니다")
    return task


def get_message_or_404(message_id: int, db: Session) -> Message:
    message = db.get(Message, message_id)
    if message is None:
        raise AppError(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "해당 항목을 찾을 수 없습니다")
    return message
