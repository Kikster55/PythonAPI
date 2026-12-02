from fastapi.testclient import TestClient


def make_team(client: TestClient, name: str) -> int:
    return client.post("/teams", json={"name": name}).json()["id"]


def test_create_match_and_record_result(client: TestClient) -> None:
    home, away = make_team(client, "Home FC"), make_team(client, "Away FC")
    payload = {"home_team_id": home, "away_team_id": away, "match_date": "2026-09-12"}

    created = client.post("/matches", json=payload)
    assert created.status_code == 201
    match = created.json()
    assert match["played"] is False
    assert match["home_team"] == {"id": home, "name": "Home FC"}

    updated = client.put(
        f"/matches/{match['id']}", json={**payload, "home_goals": 2, "away_goals": 1}
    )
    assert updated.status_code == 200
    assert updated.json()["played"] is True
