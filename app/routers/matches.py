from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Match, Team
from app.schemas import ErrorResponse, MatchCreate, MatchPage, MatchRead, MatchUpdate

router = APIRouter(prefix="/matches", tags=["matches"])

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Match not found"}}
UNKNOWN_TEAM = {422: {"description": "Validation error or unknown team id"}}


def get_match_or_404(db: Session, match_id: int) -> Match:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Match {match_id} not found")
    return match


def ensure_teams_exist(db: Session, *team_ids: int) -> None:
    # A bad id in the request body is a validation problem (422), not a missing resource.
    found = set(db.scalars(select(Team.id).where(Team.id.in_(team_ids))))
    missing = sorted(set(team_ids) - found)
    if missing:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Unknown team id(s): {', '.join(map(str, missing))}",
        )


def filtered_matches(team_id: int | None, played: bool | None) -> Select[tuple[Match]]:
    query = select(Match)
    if team_id is not None:
        query = query.where(or_(Match.home_team_id == team_id, Match.away_team_id == team_id))
    if played is not None:
        query = query.where(Match.home_goals.is_not(None) if played else Match.home_goals.is_(None))
    return query


@router.get("", response_model=MatchPage, summary="List matches")
def list_matches(
    team_id: int | None = Query(None, description="Only matches involving this team."),
    played: bool | None = Query(None, description="true = has a result, false = upcoming."),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> MatchPage:
    query = filtered_matches(team_id, played)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(query.order_by(Match.match_date, Match.id).limit(limit).offset(offset)).all()
    return MatchPage(
        items=[MatchRead.model_validate(m) for m in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=MatchRead,
    status_code=status.HTTP_201_CREATED,
    summary="Schedule a match (optionally with a result)",
    responses=UNKNOWN_TEAM,
)
def create_match(payload: MatchCreate, db: Session = Depends(get_db)) -> Match:
    ensure_teams_exist(db, payload.home_team_id, payload.away_team_id)
    match = Match(**payload.model_dump())
    db.add(match)
    db.commit()
    db.refresh(match)
    return match


@router.get("/{match_id}", response_model=MatchRead, summary="Get a match", responses=NOT_FOUND)
def get_match(match_id: int, db: Session = Depends(get_db)) -> Match:
    return get_match_or_404(db, match_id)


@router.put(
    "/{match_id}",
    response_model=MatchRead,
    summary="Replace a match / record its result",
    responses={**NOT_FOUND, **UNKNOWN_TEAM},
)
def update_match(match_id: int, payload: MatchUpdate, db: Session = Depends(get_db)) -> Match:
    match = get_match_or_404(db, match_id)
    ensure_teams_exist(db, payload.home_team_id, payload.away_team_id)
    for field, value in payload.model_dump().items():
        setattr(match, field, value)
    db.commit()
    db.refresh(match)
    return match


@router.delete(
    "/{match_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a match",
    responses=NOT_FOUND,
)
def delete_match(match_id: int, db: Session = Depends(get_db)) -> None:
    db.delete(get_match_or_404(db, match_id))
    db.commit()
