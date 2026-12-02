from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

TeamName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]
City = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]


class ErrorResponse(BaseModel):
    detail: str = Field(examples=["Team 42 not found"])


class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])


# --- Teams ---------------------------------------------------------------


class TeamBase(BaseModel):
    name: TeamName = Field(examples=["Dinamo Trešnjevka"])
    city: City | None = Field(default=None, examples=["Zagreb"])


class TeamCreate(TeamBase):
    pass


class TeamUpdate(TeamBase):
    """Full replacement (PUT semantics)."""


class TeamRead(TeamBase):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[1])
