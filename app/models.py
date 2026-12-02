from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    city: Mapped[str | None] = mapped_column(String(50))

    def __repr__(self) -> str:
        return f"Team(id={self.id}, name={self.name!r})"


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint("home_team_id <> away_team_id", name="ck_match_distinct_teams"),
        CheckConstraint("home_goals IS NULL OR home_goals >= 0", name="ck_match_home_goals"),
        CheckConstraint("away_goals IS NULL OR away_goals >= 0", name="ck_match_away_goals"),
        # A result is either fully recorded or not recorded at all.
        CheckConstraint(
            "(home_goals IS NULL) = (away_goals IS NULL)", name="ck_match_result_complete"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    home_team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id", ondelete="RESTRICT"), index=True
    )
    away_team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id", ondelete="RESTRICT"), index=True
    )
    match_date: Mapped[date] = mapped_column(index=True)
    home_goals: Mapped[int | None]
    away_goals: Mapped[int | None]

    home_team: Mapped[Team] = relationship(foreign_keys=[home_team_id], lazy="joined")
    away_team: Mapped[Team] = relationship(foreign_keys=[away_team_id], lazy="joined")

    @property
    def played(self) -> bool:
        return self.home_goals is not None

    def __repr__(self) -> str:
        return f"Match(id={self.id}, {self.home_team_id} vs {self.away_team_id})"
