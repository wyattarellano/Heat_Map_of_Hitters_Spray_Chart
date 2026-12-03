"""Ranking pitchers by how similar their pitch mix is to a target mix."""

import numpy as np

from .config import PITCH_CODES


#Signature: dict[str, float], DataFrame, int -> DataFrame
#Purpose: Rank candidate pitchers by cosine similarity between their pitch mix and the target mix
#         and return the top k rows (pitcher, name, similarity), most similar first
def find_similar_pitchers(mix: dict[str, float], candidates, k: int):
    if candidates.empty:
        raise ValueError("No candidate pitchers to compare against")

    target = np.array([mix.get(code, 0.0) for code in PITCH_CODES])
    matrix = candidates[list(PITCH_CODES)].to_numpy(dtype=float)
    norms = np.linalg.norm(matrix, axis=1) * np.linalg.norm(target)
    with np.errstate(divide="ignore", invalid="ignore"):
        similarity = np.where(norms > 0, matrix @ target / norms, 0.0)

    ranked = candidates[["pitcher", "name"]].copy()
    ranked["similarity"] = similarity
    return ranked.sort_values("similarity", ascending=False).head(k).reset_index(drop=True)


#Signature: DataFrame, DataFrame, int, int -> DataFrame
#Purpose: From pitchers ranked most similar first, take at least min_k of them, then keep adding
#         the next most similar until the hitter has at least min_balls balls in play against the
#         group (or no pitchers are left); returns the chosen rows with a balls_in_play column
def select_similar_pitchers(ranked, balls, min_k: int, min_balls: int):
    counts = balls["pitcher"].value_counts()
    chosen = ranked.copy()
    chosen["balls_in_play"] = chosen["pitcher"].map(counts).fillna(0).astype(int)
    running_total = chosen["balls_in_play"].cumsum()
    reached = running_total.ge(min_balls).to_numpy().nonzero()[0]
    needed = reached[0] + 1 if len(reached) else len(chosen)
    return chosen.head(max(min_k, needed)).reset_index(drop=True)
