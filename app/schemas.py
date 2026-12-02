from datetime import date
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

TeamName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]
City = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]


class ErrorResponse(BaseModel):
    detail: str = Field(examples=["Team 42 not found"])


class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])


# --- Teams ---------------------------------------------------------------


class TeamBase(BaseModel):
    name: TeamName = Field(examples=["Savski Vukovi"])
    city: City | None = Field(default=None, examples=["Zagreb"])


class TeamCreate(TeamBase):
    pass


class TeamUpdate(TeamBase):
    """Full replacement (PUT semantics)."""


class TeamRead(TeamBase):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[1])


class TeamRef(BaseModel):
    """Compact team representation embedded in match responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[1])
    name: str = Field(examples=["Savski Vukovi"])


# --- Matches -------------------------------------------------------------

Goals = Annotated[int, Field(ge=0, le=99)]


class MatchBase(BaseModel):
    home_team_id: int = Field(examples=[1])
    away_team_id: int = Field(examples=[2])
    match_date: date = Field(examples=["2026-09-12"])
    home_goals: Goals | None = Field(
        default=None, examples=[2], description="Leave empty until the match is played."
    )
    away_goals: Goals | None = Field(default=None, examples=[1])

    @model_validator(mode="after")
    def check_match(self) -> Self:
        if self.home_team_id == self.away_team_id:
            raise ValueError("A team cannot play against itself")
        if (self.home_goals is None) != (self.away_goals is None):
            raise ValueError("Provide both home_goals and away_goals, or neither")
        return self


class MatchCreate(MatchBase):
    pass


class MatchUpdate(MatchBase):
    """Full replacement (PUT semantics). Send the score to record a result."""


class MatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[1])
    match_date: date = Field(examples=["2026-09-12"])
    home_team: TeamRef
    away_team: TeamRef
    home_goals: int | None = Field(examples=[2])
    away_goals: int | None = Field(examples=[1])
    played: bool = Field(examples=[True])


class StandingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    position: int = Field(examples=[1])
    team_id: int = Field(examples=[1])
    team_name: str = Field(examples=["Savski Vukovi"])
    played: int = Field(examples=[4])
    won: int = Field(examples=[3])
    drawn: int = Field(examples=[1])
    lost: int = Field(examples=[0])
    goals_for: int = Field(examples=[9])
    goals_against: int = Field(examples=[3])
    goal_difference: int = Field(examples=[6])
    points: int = Field(examples=[10])


class MatchPage(BaseModel):
    items: list[MatchRead]
    total: int = Field(examples=[12], description="Total matches matching the filters.")
    limit: int = Field(examples=[20])
    offset: int = Field(examples=[0])
