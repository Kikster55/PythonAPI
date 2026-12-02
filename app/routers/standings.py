from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Match, Team
from app.schemas import StandingRead
from app.services.standings import MatchResult, StandingRow, compute_standings

router = APIRouter(prefix="/standings", tags=["standings"])


@router.get(
    "",
    response_model=list[StandingRead],
    summary="League table",
    description="Computed on request from played matches. 3 points for a win, 1 for a draw. "
    "Ordered by points, then goal difference, then goals scored.",
)
def get_standings(db: Session = Depends(get_db)) -> list[StandingRow]:
    teams = {team.id: team.name for team in db.scalars(select(Team))}
    played = db.execute(
        select(Match.home_team_id, Match.away_team_id, Match.home_goals, Match.away_goals).where(
            Match.home_goals.is_not(None)
        )
    )
    results = [MatchResult(*row) for row in played]
    return compute_standings(teams, results)
