"""Drawing the stadium outline, hexbin heat map, and full figure."""

from pathlib import Path

import matplotlib.pyplot as plt
from pybaseball import plot_stadium

from .config import FIELD_EXTENT, FOOTNOTE_NAME_LIMIT
from .pitch_mix import format_pitch_mix


#Signature: Axes, DataFrame, str, str, str | None -> PolyCollection | None
#Purpose: Draw the stadium outline and a hexbin heat map (each hexagon's % of batted balls) on ax;
#         returns None when there are no balls to plot
def plot_hand_panel(ax, balls, pitcher_hand: str, stadium: str, title: str | None = None):
    hand_label = "Left-handed pitchers" if pitcher_hand == "L" else "Right-handed pitchers"
    title = title or hand_label
    plot_stadium(stadium, title=title, axis=ax)
    ax.set_xlim(FIELD_EXTENT[0], FIELD_EXTENT[1])
    ax.set_ylim(FIELD_EXTENT[2], FIELD_EXTENT[3])
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(f"{title} (n={len(balls):,})")

    if balls.empty:
        ax.text(
            125,
            -125,
            "No chartable balls in play",
            ha="center",
            va="center",
            bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none"},
        )
        return None

    collection = ax.hexbin(
        balls["hc_x"],
        -balls["hc_y"],
        gridsize=28,
        extent=FIELD_EXTENT,
        mincnt=1,
        cmap="YlOrRd",
        linewidths=0,
        alpha=0.8,
    )
    collection.set_array(collection.get_array() / len(balls) * 100)
    return collection


#Signature: DataFrame, str, str, str, dict[str, float], DataFrame, str, Path, bool -> None
#Purpose: Build the full heat map figure (panel, colorbar, titles, similar-pitcher footnote),
#         save it as a PNG, and optionally show it in a window
def build_heatmap(
    balls,
    batter_label: str,
    target_label: str,
    pitcher_hand: str,
    mix: dict[str, float],
    similar,
    stadium: str,
    output: Path,
    show: bool = False,
) -> None:
    hand_label = "left-handed" if pitcher_hand == "L" else "right-handed"
    fig, ax = plt.subplots(figsize=(8, 8.6))
    panel_title = f"Top {len(similar)} similar {hand_label} pitchers"
    collection = plot_hand_panel(ax, balls, pitcher_hand, stadium, panel_title)
    if collection is not None:
        collection.set_clim(0, float(collection.get_array().max()))
        fig.colorbar(
            collection,
            ax=ax,
            shrink=0.78,
            label="Share of batted balls per hexagon (%)",
        )

    fig.suptitle(
        f"{batter_label}: spray vs. pitchers similar to {target_label}\n"
        f"Mix: {format_pitch_mix(mix)} ({hand_label})",
        fontsize=13,
    )
    names = similar["name"].astype(str).tolist()
    similar_names = ", ".join(names[:FOOTNOTE_NAME_LIMIT])
    if len(names) > FOOTNOTE_NAME_LIMIT:
        similar_names += f", and {len(names) - FOOTNOTE_NAME_LIMIT} more"
    fig.text(
        0.5,
        0.02,
        f"Similar pitchers (by pitch-usage cosine similarity): {similar_names}\n"
        "Home runs excluded.",
        ha="center",
        fontsize=8,
        wrap=True,
    )
    fig.tight_layout(rect=(0, 0.07, 1, 0.92))
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180, bbox_inches="tight")
    print(f"Saved heat map to {output.resolve()}")
    if show:
        plt.show()
    else:
        plt.close(fig)
