# Heat_Map_of_Hitters_Spray_Chart
This is a side project I'm working on for data and software engineering experience. It produces a heat map of a hitter's spray chart against pitchers who are similar to a given pitcher, or to a pitch mix you type in.

## Why?

There are plenty of spray charts out there for baseball hitters, however I have not been able to find a heat map for a hitter based upon a pitcher's style. This repo has all the code to create a heat map on a hitter's spray chart for optimal defensive positioning.

## Setup

Requires Python 3.10 or newer.

```bash
git clone https://github.com/wyattarellano/Heat_Map_of_Hitters_Spray_Chart.git
cd Heat_Map_of_Hitters_Spray_Chart
python -m venv .venv
```

Activate the virtual environment:

- Windows (PowerShell): `.\.venv\Scripts\Activate.ps1`
- macOS / Linux: `source .venv/bin/activate`

Then install the dependencies:

```bash
pip install -r requirements.txt
```

### Setup with Nix (NixOS)

If you use Nix with flakes enabled, skip the steps above and run:

```bash
nix develop
```

The first time, this creates `.venv` and installs `requirements.txt` for you. Run `python main.py ...` from inside this shell. On NixOS, running it outside the shell fails with `libstdc++.so.6: cannot open shared object file`, because the shell is what tells numpy where to find that library.

## Usage

Give the script a hitter, a date range, and **either** a target pitcher **or** a pitch mix. Giving both, or neither, is an error.

### With a target pitcher

```bash
python main.py --first-name Juan --last-name Soto --pitcher-first-name Gerrit --pitcher-last-name Cole --start-date 2024-03-28 --end-date 2024-09-30
```

The script looks up the pitcher's real pitch mix and throwing hand for you.

### With a pitch mix

```bash
python main.py --first-name Juan --last-name Soto --pitch-mix "SI=50,SL=30,CH=20" --pitcher-hand R --start-date 2024-03-28 --end-date 2024-09-30
```

The percentages don't have to add up to 100; they are scaled automatically. `--pitcher-hand` (`L` or `R`) is required with a pitch mix.

Pitch codes:

| Code | Pitch | Code | Pitch |
|---|---|---|---|
| `FF` | Four-seam fastball | `CU` | Curveball (`KC` also accepted) |
| `SI` | Sinker (`FT` also accepted) | `CH` | Changeup |
| `FC` | Cutter | `FS` | Splitter |
| `SL` | Slider | `KN` | Knuckleball |
| `ST` | Sweeper | `SV` | Slurve |

### Output

The heat map is saved as a PNG in the `output/` folder. The terminal also lists every similar pitcher that was used, with their similarity score and how many balls in play the hitter had against them:

```
Target mix: FF 45% / CU 19% / FC 16% / SL 15% / CH 4% / SI 1% (RHP)
Top 30 similar pitchers the hitter has balls in play against:
  Gavin Williams               similarity 0.968   balls in play 2
  Ryne Nelson                  similarity 0.951   balls in play 1
  Justin Verlander             similarity 0.950   balls in play 3
  ...
Included 52 fieldable batted balls.
```

### Options

| Flag | Required | Description |
|---|---|---|
| `--first-name`, `--last-name` | Yes, or `--player-id` | Hitter's name |
| `--player-id` | Yes, or hitter's name | Hitter's MLBAM ID |
| `--pitcher-first-name`, `--pitcher-last-name` | Pitcher **or** `--pitch-mix` | Target pitcher's name |
| `--pitcher-id` | Pitcher **or** `--pitch-mix` | Target pitcher's MLBAM ID |
| `--pitch-mix` | Pitcher **or** `--pitch-mix` | Pitch usage, e.g. `"FF=50,SL=30,CH=20"` |
| `--pitcher-hand` | With `--pitch-mix` only | `L` or `R` |
| `--start-date`, `--end-date` | Yes | Date range in `YYYY-MM-DD` format |
| `--k` | No | Minimum number of similar pitchers to use (default: 5) |
| `--min-balls` | No | Keep adding similar pitchers until the hitter has this many balls in play against them (default: 50) |
| `--min-pitches` | No | Minimum pitches a pitcher must have thrown in a season to be compared (default: 250) |
| `--stadium` | No | Stadium outline to draw, e.g. `yankees` (default: `generic`) |
| `--output` | No | Custom path for the PNG |
| `--show` | No | Open the chart in a window after saving |

If a name matches more than one player, the script lists the matching players and their IDs. Re-run it with `--player-id` or `--pitcher-id`.

## How it works

1. **Get the hitter's data.** Pull every pitch the hitter saw in the date range from Statcast.
2. **Get the target mix.** Use the pitch mix you typed, or look up the target pitcher's real pitch usage on Baseball Savant's pitch arsenal leaderboard.
3. **Find candidates.** Keep pitchers of the same hand who gave up at least one ball in play to the hitter and threw at least `--min-pitches` pitches.
4. **Rank by similarity.** Compare each candidate's pitch usage to the target mix with cosine similarity (1.0 means an identical mix).
5. **Pick the group.** Take at least the top `--k` pitchers, then keep adding the next most similar one until the hitter has at least `--min-balls` balls in play against the group.
6. **Draw the heat map.** Plot where those balls went. Each hexagon's color is the share of the batted balls that landed there. Home runs are left out, since fielders can't position for them.

Most hitters only put one or two balls in play against any single pitcher in a season, which is why the group grows until it reaches `--min-balls`. A lower `--min-balls` keeps the matches closer; a higher one gives a fuller chart. If every candidate together still falls short, the script warns you, and you can widen the date range.

### Example: Juan Soto vs. pitchers similar to Gerrit Cole (2024)

<img src="docs/example_soto_vs_cole.png" alt="Juan Soto spray heat map against the 30 right-handed pitchers most similar to Gerrit Cole in 2024" width="600" />

## Project layout

```
main.py                  # entry point: python main.py ...
spray_heatmap/
  config.py              # constants and defaults
  cli.py                 # command-line flags and validation
  players.py             # player ID lookup, pitcher hand, name formatting
  pitch_mix.py           # parse and format pitch mixes
  arsenals.py            # Baseball Savant pitch-usage data
  similarity.py          # rank pitchers by pitch-mix similarity
  batted_balls.py        # filter to chartable balls in play
  plotting.py            # stadium outline and hexbin heat map
  pipeline.py            # ties it all together
docs/                    # images used in this README
flake.nix, flake.lock    # Nix dev shell (nix develop)
```

## Data sources

- **Statcast** pitch-by-pitch data, via pybaseball
- **Baseball Savant** pitch arsenal leaderboard, for each pitcher's pitch usage
- **MLB Stats API**, for a pitcher's throwing hand when the hitter never faced them

## Acknowledgement

I created this project because of my interest in baseball savant and data analytics. I want to thank my coaches at Seton Hall University for always being there to help me out with any questions I have during my time here.

## Credit

I used pybaseball to create this. The link to it is here: https://github.com/jldbc/pybaseball
