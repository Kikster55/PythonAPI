from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from seed import seed

CreateTeam = Callable[..., int]
CreateMatch = Callable[..., dict[str, Any]]


def test_standings_endpoint_uses_only_played_matches(
    client: TestClient, create_team: CreateTeam, create_match: CreateMatch
) -> None:
    a, b, c = create_team("Alpha"), create_team("Bravo"), create_team("Charlie")
    create_match(a, b, score=(2, 0))
    create_match(b, c, score=(1, 1))
    create_match(c, a)  # not played: must not count

    response = client.get("/standings")
    assert response.status_code == 200
    table = response.json()

    # Bravo and Charlie both have 1 point; Charlie's goal difference (0) beats Bravo's (-2).
    assert [row["team_name"] for row in table] == ["Alpha", "Charlie", "Bravo"]
    assert table[0] == {
        "position": 1,
        "team_id": a,
        "team_name": "Alpha",
        "played": 1,
        "won": 1,
        "drawn": 0,
        "lost": 0,
        "goals_for": 2,
        "goals_against": 0,
        "goal_difference": 2,
        "points": 3,
    }
    assert table[1]["played"] == 1  # Charlie's upcoming match is ignored


def test_recording_a_result_updates_the_table(
    client: TestClient, create_team: CreateTeam, create_match: CreateMatch
) -> None:
    a, b = create_team("Alpha"), create_team("Bravo")
    match = create_match(a, b)
    assert all(row["points"] == 0 for row in client.get("/standings").json())

    client.put(
        f"/matches/{match['id']}",
        json={
            "home_team_id": a,
            "away_team_id": b,
            "match_date": match["match_date"],
            "home_goals": 0,
            "away_goals": 3,
        },
    )
    leader = client.get("/standings").json()[0]
    assert (leader["team_name"], leader["points"]) == ("Bravo", 3)


def test_seed_is_idempotent(db_session: Session, client: TestClient) -> None:
    first = seed(db_session)
    second = seed(db_session)

    assert first == (6, 12)
    assert second == (6, 0)
    assert len(client.get("/teams").json()) == 6
    assert client.get("/matches").json()["total"] == 12
