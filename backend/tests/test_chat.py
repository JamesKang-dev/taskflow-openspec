"""specs/chat/spec.md 시나리오 검증."""

import time

from tests.helpers import auth_headers, create_team, signup_token


def _setup_team_with_member(client):
    leader_token = signup_token(client, "leader@ex.com")
    team = create_team(client, leader_token, "Frontiers").json()
    member_token = signup_token(client, "member@ex.com")
    client.post(
        "/teams/join",
        json={"invite_code": team["invite_code"]},
        headers=auth_headers(member_token),
    )
    return team, leader_token, member_token


def test_send_message_success(client):
    team, leader_token, _ = _setup_team_with_member(client)
    res = client.post(
        f"/teams/{team['id']}/messages",
        json={"content": "오늘 DOING 컬럼 비워둘 수 있을까요?"},
        headers=auth_headers(leader_token),
    )
    assert res.status_code == 201
    assert res.json()["content"] == "오늘 DOING 컬럼 비워둘 수 있을까요?"


def test_send_message_over_1000_chars_returns_400_too_long(client):
    team, leader_token, _ = _setup_team_with_member(client)
    res = client.post(
        f"/teams/{team['id']}/messages",
        json={"content": "a" * 1001},
        headers=auth_headers(leader_token),
    )
    assert res.status_code == 400
    body = res.json()
    assert body["error"]["code"] == "TOO_LONG"
    assert body["error"]["meta"]["limit"] == 1000
    assert body["error"]["meta"]["actual"] == 1001


def test_send_message_exactly_1000_chars_succeeds(client):
    team, leader_token, _ = _setup_team_with_member(client)
    res = client.post(
        f"/teams/{team['id']}/messages",
        json={"content": "a" * 1000},
        headers=auth_headers(leader_token),
    )
    assert res.status_code == 201


def test_list_messages_returns_time_order(client):
    team, leader_token, member_token = _setup_team_with_member(client)
    client.post(
        f"/teams/{team['id']}/messages",
        json={"content": "첫 메시지"},
        headers=auth_headers(leader_token),
    )
    client.post(
        f"/teams/{team['id']}/messages",
        json={"content": "두번째 메시지"},
        headers=auth_headers(member_token),
    )

    res = client.get(f"/teams/{team['id']}/messages", headers=auth_headers(leader_token))
    assert res.status_code == 200
    contents = [m["content"] for m in res.json()]
    assert contents == ["첫 메시지", "두번째 메시지"]


def test_poll_with_since_returns_only_newer_messages(client):
    team, leader_token, _ = _setup_team_with_member(client)
    first = client.post(
        f"/teams/{team['id']}/messages",
        json={"content": "첫 메시지"},
        headers=auth_headers(leader_token),
    ).json()
    time.sleep(0.01)  # SQLite datetime 컬럼 해상도 이슈로 두 레코드의 created_at을 확실히 분리
    client.post(
        f"/teams/{team['id']}/messages",
        json={"content": "두번째 메시지"},
        headers=auth_headers(leader_token),
    )

    res = client.get(
        f"/teams/{team['id']}/messages",
        params={"since": first["created_at"]},
        headers=auth_headers(leader_token),
    )
    assert res.status_code == 200
    contents = [m["content"] for m in res.json()]
    assert contents == ["두번째 메시지"]


def test_delete_own_message_succeeds(client):
    team, leader_token, _ = _setup_team_with_member(client)
    message = client.post(
        f"/teams/{team['id']}/messages",
        json={"content": "삭제할 메시지"},
        headers=auth_headers(leader_token),
    ).json()

    res = client.delete(f"/messages/{message['id']}", headers=auth_headers(leader_token))
    assert res.status_code == 200


def test_owner_cannot_delete_others_message_returns_403(client):
    team, leader_token, member_token = _setup_team_with_member(client)
    message = client.post(
        f"/teams/{team['id']}/messages",
        json={"content": "멤버 메시지"},
        headers=auth_headers(member_token),
    ).json()

    # owner(leader)라도 타인의 메시지는 삭제할 수 없어야 한다
    res = client.delete(f"/messages/{message['id']}", headers=auth_headers(leader_token))
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "NOT_OWNER"
