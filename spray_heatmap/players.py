"""Player lookups: MLBAM IDs, throwing hand, and display names."""

import requests
from pybaseball import playerid_lookup

from .config import MLB_PEOPLE_URL


#Signature: str | None, str | None, int | None, str -> int
#Purpose: Return the given MLBAM ID, or look one up from the player's first and last name
def resolve_player_id(first_name: str | None, last_name: str | None, player_id: int | None, role: str) -> int:
    if player_id is not None:
        return player_id

    if not first_name or not last_name:
        raise ValueError(f"Provide --{role}-id or both --{role}-first-name and --{role}-last-name")

    matches = playerid_lookup(last_name, first_name)
    if matches.empty:
        raise ValueError(f"No player found for {first_name} {last_name}")

    matches = matches.dropna(subset=["key_mlbam"]).drop_duplicates("key_mlbam")
    if len(matches) != 1:
        candidates = matches[["name_first", "name_last", "key_mlbam"]].to_string(index=False)
        raise ValueError(
            f"More than one {role} matched. Re-run with --{role}-id. Candidates:\n"
            f"{candidates}"
        )

    return int(matches.iloc[0]["key_mlbam"])


#Signature: int, DataFrame -> str
#Purpose: Return the pitcher's throwing hand ("L" or "R"), read from the batter's Statcast data
#         if they faced each other, otherwise looked up from the MLB Stats API
def get_pitcher_hand(pitcher_id: int, batter_data) -> str:
    hands = []
    if {"pitcher", "p_throws"}.issubset(batter_data.columns):
        faced = batter_data.loc[batter_data["pitcher"].eq(pitcher_id), "p_throws"]
        hands = faced.dropna().str.upper().unique()

    if len(hands) == 0:
        try:
            response = requests.get(MLB_PEOPLE_URL.format(player_id=pitcher_id), timeout=10)
            response.raise_for_status()
            hands = [response.json()["people"][0]["pitchHand"]["code"].upper()]
        except (requests.RequestException, KeyError, IndexError, ValueError) as exc:
            raise ValueError(f"Could not look up throwing hand for pitcher ID {pitcher_id}") from exc

    if len(hands) != 1 or hands[0] not in {"L", "R"}:
        raise ValueError(f"Could not determine one throwing hand for pitcher ID {pitcher_id}")
    return hands[0]


#Signature: str -> str
#Purpose: Turn a "Last, First" name from Baseball Savant into "First Last"
def display_name(savant_name: str) -> str:
    last, _, first = str(savant_name).partition(",")
    return f"{first.strip()} {last.strip()}".strip()
