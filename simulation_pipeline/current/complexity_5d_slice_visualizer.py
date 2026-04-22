from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

try:
    import plotly.graph_objects as go

    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False


COMPLEXITY_COLS: List[str] = ["SP", "LA", "AD", "TF"]
DISTRIBUTIONS: List[str] = ["beta", "lognormal", "triangular"]
CLUSTER_COLORS: List[str] = [
    "#1f77b4",
    "#ff7f0e",
    "#2ca02c",
    "#d62728",
    "#9467bd",
    "#8c564b",
    "#e377c2",
    "#7f7f7f",
    "#bcbd22",
    "#17becf",
]
DISTRIBUTION_SYMBOLS: Dict[str, str] = {
    "beta": "circle",
    "lognormal": "square",
    "triangular": "diamond",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Create 5D-inspired visualizations by slicing on distribution and plotting "
            "3D scatter with color encoding for the fourth complexity metric."
        )
    )
    parser.add_argument(
        "input_csv",
        type=str,
        help="Path to network_clusters_row_level.csv.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Optional output directory. Defaults to <input_csv_parent>/graphics/complexity_5d_slices.",
    )
    parser.add_argument(
        "--x-col",
        type=str,
        default="SP",
        help="Complexity metric for x-axis.",
    )
    parser.add_argument(
        "--y-col",
        type=str,
        default="LA",
        help="Complexity metric for y-axis.",
    )
    parser.add_argument(
        "--z-col",
        type=str,
        default="AD",
        help="Complexity metric for z-axis.",
    )
    parser.add_argument(
        "--color-col",
        type=str,
        default="TF",
        help="Complexity metric encoded by marker color.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=320,
        help="PNG output DPI.",
    )
    return parser.parse_args()


def validate_columns(df: pd.DataFrame, selected_cols: List[str]) -> None:
    required = ["distribution", *COMPLEXITY_COLS]
    missing_required = [c for c in required if c not in df.columns]
    if missing_required:
        missing_text = "\n".join(f"- {c}" for c in missing_required)
        raise ValueError(f"Input CSV is missing required columns:\n{missing_text}")

    invalid_selected = [c for c in selected_cols if c not in COMPLEXITY_COLS]
    if invalid_selected:
        invalid_text = ", ".join(invalid_selected)
        raise ValueError(
            "Axis/color selections must be chosen from SP, LA, AD, TF. "
            f"Invalid selections: {invalid_text}"
        )

    if len(set(selected_cols)) != 4:
        raise ValueError(
            "x-col, y-col, z-col, and color-col must be unique so all 4 complexity metrics are represented."
        )


def apply_publication_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 11,
            "axes.titlesize": 13,
            "axes.labelsize": 12,
            "axes.edgecolor": "black",
            "axes.linewidth": 1.0,
            "xtick.direction": "out",
            "ytick.direction": "out",
        }
    )


def save_png_and_eps(fig: plt.Figure, output_base: Path, dpi: int) -> None:
    fig.savefig(output_base.with_suffix(".png"), dpi=dpi, bbox_inches="tight")
    fig.savefig(output_base.with_suffix(".eps"), format="eps", bbox_inches="tight")


def save_interactive_html(
    sub: pd.DataFrame,
    output_base: Path,
    distribution_label: str,
    x_col: str,
    y_col: str,
    z_col: str,
    color_col: str,
) -> bool:
    if not PLOTLY_AVAILABLE:
        return False

    hover_text = (
        "source="
        + sub.get("source_file", pd.Series([""] * len(sub))).astype(str)
        + "<br>cluster="
        + sub.get("cluster_id", pd.Series([""] * len(sub))).astype(str)
        + "<br>best_method="
        + sub.get("best_method", pd.Series([""] * len(sub))).astype(str)
    )

    fig = go.Figure(
        data=[
            go.Scatter3d(
                x=sub[x_col],
                y=sub[y_col],
                z=sub[z_col],
                mode="markers",
                text=hover_text,
                hovertemplate=(
                    f"{x_col}=%{{x:.3f}}<br>"
                    f"{y_col}=%{{y:.3f}}<br>"
                    f"{z_col}=%{{z:.3f}}<br>"
                    f"{color_col}=%{{marker.color:.3f}}<br>%{{text}}<extra></extra>"
                ),
                marker={
                    "size": 3,
                    "color": sub[color_col],
                    "colorscale": "Cividis",
                    "opacity": 0.85,
                    "colorbar": {"title": color_col},
                },
            )
        ]
    )

    fig.update_layout(
        title=f"{distribution_label} Slice: Interactive 3D Complexity + Color Encoding",
        template="plotly_white",
        scene={
            "xaxis": {"title": x_col, "range": [0.0, 1.0]},
            "yaxis": {"title": y_col, "range": [0.0, 1.0]},
            "zaxis": {"title": z_col, "range": [0.0, 1.0]},
        },
        margin={"l": 0, "r": 0, "b": 0, "t": 45},
    )

    fig.write_html(output_base.with_suffix(".html"), include_plotlyjs="cdn", full_html=True)
    return True


def scale_marker_sizes(series: pd.Series, min_size: float = 4.0, max_size: float = 16.0) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    value_min = float(values.min())
    value_max = float(values.max())
    if value_max <= value_min:
        return pd.Series([0.5 * (min_size + max_size)] * len(values), index=values.index)
    scaled = (values - value_min) / (value_max - value_min)
    return min_size + scaled * (max_size - min_size)


def save_combined_cluster_distribution_html(
    df: pd.DataFrame,
    output_base: Path,
    x_col: str,
    y_col: str,
    z_col: str,
    color_col: str,
) -> bool:
    if not PLOTLY_AVAILABLE:
        return False

    if "cluster_id" not in df.columns:
        return False

    working = df.dropna(subset=[x_col, y_col, z_col, color_col, "distribution", "cluster_id"]).copy()
    if working.empty:
        return False

    working["cluster_id"] = pd.to_numeric(working["cluster_id"], errors="coerce")
    working = working.dropna(subset=["cluster_id"]).copy()
    working["cluster_id"] = working["cluster_id"].astype(int)

    marker_sizes = scale_marker_sizes(working[color_col])

    fig = go.Figure()

    cluster_ids = sorted(working["cluster_id"].unique().tolist())
    for cluster_id in cluster_ids:
        cluster_color = CLUSTER_COLORS[cluster_id % len(CLUSTER_COLORS)]
        for distribution in DISTRIBUTIONS:
            sub = working[
                (working["cluster_id"] == cluster_id)
                & (working["distribution"].astype(str).str.lower() == distribution)
            ].copy()
            if sub.empty:
                continue

            sub_sizes = marker_sizes.loc[sub.index]
            hover_text = (
                "source="
                + sub.get("source_file", pd.Series([""] * len(sub), index=sub.index)).astype(str)
                + "<br>cluster="
                + sub["cluster_id"].astype(str)
                + "<br>distribution="
                + sub["distribution"].astype(str)
                + "<br>best_method="
                + sub.get("best_method", pd.Series([""] * len(sub), index=sub.index)).astype(str)
            )

            fig.add_trace(
                go.Scatter3d(
                    x=sub[x_col],
                    y=sub[y_col],
                    z=sub[z_col],
                    mode="markers",
                    name=f"Cluster {cluster_id} - {build_distribution_title(distribution)}",
                    legendgroup=f"cluster_{cluster_id}",
                    text=hover_text,
                    hovertemplate=(
                        f"{x_col}=%{{x:.3f}}<br>"
                        f"{y_col}=%{{y:.3f}}<br>"
                        f"{z_col}=%{{z:.3f}}<br>"
                        f"{color_col}=%{{customdata:.3f}}<br>%{{text}}<extra></extra>"
                    ),
                    customdata=sub[color_col],
                    marker={
                        "size": sub_sizes,
                        "color": cluster_color,
                        "symbol": DISTRIBUTION_SYMBOLS[distribution],
                        "opacity": 0.78,
                        "line": {"color": "black", "width": 0.3},
                    },
                )
            )

    centroids = (
        working.groupby("cluster_id")[[x_col, y_col, z_col]].mean().reset_index().sort_values("cluster_id")
    )
    fig.add_trace(
        go.Scatter3d(
            x=centroids[x_col],
            y=centroids[y_col],
            z=centroids[z_col],
            mode="markers+text",
            name="Cluster Centroids",
            text=[f"C{int(cluster_id)}" for cluster_id in centroids["cluster_id"]],
            textposition="top center",
            marker={
                "size": 10,
                "color": "black",
                "symbol": "x",
                "line": {"color": "white", "width": 1.0},
            },
            hovertemplate=(
                "cluster=%{text}<br>"
                + f"{x_col}=%{{x:.3f}}<br>{y_col}=%{{y:.3f}}<br>{z_col}=%{{z:.3f}}<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title=(
            "All Networks: Cluster Colors, Distribution Shapes, "
            f"Size={color_col}, Axes=({x_col}, {y_col}, {z_col})"
        ),
        template="plotly_white",
        scene={
            "xaxis": {"title": x_col, "range": [0.0, 1.0]},
            "yaxis": {"title": y_col, "range": [0.0, 1.0]},
            "zaxis": {"title": z_col, "range": [0.0, 1.0]},
        },
        legend={"itemsizing": "constant"},
        margin={"l": 0, "r": 0, "b": 0, "t": 50},
    )

    fig.write_html(output_base.with_suffix(".html"), include_plotlyjs="cdn", full_html=True)
    return True


def build_distribution_title(dist: str) -> str:
    mapping: Dict[str, str] = {
        "beta": "Beta",
        "lognormal": "Lognormal",
        "triangular": "Triangular",
    }
    return mapping.get(dist.lower(), dist.title())


def main() -> None:
    args = parse_args()
    input_csv = Path(args.input_csv).expanduser().resolve()
    if not input_csv.exists():
        raise FileNotFoundError(f"Input CSV not found: {input_csv}")

    output_dir = (
        Path(args.output_dir).expanduser().resolve()
        if args.output_dir is not None
        else input_csv.parent / "graphics" / "complexity_5d_slices"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    selected_cols = [args.x_col, args.y_col, args.z_col, args.color_col]

    df = pd.read_csv(input_csv)
    validate_columns(df, selected_cols)
    apply_publication_style()

    for col in COMPLEXITY_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    html_exports = 0

    for dist in DISTRIBUTIONS:
        sub = df[df["distribution"].astype(str).str.lower() == dist].copy()
        sub = sub.dropna(subset=selected_cols)
        if sub.empty:
            continue

        fig = plt.figure(figsize=(11, 8))
        ax = fig.add_subplot(111, projection="3d")

        scat = ax.scatter(
            sub[args.x_col],
            sub[args.y_col],
            sub[args.z_col],
            c=sub[args.color_col],
            cmap="cividis",
            s=22,
            edgecolors="black",
            linewidths=0.25,
            marker="o",
            depthshade=False,
        )

        ax.set_title(
            f"{build_distribution_title(dist)} Slice: 3D Complexity + Color Encoding"
        )
        ax.set_xlabel(args.x_col)
        ax.set_ylabel(args.y_col)
        ax.set_zlabel(args.z_col)

        # Keep panes opaque for EPS/PostScript compatibility.
        ax.xaxis.set_pane_color((1.0, 1.0, 1.0, 1.0))
        ax.yaxis.set_pane_color((1.0, 1.0, 1.0, 1.0))
        ax.zaxis.set_pane_color((1.0, 1.0, 1.0, 1.0))

        # Complexity metrics are normalized in [0, 1], so keep a fixed range for comparability.
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.0)
        ax.set_zlim(0.0, 1.0)

        cbar = fig.colorbar(scat, ax=ax, pad=0.08, fraction=0.045)
        cbar.set_label(args.color_col)

        info = (
            f"Distribution: {build_distribution_title(dist)}\n"
            f"Points: {len(sub)}\n"
            f"Axes: {args.x_col}, {args.y_col}, {args.z_col}\n"
            f"Color: {args.color_col}"
        )
        ax.text2D(0.02, 0.98, info, transform=ax.transAxes, va="top")

        out_base = output_dir / f"complexity_slice_{dist}_{args.x_col}_{args.y_col}_{args.z_col}_color_{args.color_col}"
        save_png_and_eps(fig, output_base=out_base, dpi=args.dpi)

        if save_interactive_html(
            sub=sub,
            output_base=out_base,
            distribution_label=build_distribution_title(dist),
            x_col=args.x_col,
            y_col=args.y_col,
            z_col=args.z_col,
            color_col=args.color_col,
        ):
            html_exports += 1

        plt.close(fig)

    combined_base = output_dir / (
        f"combined_clusters_distributions_{args.x_col}_{args.y_col}_{args.z_col}_size_{args.color_col}"
    )
    combined_ok = save_combined_cluster_distribution_html(
        df=df,
        output_base=combined_base,
        x_col=args.x_col,
        y_col=args.y_col,
        z_col=args.z_col,
        color_col=args.color_col,
    )

    print("5D slice visualization generation complete.")
    print(f"Input CSV: {input_csv}")
    print(f"Output directory: {output_dir}")
    print("Generated one 3D plot per distribution slice (beta, lognormal, triangular).")
    if PLOTLY_AVAILABLE:
        print(f"Interactive HTML exports generated: {html_exports}")
        if combined_ok:
            print(f"Combined interactive cluster/distribution HTML: {combined_base.with_suffix('.html')}")
    else:
        print("Interactive HTML export skipped: plotly is not installed.")


if __name__ == "__main__":
    main()
