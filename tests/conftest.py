from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db, make_engine
from app.main import app


@pytest.fixture
def db_session() -> Iterator[Session]:
    # StaticPool keeps one connection, so the in-memory DB survives across sessions.
    engine = make_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with testing_session() as session:
        yield session
    engine.dispose()


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db_session
    # Not used as a context manager on purpose: that would run the lifespan
    # hook and create the real SQLite file.
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def create_team(client: TestClient) -> Callable[..., int]:
    def _create(name: str, city: str | None = None) -> int:
        response = client.post("/teams", json={"name": name, "city": city})
        assert response.status_code == 201, response.text
        return response.json()["id"]

    return _create


@pytest.fixture
def create_match(client: TestClient) -> Callable[..., dict[str, Any]]:
    def _create(
        home: int,
        away: int,
        score: tuple[int, int] | None = None,
        match_date: str = "2026-09-12",
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "home_team_id": home,
            "away_team_id": away,
            "match_date": match_date,
        }
        if score is not None:
            payload |= {"home_goals": score[0], "away_goals": score[1]}
        response = client.post("/matches", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _create
