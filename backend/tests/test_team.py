"""specs/team/spec.md 시나리오 검증."""

from tests.helpers import auth_headers, create_team, signup_token


def test_create_team_success(client):
    token = signup_token(client, "leader@ex.com")
    res = create_team(client, token, "Frontiers")
    assert res.status_code == 201
    body = res.json()
    assert body["name"] == "Frontiers"
    assert body["owner_id"] is not None

    me = client.get("/auth/me", headers=auth_headers(token)).json()
    assert me["team_id"] == body["id"]


def test_create_team_invalid_name_returns_400(client):
    token = signup_token(client, "leader@ex.com")
    res = create_team(client, token, "")
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_join_team_success(client):
    leader_token = signup_token(client, "leader@ex.com")
    team = create_team(client, leader_token, "Frontiers").json()

    member_token = signup_token(client, "member@ex.com")
    res = client.post(
        "/teams/join",
        json={"invite_code": team["invite_code"]},
        headers=auth_headers(member_token),
    )
    assert res.status_code == 200
    assert res.json()["id"] == team["id"]


def test_join_team_invalid_format_returns_400(client):
    token = signup_token(client, "user@ex.com")
    res = client.post(
        "/teams/join", json={"invite_code": "bad-code"}, headers=auth_headers(token)
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_join_team_not_found_returns_404(client):
    token = signup_token(client, "user@ex.com")
    res = client.post(
        "/teams/join", json={"invite_code": "ZZZZ-9999"}, headers=auth_headers(token)
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "NOT_FOUND"


def test_join_team_already_in_team_returns_409(client):
    leader_token = signup_token(client, "leader@ex.com")
    team = create_team(client, leader_token, "Frontiers").json()

    other_leader_token = signup_token(client, "other@ex.com")
    other_team = create_team(client, other_leader_token, "Other").json()

    res = client.post(
        "/teams/join",
        json={"invite_code": other_team["invite_code"]},
        headers=auth_headers(leader_token),
    )
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "ALREADY_IN_TEAM"
    # 자기 팀에 다시 합류를 시도해도 동일하게 거부되어야 한다
    res2 = client.post(
        "/teams/join",
        json={"invite_code": team["invite_code"]},
        headers=auth_headers(leader_token),
    )
    assert res2.status_code == 409


def test_list_members_shows_owner_and_member_roles(client):
    leader_token = signup_token(client, "leader@ex.com")
    team = create_team(client, leader_token, "Frontiers").json()

    member_token = signup_token(client, "member@ex.com")
    client.post(
        "/teams/join",
        json={"invite_code": team["invite_code"]},
        headers=auth_headers(member_token),
    )

    res = client.get(f"/teams/{team['id']}/members", headers=auth_headers(leader_token))
    assert res.status_code == 200
    roles = {m["email"]: m["role"] for m in res.json()}
    assert roles["leader@ex.com"] == "owner"
    assert roles["member@ex.com"] == "member"


def test_leave_team_clears_team_id(client):
    leader_token = signup_token(client, "leader@ex.com")
    team = create_team(client, leader_token, "Frontiers").json()

    res = client.delete(f"/teams/{team['id']}/leave", headers=auth_headers(leader_token))
    assert res.status_code == 200

    me = client.get("/auth/me", headers=auth_headers(leader_token)).json()
    assert me["team_id"] is None


def test_non_member_access_returns_403(client):
    leader_token = signup_token(client, "leader@ex.com")
    team = create_team(client, leader_token, "Frontiers").json()

    outsider_token = signup_token(client, "outsider@ex.com")
    res = client.get(f"/teams/{team['id']}/members", headers=auth_headers(outsider_token))
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "FORBIDDEN"


def test_teamless_user_access_returns_403(client):
    leader_token = signup_token(client, "leader@ex.com")
    team = create_team(client, leader_token, "Frontiers").json()

    teamless_token = signup_token(client, "teamless@ex.com")
    res = client.get(f"/teams/{team['id']}", headers=auth_headers(teamless_token))
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "FORBIDDEN"
