"""specs/kanban/spec.md 시나리오 검증."""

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


def test_create_task_success(client):
    team, leader_token, _ = _setup_team_with_member(client)
    res = client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "DB 마이그레이션 작성"},
        headers=auth_headers(leader_token),
    )
    assert res.status_code == 201
    body = res.json()
    assert body["status"] == "TODO"
    assert body["assignee_id"] is None


def test_create_task_with_assignee(client):
    team, leader_token, member_token = _setup_team_with_member(client)
    member_id = client.get("/auth/me", headers=auth_headers(member_token)).json()["id"]
    res = client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "칸반 드래그 핸들러", "assignee_id": member_id},
        headers=auth_headers(leader_token),
    )
    assert res.status_code == 201
    assert res.json()["assignee_id"] == member_id


def test_list_tasks_sorted_and_filters(client):
    team, leader_token, member_token = _setup_team_with_member(client)
    member_id = client.get("/auth/me", headers=auth_headers(member_token)).json()["id"]

    client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "첫번째"},
        headers=auth_headers(leader_token),
    )
    client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "두번째", "assignee_id": member_id},
        headers=auth_headers(leader_token),
    )

    all_tasks = client.get(
        f"/teams/{team['id']}/tasks", headers=auth_headers(leader_token)
    ).json()
    assert [t["title"] for t in all_tasks] == ["두번째", "첫번째"]  # created_at desc

    unassigned = client.get(
        f"/teams/{team['id']}/tasks?filter=unassigned", headers=auth_headers(leader_token)
    ).json()
    assert [t["title"] for t in unassigned] == ["첫번째"]

    mine = client.get(
        f"/teams/{team['id']}/tasks?filter=me", headers=auth_headers(member_token)
    ).json()
    assert [t["title"] for t in mine] == ["두번째"]


def test_get_single_task(client):
    team, leader_token, _ = _setup_team_with_member(client)
    task = client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "상세 조회 대상"},
        headers=auth_headers(leader_token),
    ).json()

    res = client.get(f"/tasks/{task['id']}", headers=auth_headers(leader_token))
    assert res.status_code == 200
    assert res.json()["title"] == "상세 조회 대상"


def test_patch_status_changes_column(client):
    team, leader_token, _ = _setup_team_with_member(client)
    task = client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "드래그 대상"},
        headers=auth_headers(leader_token),
    ).json()

    res = client.patch(
        f"/tasks/{task['id']}/status",
        json={"status": "DOING"},
        headers=auth_headers(leader_token),
    )
    assert res.status_code == 200
    assert res.json()["status"] == "DOING"


def test_put_updates_title_and_assignee(client):
    team, leader_token, member_token = _setup_team_with_member(client)
    member_id = client.get("/auth/me", headers=auth_headers(member_token)).json()["id"]
    task = client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "원래 제목"},
        headers=auth_headers(leader_token),
    ).json()

    res = client.put(
        f"/tasks/{task['id']}",
        json={"title": "수정된 제목", "assignee_id": member_id},
        headers=auth_headers(leader_token),
    )
    assert res.status_code == 200
    assert res.json()["title"] == "수정된 제목"
    assert res.json()["assignee_id"] == member_id


def test_delete_by_creator_succeeds(client):
    team, leader_token, member_token = _setup_team_with_member(client)
    task = client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "내가 만든 카드"},
        headers=auth_headers(member_token),
    ).json()

    res = client.delete(f"/tasks/{task['id']}", headers=auth_headers(member_token))
    assert res.status_code == 200


def test_delete_by_owner_on_others_task_succeeds(client):
    team, leader_token, member_token = _setup_team_with_member(client)
    task = client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "멤버가 만든 카드"},
        headers=auth_headers(member_token),
    ).json()

    # leader는 owner이므로 본인이 만들지 않은 카드도 삭제할 수 있어야 한다
    res = client.delete(f"/tasks/{task['id']}", headers=auth_headers(leader_token))
    assert res.status_code == 200


def test_delete_by_non_creator_non_owner_returns_403(client):
    team, leader_token, member_token = _setup_team_with_member(client)

    other_member_token = signup_token(client, "other-member@ex.com")
    client.post(
        "/teams/join",
        json={"invite_code": team["invite_code"]},
        headers=auth_headers(other_member_token),
    )

    task = client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "멤버가 만든 카드"},
        headers=auth_headers(member_token),
    ).json()

    res = client.delete(f"/tasks/{task['id']}", headers=auth_headers(other_member_token))
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "FORBIDDEN"
