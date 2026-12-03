"""End-to-end pipeline: fetch data, find similar pitchers, and build the heat map."""

from pathlib import Path

from pybaseball import statcast_batter

from .arsenals import load_pitcher_arsenals, pitcher_mix_from_arsenal
from .batted_balls import fieldable_balls, filter_by_pitchers
from .config import DEFAULT_K, DEFAULT_MIN_BALLS, DEFAULT_MIN_PITCHES
from .pitch_mix import format_pitch_mix
from .players import get_pitcher_hand
from .plotting import build_heatmap
from .similarity import find_similar_pitchers, select_similar_pitchers


#Signature: int, str, str, str, str, int | None, dict[str, float] | None, str | None, int, int, int, str, Path, bool -> DataFrame
#Purpose: Fetch the hitter's Statcast data, work out the target mix and hand (from a pitcher OR a
#         given pitch mix), pick the most similar pitchers the hitter has balls in play against
#         (at least k, more until there are min_balls balls), build the heat map,
#         and return the similar pitchers table
def create_similar_pitcher_heatmap(
    batter_id: int,
    start_date: str,
    end_date: str,
    batter_label: str,
    target_label: str,
    pitcher_id: int | None = None,
    pitch_mix: dict[str, float] | None = None,
    pitcher_hand: str | None = None,
    k: int = DEFAULT_K,
    min_balls: int = DEFAULT_MIN_BALLS,
    min_pitches: int = DEFAULT_MIN_PITCHES,
    stadium: str = "generic",
    output: Path = Path("output/spray_heatmap.png"),
    show: bool = False,
):
    if (pitcher_id is None) == (pitch_mix is None):
        raise ValueError("Give either a pitcher or a pitch mix, not both")

    batter_data = statcast_batter(start_date, end_date, batter_id)
    required = {"pitcher", "p_throws", "events", "hc_x", "hc_y"}
    missing = required.difference(batter_data.columns)
    if missing:
        raise ValueError(f"Statcast data is missing required columns: {', '.join(sorted(missing))}")

    years = list(range(int(start_date[:4]), int(end_date[:4]) + 1))
    print(f"Loading pitch arsenals for {', '.join(map(str, years))}...")
    arsenals = load_pitcher_arsenals(years, min_pitches)

    if pitcher_id is not None:
        pitcher_hand = get_pitcher_hand(pitcher_id, batter_data)
        pitch_mix = pitcher_mix_from_arsenal(pitcher_id, arsenals)
    elif pitcher_hand not in {"L", "R"}:
        raise ValueError("A pitch mix needs a pitcher hand of L or R")

    hand_balls = fieldable_balls(batter_data, pitcher_hand)
    faced_ids = set(hand_balls["pitcher"].dropna().astype(int))
    faced_ids.discard(pitcher_id)
    candidates = arsenals.loc[arsenals["pitcher"].isin(faced_ids)]
    if candidates.empty:
        raise ValueError(
            "The hitter has no balls in play against pitchers of that hand who are on the arsenal leaderboard"
        )

    ranked = find_similar_pitchers(pitch_mix, candidates, len(candidates))
    similar = select_similar_pitchers(ranked, hand_balls, k, min_balls)
    balls = filter_by_pitchers(hand_balls, set(similar["pitcher"]))

    print(f"Target mix: {format_pitch_mix(pitch_mix)} ({pitcher_hand}HP)")
    print(f"Top {len(similar)} similar pitchers the hitter has balls in play against:")
    for row in similar.itertuples():
        print(f"  {row.name:<28} similarity {row.similarity:.3f}   balls in play {row.balls_in_play}")
    print(f"Included {len(balls):,} fieldable batted balls.")
    if len(balls) < min_balls:
        print(
            f"Warning: only {len(balls)} balls in play even with every candidate pitcher "
            f"(wanted {min_balls}); try a wider date range."
        )

    build_heatmap(balls, batter_label, target_label, pitcher_hand, pitch_mix, similar, stadium, output, show)
    return similar
