"""specs/auth/spec.md 시나리오 검증."""

from datetime import datetime, timedelta, timezone

from jose import jwt

from app.config import settings
from tests.helpers import auth_headers, login, signup, signup_token


def test_signup_success_returns_201_and_token(client):
    res = signup(client, "leader@ex.com", "password123")
    assert res.status_code == 201
    body = res.json()
    assert "token" in body
    assert body["user"]["email"] == "leader@ex.com"
    assert body["user"]["team_id"] is None


def test_signup_invalid_email_format_returns_400(client):
    res = signup(client, "not-an-email", "password123")
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_signup_short_password_returns_400(client):
    res = signup(client, "user@ex.com", "short1")
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_signup_duplicate_email_returns_409(client):
    signup(client, "dup@ex.com", "password123")
    res = signup(client, "dup@ex.com", "password123")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "EMAIL_TAKEN"


def test_login_success_returns_200_and_jwt(client):
    signup(client, "user@ex.com", "password123")
    res = login(client, "user@ex.com", "password123")
    assert res.status_code == 200
    body = res.json()
    assert body["token"]
    assert body["user"]["team_id"] is None


def test_login_wrong_password_returns_401_generic_message(client):
    signup(client, "user@ex.com", "password123")
    res = login(client, "user@ex.com", "wrong-password")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_unknown_email_returns_same_401_code(client):
    res = login(client, "nobody@ex.com", "password123")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_expired_token_returns_401_token_expired(client):
    signup(client, "user@ex.com", "password123")
    past = datetime.now(timezone.utc) - timedelta(hours=1)
    expired_token = jwt.encode(
        {"sub": "1", "iat": past - timedelta(hours=1), "exp": past},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    res = client.get("/auth/me", headers=auth_headers(expired_token))
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "TOKEN_EXPIRED"


def test_missing_token_returns_401(client):
    res = client.get("/auth/me")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "TOKEN_EXPIRED"


def test_logout_is_stateless_200(client):
    token = signup_token(client, "user@ex.com", "password123")
    res = client.post("/auth/logout", headers=auth_headers(token))
    assert res.status_code == 200

    # 서버는 토큰을 무효화하지 않으므로 로그아웃 후에도 같은 토큰이 유효해야 한다
    res2 = client.get("/auth/me", headers=auth_headers(token))
    assert res2.status_code == 200


def test_me_returns_current_user(client):
    token = signup_token(client, "user@ex.com", "password123")
    res = client.get("/auth/me", headers=auth_headers(token))
    assert res.status_code == 200
    assert res.json()["email"] == "user@ex.com"
