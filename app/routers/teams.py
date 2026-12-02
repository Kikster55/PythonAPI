from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Match, Team
from app.schemas import ErrorResponse, TeamCreate, TeamRead, TeamUpdate

router = APIRouter(prefix="/teams", tags=["teams"])

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Team not found"}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Conflict with existing data"}}


def get_team_or_404(db: Session, team_id: int) -> Team:
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Team {team_id} not found")
    return team


def ensure_unique_name(db: Session, name: str, exclude_id: int | None = None) -> None:
    # Case-insensitive, so "NK Zagreb" and "nk zagreb" cannot coexist.
    query = select(Team.id).where(func.lower(Team.name) == name.lower())
    if exclude_id is not None:
        query = query.where(Team.id != exclude_id)
    if db.scalar(query) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Team name '{name}' is already taken")


@router.get("", response_model=list[TeamRead], summary="List all teams")
def list_teams(db: Session = Depends(get_db)) -> list[Team]:
    return list(db.scalars(select(Team).order_by(Team.name)))


@router.post(
    "",
    response_model=TeamRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a team",
    responses=CONFLICT,
)
def create_team(payload: TeamCreate, db: Session = Depends(get_db)) -> Team:
    ensure_unique_name(db, payload.name)
    team = Team(**payload.model_dump())
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


@router.get("/{team_id}", response_model=TeamRead, summary="Get a team", responses=NOT_FOUND)
def get_team(team_id: int, db: Session = Depends(get_db)) -> Team:
    return get_team_or_404(db, team_id)


@router.put(
    "/{team_id}",
    response_model=TeamRead,
    summary="Replace a team",
    responses={**NOT_FOUND, **CONFLICT},
)
def update_team(team_id: int, payload: TeamUpdate, db: Session = Depends(get_db)) -> Team:
    team = get_team_or_404(db, team_id)
    ensure_unique_name(db, payload.name, exclude_id=team_id)
    for field, value in payload.model_dump().items():
        setattr(team, field, value)
    db.commit()
    db.refresh(team)
    return team


@router.delete(
    "/{team_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a team",
    responses={**NOT_FOUND, **CONFLICT},
)
def delete_team(team_id: int, db: Session = Depends(get_db)) -> None:
    team = get_team_or_404(db, team_id)
    has_matches = db.scalar(
        select(Match.id)
        .where(or_(Match.home_team_id == team_id, Match.away_team_id == team_id))
        .limit(1)
    )
    if has_matches is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Team {team_id} has matches and cannot be deleted; delete its matches first",
        )
    db.delete(team)
    db.commit()
