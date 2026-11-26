"""Shared constants and defaults."""

FIELD_EXTENT = (0, 250, -250, 0)
MLB_PEOPLE_URL = "https://statsapi.mlb.com/api/v1/people/{player_id}"
PITCH_CODES = ("FF", "SI", "FC", "SL", "ST", "SV", "CU", "CH", "FS", "KN")
PITCH_ALIASES = {"FT": "SI", "KC": "CU"}
DEFAULT_K = 5
DEFAULT_MIN_PITCHES = 250
DEFAULT_MIN_BALLS = 50
FOOTNOTE_NAME_LIMIT = 10
