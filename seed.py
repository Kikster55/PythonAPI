"""Populate the database with demo data. Safe to run repeatedly.

Usage: python seed.py
"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.models import Match, Team

TEAMS: list[tuple[str, str]] = [
    ("Savski Vukovi", "Zagreb"),
    ("Plavi Sokoli", "Split"),
    ("Kvart United", "Rijeka"),
    ("Zelena Dolina", "Osijek"),
    ("Stari Most FC", "Karlovac"),
    ("Lipa Rovers", "Varaždin"),
]

# (home, away, date, home_goals, away_goals); None = not played yet.
MATCHES: list[tuple[str, str, date, int | None, int | None]] = [
    ("Savski Vukovi", "Plavi Sokoli", date(2026, 9, 5), 2, 1),
    ("Kvart United", "Zelena Dolina", date(2026, 9, 5), 0, 0),
    ("Stari Most FC", "Lipa Rovers", date(2026, 9, 6), 3, 2),
    ("Plavi Sokoli", "Kvart United", date(2026, 9, 12), 1, 1),
    ("Zelena Dolina", "Stari Most FC", date(2026, 9, 12), 2, 0),
    ("Lipa Rovers", "Savski Vukovi", date(2026, 9, 13), 1, 3),
    ("Savski Vukovi", "Kvart United", date(2026, 9, 19), 1, 1),
    ("Stari Most FC", "Plavi Sokoli", date(2026, 9, 19), 0, 2),
    ("Zelena Dolina", "Lipa Rovers", date(2026, 9, 20), 4, 1),
    ("Plavi Sokoli", "Zelena Dolina", date(2026, 12, 12), None, None),
    ("Kvart United", "Stari Most FC", date(2026, 12, 12), None, None),
    ("Lipa Rovers", "Plavi Sokoli", date(2026, 12, 19), None, None),
]


def get_or_create_team(db: Session, name: str, city: str) -> Team:
    team = db.scalar(select(Team).where(Team.name == name))
    if team is None:
        team = Team(name=name, city=city)
        db.add(team)
        db.flush()
    return team


def seed(db: Session) -> tuple[int, int]:
    teams = {name: get_or_create_team(db, name, city) for name, city in TEAMS}
    created_matches = 0
    for home, away, match_date, home_goals, away_goals in MATCHES:
        # A fixture is identified by (home, away, date), so re-runs don't duplicate it.
        exists = db.scalar(
            select(Match.id).where(
                Match.home_team_id == teams[home].id,
                Match.away_team_id == teams[away].id,
                Match.match_date == match_date,
            )
        )
        if exists is None:
            db.add(
                Match(
                    home_team_id=teams[home].id,
                    away_team_id=teams[away].id,
                    match_date=match_date,
                    home_goals=home_goals,
                    away_goals=away_goals,
                )
            )
            created_matches += 1
    db.commit()
    return len(teams), created_matches


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        team_count, created = seed(db)
    print(f"Seed complete: {team_count} teams present, {created} new matches added.")


if __name__ == "__main__":
    main()
