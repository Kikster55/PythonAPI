"""League table calculation.

Pure functions over plain data: no database, no FastAPI. This keeps the
ranking rules trivial to unit-test and independent of persistence.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

POINTS_WIN = 3
POINTS_DRAW = 1


@dataclass(frozen=True, slots=True)
class MatchResult:
    home_team_id: int
    away_team_id: int
    home_goals: int
    away_goals: int


@dataclass(slots=True)
class StandingRow:
    team_id: int
    team_name: str
    position: int = 0
    played: int = 0
    won: int = 0
    drawn: int = 0
    lost: int = 0
    goals_for: int = 0
    goals_against: int = 0

    @property
    def goal_difference(self) -> int:
        return self.goals_for - self.goals_against

    @property
    def points(self) -> int:
        return self.won * POINTS_WIN + self.drawn * POINTS_DRAW

    def record(self, scored: int, conceded: int) -> None:
        self.played += 1
        self.goals_for += scored
        self.goals_against += conceded
        if scored > conceded:
            self.won += 1
        elif scored == conceded:
            self.drawn += 1
        else:
            self.lost += 1


def _sort_key(row: StandingRow) -> tuple[int, int, int, str]:
    # Points, then goal difference, then goals scored (all descending).
    # Name is a final, deterministic tie-breaker so output order is stable.
    return (-row.points, -row.goal_difference, -row.goals_for, row.team_name.casefold())


def compute_standings(
    teams: Mapping[int, str], results: Iterable[MatchResult]
) -> list[StandingRow]:
    """Build the league table.

    Every team in ``teams`` (id -> name) appears, including teams that have
    not played yet. ``results`` must contain only played matches.
    """
    rows = {
        team_id: StandingRow(team_id=team_id, team_name=name) for team_id, name in teams.items()
    }

    for result in results:
        rows[result.home_team_id].record(result.home_goals, result.away_goals)
        rows[result.away_team_id].record(result.away_goals, result.home_goals)

    table = sorted(rows.values(), key=_sort_key)
    for position, row in enumerate(table, start=1):
        row.position = position
    return table
