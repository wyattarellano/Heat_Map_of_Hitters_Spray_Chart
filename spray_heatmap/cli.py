"""Command-line interface: parse flags, validate them, and run the pipeline."""

import argparse
from datetime import date
from pathlib import Path

from pybaseball import cache

from .config import DEFAULT_K, DEFAULT_MIN_BALLS, DEFAULT_MIN_PITCHES, PITCH_CODES
from .pipeline import create_similar_pitcher_heatmap
from .pitch_mix import parse_pitch_mix
from .players import resolve_player_id


#Signature: str -> date
#Purpose: Parse a YYYY-MM-DD command-line argument into a date, or raise an argparse error
def iso_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use YYYY-MM-DD format") from exc


#Signature: None -> ArgumentParser
#Purpose: Build the argument parser with every command-line flag the tool accepts
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Create a hitter spray heat map against the pitchers most similar to a target "
            "pitcher OR a pitch mix (give one, not both)."
        )
    )
    parser.add_argument("--first-name", help="Hitter's first name")
    parser.add_argument("--last-name", help="Hitter's last name")
    parser.add_argument("--player-id", type=int, help="Hitter's MLBAM ID")
    parser.add_argument("--pitcher-first-name", help="Target pitcher's first name")
    parser.add_argument("--pitcher-last-name", help="Target pitcher's last name")
    parser.add_argument("--pitcher-id", type=int, help="Target pitcher's MLBAM ID")
    parser.add_argument(
        "--pitch-mix",
        help='Pitch mix instead of a pitcher, e.g. "FF=50,SL=30,CH=20" (codes: '
        + ", ".join(PITCH_CODES)
        + ")",
    )
    parser.add_argument(
        "--pitcher-hand",
        type=str.upper,
        choices=["L", "R"],
        help="Throwing hand for --pitch-mix (required with --pitch-mix)",
    )
    parser.add_argument(
        "--k",
        type=int,
        default=DEFAULT_K,
        help=f"Minimum number of similar pitchers to use (default: {DEFAULT_K})",
    )
    parser.add_argument(
        "--min-balls",
        type=int,
        default=DEFAULT_MIN_BALLS,
        help=(
            "Keep adding the next most similar pitcher until the hitter has at least this many "
            f"balls in play against the group (default: {DEFAULT_MIN_BALLS})"
        ),
    )
    parser.add_argument(
        "--min-pitches",
        type=int,
        default=DEFAULT_MIN_PITCHES,
        help=f"Minimum pitches thrown to be on the arsenal leaderboard (default: {DEFAULT_MIN_PITCHES})",
    )
    parser.add_argument("--start-date", required=True, type=iso_date, help="Start date, YYYY-MM-DD")
    parser.add_argument("--end-date", required=True, type=iso_date, help="End date, YYYY-MM-DD")
    parser.add_argument(
        "--stadium",
        default="generic",
        help="pybaseball stadium key for the field outline (default: generic)",
    )
    parser.add_argument("--output", type=Path, help="Output PNG path")
    parser.add_argument("--show", action="store_true", help="Open the chart in a window after saving")
    return parser


#Signature: None -> None
#Purpose: Parse command-line arguments, check that exactly one of pitcher or pitch mix was given,
#         resolve player IDs and labels, and run the heat map pipeline
def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    cache.enable()

    if args.start_date > args.end_date:
        parser.error("--start-date must be on or before --end-date")
    if args.k < 1:
        parser.error("--k must be at least 1")
    if args.min_balls < 0:
        parser.error("--min-balls cannot be negative")

    pitcher_given = any(
        value is not None
        for value in (args.pitcher_id, args.pitcher_first_name, args.pitcher_last_name)
    )
    mix_given = args.pitch_mix is not None
    if pitcher_given and mix_given:
        parser.error("Give either a pitcher or --pitch-mix, not both")
    if not pitcher_given and not mix_given:
        parser.error("Give a pitcher (--pitcher-id or --pitcher-first-name/--pitcher-last-name) or --pitch-mix")
    if mix_given and args.pitcher_hand is None:
        parser.error("--pitch-mix requires --pitcher-hand L or R")
    if pitcher_given and args.pitcher_hand is not None:
        parser.error("--pitcher-hand is only used with --pitch-mix; the pitcher's own hand is looked up")

    try:
        batter_id = resolve_player_id(args.first_name, args.last_name, args.player_id, "batter")
        pitcher_id = None
        pitch_mix = None
        if pitcher_given:
            pitcher_id = resolve_player_id(
                args.pitcher_first_name,
                args.pitcher_last_name,
                args.pitcher_id,
                "pitcher",
            )
        else:
            pitch_mix = parse_pitch_mix(args.pitch_mix)
    except ValueError as exc:
        parser.error(str(exc))

    batter_label = " ".join(part for part in (args.first_name, args.last_name) if part)
    if not batter_label:
        batter_label = f"Batter {batter_id}"

    if pitcher_given:
        target_label = " ".join(
            part for part in (args.pitcher_first_name, args.pitcher_last_name) if part
        )
        if not target_label:
            target_label = f"Pitcher {pitcher_id}"
        target_slug = target_label
    else:
        target_label = "input pitch mix"
        target_slug = "mix_" + "_".join(
            f"{code}{share * 100:.0f}" for code, share in sorted(pitch_mix.items())
        )

    output = args.output
    if output is None:
        slug = f"{batter_label}_{target_slug}".lower().replace(" ", "_")
        output = Path("output") / (
            f"{slug}_spray_heatmap_{args.start_date}_{args.end_date}.png"
        )

    print(f"Fetching hitter data for {batter_label}...")
    try:
        create_similar_pitcher_heatmap(
            batter_id=batter_id,
            start_date=args.start_date.isoformat(),
            end_date=args.end_date.isoformat(),
            batter_label=batter_label,
            target_label=target_label,
            pitcher_id=pitcher_id,
            pitch_mix=pitch_mix,
            pitcher_hand=args.pitcher_hand,
            k=args.k,
            min_balls=args.min_balls,
            min_pitches=args.min_pitches,
            stadium=args.stadium,
            output=output,
            show=args.show,
        )
    except ValueError as exc:
        parser.error(str(exc))
