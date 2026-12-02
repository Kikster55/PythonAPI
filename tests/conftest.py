from collections.abc import Iterator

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
