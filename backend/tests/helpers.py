"""테스트 전용 순수 헬퍼 함수 모음 (fixture 아님)."""


def signup(client, email="user@example.com", password="password123"):
    return client.post("/auth/signup", json={"email": email, "password": password})


def login(client, email, password):
    return client.post("/auth/login", json={"email": email, "password": password})


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def signup_token(client, email="user@example.com", password="password123") -> str:
    res = signup(client, email, password)
    assert res.status_code == 201, res.text
    return res.json()["token"]


def create_team(client, token, name="Frontiers"):
    return client.post("/teams", json={"name": name}, headers=auth_headers(token))
