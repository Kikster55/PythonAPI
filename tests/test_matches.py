from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient

CreateTeam = Callable[..., int]
CreateMatch = Callable[..., dict[str, Any]]


@pytest.fixture
def teams(create_team: CreateTeam) -> tuple[int, int, int]:
    return create_team("Alpha"), create_team("Bravo"), create_team("Charlie")


def test_create_fixture_then_record_result(client: TestClient, teams: tuple[int, ...]) -> None:
    home, away, _ = teams
    payload = {"home_team_id": home, "away_team_id": away, "match_date": "2026-09-12"}

    created = client.post("/matches", json=payload)
    assert created.status_code == 201
    match = created.json()
    assert match["played"] is False
    assert match["home_goals"] is None
    assert match["home_team"] == {"id": home, "name": "Alpha"}
    assert match["away_team"] == {"id": away, "name": "Bravo"}

    updated = client.put(
        f"/matches/{match['id']}", json={**payload, "home_goals": 2, "away_goals": 1}
    )
    assert updated.status_code == 200
    assert updated.json() == {**match, "home_goals": 2, "away_goals": 1, "played": True}


def test_get_and_delete_match(
    client: TestClient, teams: tuple[int, ...], create_match: CreateMatch
) -> None:
    match = create_match(teams[0], teams[1], score=(1, 1))
    assert client.get(f"/matches/{match['id']}").json() == match

    assert client.delete(f"/matches/{match['id']}").status_code == 204
    assert client.get(f"/matches/{match['id']}").status_code == 404


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_unknown_match_returns_404(client: TestClient, teams: tuple[int, ...], method: str) -> None:
    body = {"home_team_id": teams[0], "away_team_id": teams[1], "match_date": "2026-09-12"}
    kwargs = {"json": body} if method == "put" else {}
    response = client.request(method, "/matches/999", **kwargs)
    assert response.status_code == 404
    assert response.json() == {"detail": "Match 999 not found"}


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"away_team_id": "HOME"}, "cannot play against itself"),
        ({"home_goals": -1, "away_goals": 0}, "greater than or equal to 0"),
        ({"home_goals": 2}, "both home_goals and away_goals"),
        ({"match_date": "not-a-date"}, "valid date"),
    ],
)
def test_invalid_match_is_rejected(
    client: TestClient, teams: tuple[int, ...], overrides: dict[str, Any], message: str
) -> None:
    payload = {"home_team_id": teams[0], "away_team_id": teams[1], "match_date": "2026-09-12"}
    payload |= {k: teams[0] if v == "HOME" else v for k, v in overrides.items()}

    response = client.post("/matches", json=payload)
    assert response.status_code == 422
    assert message in response.text


def test_unknown_team_in_body_is_rejected(client: TestClient, teams: tuple[int, ...]) -> None:
    payload = {"home_team_id": teams[0], "away_team_id": 999, "match_date": "2026-09-12"}
    response = client.post("/matches", json=payload)
    assert response.status_code == 422
    assert response.json() == {"detail": "Unknown team id(s): 999"}


def test_filter_by_team_and_played(
    client: TestClient, teams: tuple[int, int, int], create_match: CreateMatch
) -> None:
    a, b, c = teams
    create_match(a, b, score=(1, 0))
    create_match(b, c, score=(2, 2))
    create_match(c, a)  # upcoming

    def total(**params: Any) -> int:
        return client.get("/matches", params=params).json()["total"]

    assert total() == 3
    assert total(team_id=a) == 2
    assert total(played=True) == 2
    assert total(played=False) == 1
    assert total(team_id=a, played=False) == 1


def test_pagination(client: TestClient, teams: tuple[int, ...], create_match: CreateMatch) -> None:
    for day in range(1, 6):
        create_match(teams[0], teams[1], match_date=f"2026-09-0{day}")

    page = client.get("/matches", params={"limit": 2, "offset": 2}).json()
    assert page["total"] == 5
    assert (page["limit"], page["offset"]) == (2, 2)
    # Ordered by date, so offset 2 starts at the third match day.
    assert [m["match_date"] for m in page["items"]] == ["2026-09-03", "2026-09-04"]


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_invalid_pagination_is_rejected(client: TestClient, params: dict[str, int]) -> None:
    assert client.get("/matches", params=params).status_code == 422
