from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

CreateTeam = Callable[..., int]
CreateMatch = Callable[..., dict[str, Any]]


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_get_team(client: TestClient) -> None:
    created = client.post("/teams", json={"name": "  Kvart United ", "city": "Rijeka"})
    assert created.status_code == 201
    team = created.json()
    assert team == {"id": team["id"], "name": "Kvart United", "city": "Rijeka"}

    fetched = client.get(f"/teams/{team['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == team


def test_list_teams_sorted_by_name(client: TestClient, create_team: CreateTeam) -> None:
    for name in ["Zelena Dolina", "Lipa Rovers", "Plavi Sokoli"]:
        create_team(name)

    names = [t["name"] for t in client.get("/teams").json()]
    assert names == ["Lipa Rovers", "Plavi Sokoli", "Zelena Dolina"]


def test_duplicate_name_is_conflict_case_insensitive(
    client: TestClient, create_team: CreateTeam
) -> None:
    create_team("Savski Vukovi")
    response = client.post("/teams", json={"name": "savski vukovi"})
    assert response.status_code == 409
    assert "already taken" in response.json()["detail"]


@pytest.mark.parametrize("name", ["", " ", "X", "A" * 51])
def test_invalid_team_name_is_rejected(client: TestClient, name: str) -> None:
    assert client.post("/teams", json={"name": name}).status_code == 422


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_unknown_team_returns_404(client: TestClient, method: str) -> None:
    kwargs = {"json": {"name": "Ghost FC"}} if method == "put" else {}
    response = client.request(method, "/teams/999", **kwargs)
    assert response.status_code == 404
    assert response.json() == {"detail": "Team 999 not found"}


def test_update_team(client: TestClient, create_team: CreateTeam) -> None:
    team_id = create_team("Stari Most", "Karlovac")
    response = client.put(f"/teams/{team_id}", json={"name": "Stari Most FC", "city": None})
    assert response.status_code == 200
    assert response.json() == {"id": team_id, "name": "Stari Most FC", "city": None}


def test_update_keeping_own_name_is_allowed(client: TestClient, create_team: CreateTeam) -> None:
    team_id = create_team("Plavi Sokoli", "Split")
    response = client.put(f"/teams/{team_id}", json={"name": "Plavi Sokoli", "city": "Solin"})
    assert response.status_code == 200


def test_update_to_taken_name_is_conflict(client: TestClient, create_team: CreateTeam) -> None:
    create_team("Plavi Sokoli")
    other = create_team("Kvart United")
    assert client.put(f"/teams/{other}", json={"name": "Plavi Sokoli"}).status_code == 409


def test_delete_team(client: TestClient, create_team: CreateTeam) -> None:
    team_id = create_team("Lipa Rovers")
    assert client.delete(f"/teams/{team_id}").status_code == 204
    assert client.get(f"/teams/{team_id}").status_code == 404


def test_cannot_delete_team_with_matches(
    client: TestClient, create_team: CreateTeam, create_match: CreateMatch
) -> None:
    home, away = create_team("Home FC"), create_team("Away FC")
    create_match(home, away)

    response = client.delete(f"/teams/{away}")
    assert response.status_code == 409
    assert client.get(f"/teams/{away}").status_code == 200
