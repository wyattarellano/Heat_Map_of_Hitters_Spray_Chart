"""Parsing and formatting pitch mixes like "FF=50,SL=30,CH=20"."""

from .config import PITCH_ALIASES, PITCH_CODES


#Signature: str -> dict[str, float]
#Purpose: Parse a pitch mix like "FF=50,SL=30,CH=20" into {pitch code: share}, with shares
#         normalized to sum to 1; raises ValueError on unknown codes or bad numbers
def parse_pitch_mix(text: str) -> dict[str, float]:
    mix: dict[str, float] = {}
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise ValueError(f"Pitch mix entry '{part}' must look like CODE=PERCENT, e.g. FF=50")

        code, value = (piece.strip() for piece in part.split("=", 1))
        code = PITCH_ALIASES.get(code.upper(), code.upper())
        if code not in PITCH_CODES:
            raise ValueError(f"Unknown pitch code '{code}'. Use one of: {', '.join(PITCH_CODES)}")
        try:
            share = float(value)
        except ValueError as exc:
            raise ValueError(f"Pitch mix value for {code} must be a number, got '{value}'") from exc
        if share < 0:
            raise ValueError(f"Pitch mix value for {code} cannot be negative")
        mix[code] = mix.get(code, 0.0) + share

    total = sum(mix.values())
    if total <= 0:
        raise ValueError("Pitch mix must contain at least one pitch with a value above 0")
    return {code: share / total for code, share in mix.items() if share > 0}


#Signature: dict[str, float] -> str
#Purpose: Format a pitch mix as readable text, largest pitch first, e.g. "FF 50% / SL 30% / CH 20%"
def format_pitch_mix(mix: dict[str, float]) -> str:
    ordered = sorted(mix.items(), key=lambda item: item[1], reverse=True)
    return " / ".join(f"{code} {share * 100:.0f}%" for code, share in ordered)
