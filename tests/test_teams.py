from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_get_team(client: TestClient) -> None:
    created = client.post("/teams", json={"name": "Lokomotiva Sesvete", "city": "Zagreb"})
    assert created.status_code == 201
    team = created.json()

    fetched = client.get(f"/teams/{team['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == team
