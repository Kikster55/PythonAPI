from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import matches, standings, teams
from app.schemas import HealthResponse

TAGS_METADATA = [
    {"name": "health", "description": "Service liveness."},
    {"name": "teams", "description": "Clubs taking part in the league."},
    {
        "name": "matches",
        "description": "Fixtures and results. A match without a score is not played yet.",
    },
    {"name": "standings", "description": "League table derived from played matches."},
]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # No migrations by design: the schema is created on startup.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Football League API",
    version="1.0.0",
    summary="Teams, fixtures and an automatically computed league table "
    "for a recreational football league.",
    openapi_tags=TAGS_METADATA,
    lifespan=lifespan,
)

app.include_router(teams.router)
app.include_router(matches.router)
app.include_router(standings.router)


@app.get("/health", response_model=HealthResponse, tags=["health"], summary="Health check")
def health() -> HealthResponse:
    return HealthResponse(status="ok")
