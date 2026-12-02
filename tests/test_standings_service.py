"""Unit tests for the pure standings calculation (no database, no HTTP)."""

from app.services.standings import MatchResult, StandingRow, compute_standings

TEAMS = {1: "Alpha", 2: "Bravo", 3: "Charlie", 4: "Delta"}


def table_order(rows: list[StandingRow]) -> list[str]:
    return [row.team_name for row in rows]


def test_no_matches_lists_every_team_with_zeroes() -> None:
    table = compute_standings(TEAMS, [])

    assert table_order(table) == ["Alpha", "Bravo", "Charlie", "Delta"]
    assert [row.position for row in table] == [1, 2, 3, 4]
    assert all(row.played == row.points == row.goal_difference == 0 for row in table)


def test_win_draw_loss_and_goal_totals() -> None:
    results = [
        MatchResult(1, 2, 3, 1),  # Alpha beat Bravo
        MatchResult(2, 1, 2, 2),  # draw
    ]
    rows = {row.team_name: row for row in compute_standings({1: "Alpha", 2: "Bravo"}, results)}

    alpha, bravo = rows["Alpha"], rows["Bravo"]
    assert (alpha.played, alpha.won, alpha.drawn, alpha.lost) == (2, 1, 1, 0)
    assert (alpha.goals_for, alpha.goals_against, alpha.goal_difference) == (5, 3, 2)
    assert alpha.points == 4
    assert (bravo.won, bravo.drawn, bravo.lost, bravo.points) == (0, 1, 1, 1)
    assert bravo.goal_difference == -2


def test_points_outrank_goal_difference() -> None:
    results = [
        MatchResult(1, 3, 1, 0),  # Alpha beats Charlie
        MatchResult(1, 2, 1, 0),  # Alpha beats Bravo -> Alpha: 6 pts, GD +2
        MatchResult(2, 4, 9, 0),  # Bravo thrashes Delta -> Bravo: 3 pts, GD +8
    ]
    table = compute_standings(TEAMS, results)
    assert table_order(table)[:2] == ["Alpha", "Bravo"]
    assert table[0].goal_difference < table[1].goal_difference


def test_equal_points_broken_by_goal_difference() -> None:
    results = [
        MatchResult(1, 3, 1, 0),  # Alpha wins by 1
        MatchResult(2, 4, 4, 0),  # Bravo wins by 4
    ]
    table = compute_standings(TEAMS, results)
    assert table[0].points == table[1].points == 3
    assert table_order(table)[:2] == ["Bravo", "Alpha"]


def test_equal_points_and_goal_difference_broken_by_goals_scored() -> None:
    results = [
        MatchResult(1, 3, 1, 0),  # Alpha: 3 pts, GD +1, GF 1
        MatchResult(2, 4, 3, 2),  # Bravo: 3 pts, GD +1, GF 3
    ]
    table = compute_standings(TEAMS, results)
    assert (table[0].points, table[0].goal_difference) == (
        table[1].points,
        table[1].goal_difference,
    )
    assert table_order(table)[:2] == ["Bravo", "Alpha"]


def test_fully_level_teams_are_ordered_by_name() -> None:
    results = [MatchResult(4, 1, 1, 1)]  # Delta and Alpha identical records
    order = table_order(compute_standings({1: "Alpha", 4: "Delta"}, results))
    assert order == ["Alpha", "Delta"]
