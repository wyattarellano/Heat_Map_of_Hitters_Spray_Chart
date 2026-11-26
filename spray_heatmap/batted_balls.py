"""Filtering a hitter's Statcast data down to chartable balls in play."""


#Signature: DataFrame, str -> DataFrame
#Purpose: Keep balls in play with hit coordinates against pitchers of the given hand, excluding home runs
def fieldable_balls(data, pitcher_hand: str):
    subset = data.loc[data["p_throws"].eq(pitcher_hand)]
    subset = subset.dropna(subset=["events", "hc_x", "hc_y"])
    return subset.loc[subset["events"].ne("home_run")]


#Signature: DataFrame, set[int] -> DataFrame
#Purpose: Keep only the rows of Statcast data thrown by the given pitcher IDs
def filter_by_pitchers(data, pitcher_ids: set[int]):
    return data.loc[data["pitcher"].isin(pitcher_ids)]
