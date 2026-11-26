"""Pitcher pitch-usage data from Baseball Savant's pitch arsenal leaderboard."""

import pandas as pd
from pybaseball import statcast_pitcher_pitch_arsenal

from .config import PITCH_CODES
from .players import display_name


#Signature: list[int], int -> DataFrame
#Purpose: Download Baseball Savant pitch-usage leaderboards for the given seasons and return one row
#         per pitcher with columns pitcher, name, and one usage fraction (0-1) per pitch code,
#         averaged across seasons
def load_pitcher_arsenals(years: list[int], min_pitches: int):
    frames = []
    for year in years:
        season = statcast_pitcher_pitch_arsenal(year, minP=min_pitches, arsenal_type="n_")
        if season.empty:
            continue
        usage = pd.DataFrame({"pitcher": season["pitcher"].astype(int)})
        usage["name"] = season["last_name, first_name"].map(display_name)
        for code in PITCH_CODES:
            column = f"n_{code.lower()}"
            values = season[column] if column in season.columns else 0.0
            usage[code] = pd.to_numeric(values, errors="coerce").fillna(0.0) / 100
        frames.append(usage)

    if not frames:
        raise ValueError(f"No pitch arsenal data found for seasons {years}")

    combined = pd.concat(frames, ignore_index=True)
    names = combined.groupby("pitcher")["name"].last()
    shares = combined.groupby("pitcher")[list(PITCH_CODES)].mean()
    return shares.join(names).reset_index()


#Signature: int, DataFrame -> dict[str, float]
#Purpose: Return a pitcher's own pitch mix from the arsenal table, or raise ValueError if they
#         are not in it (for example, threw fewer pitches than the minimum)
def pitcher_mix_from_arsenal(pitcher_id: int, arsenals) -> dict[str, float]:
    row = arsenals.loc[arsenals["pitcher"].eq(pitcher_id)]
    if row.empty:
        raise ValueError(
            f"Pitcher ID {pitcher_id} is not on the pitch arsenal leaderboard for these seasons. "
            "Try a lower --min-pitches or enter a --pitch-mix instead."
        )
    shares = row.iloc[0][list(PITCH_CODES)].astype(float)
    total = shares.sum()
    if total <= 0:
        raise ValueError(f"Pitcher ID {pitcher_id} has no recorded pitch usage")
    return {code: share / total for code, share in shares.items() if share > 0}
