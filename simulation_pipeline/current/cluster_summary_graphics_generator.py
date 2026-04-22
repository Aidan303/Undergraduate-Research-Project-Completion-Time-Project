from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


METRIC_COLUMNS: List[str] = [
    "share_lognormal",
    "share_beta",
    "share_triangular",
    "mean_SP",
    "mean_LA",
    "mean_AD",
    "mean_TF",
]

MAPE_COLUMNS: Dict[str, str] = {
    "PERT": "cluster_mean_mape_pert",
    "BB2": "cluster_mean_mape_bb2",
    "Lognormal": "cluster_mean_mape_lognormal",
}

METHOD_COLORS: Dict[str, str] = {
    "PERT": "#bdbdbd",
    "BB2": "#969696",
    "Lognormal": "#737373",
}

METHOD_HATCHES: Dict[str, str] = {
    "PERT": "/",
    "BB2": "x",
    "Lognormal": ".",
}

METRIC_STYLES: Dict[str, Tuple[str, str]] = {
    "share_lognormal": ("#f0f0f0", "."),
    "share_beta": ("#d9d9d9", "/"),
    "share_triangular": ("#bdbdbd", "x"),
    "mean_SP": ("#f0f0f0", "-"),
    "mean_LA": ("#d9d9d9", "\\"),
    "mean_AD": ("#bdbdbd", "|"),
    "mean_TF": ("#969696", "+"),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate publication-ready graphs from cluster_summary.csv."
    )
    parser.add_argument(
        "input_csv",
        type=str,
        help="Path to cluster_summary.csv.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Optional output directory. Defaults to <input_csv_parent>/graphics.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="PNG export resolution.",
    )
    return parser.parse_args()


def validate_schema(df: pd.DataFrame) -> None:
    required_cols = ["cluster_id", *METRIC_COLUMNS, *MAPE_COLUMNS.values()]
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        missing_display = "\n".join(f"- {col}" for col in missing)
        raise ValueError(f"cluster_summary.csv is missing required columns:\n{missing_display}")


def apply_plot_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 11,
            "axes.labelsize": 12,
            "axes.titlesize": 13,
            "legend.fontsize": 10,
            "axes.edgecolor": "black",
            "axes.linewidth": 1.0,
            "xtick.direction": "out",
            "ytick.direction": "out",
        }
    )


def save_png_and_eps(fig: plt.Figure, output_base: Path, dpi: int) -> None:
    png_path = output_base.with_suffix(".png")
    eps_path = output_base.with_suffix(".eps")
    fig.savefig(png_path, dpi=dpi, bbox_inches="tight")
    fig.savefig(eps_path, format="eps", bbox_inches="tight")


def add_bar_labels(ax: plt.Axes, bars, y_max: float, fmt: str = "{:.3f}") -> None:
    label_pad = 0.015 * y_max
    for bar in bars:
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            height + label_pad,
            fmt.format(height),
            ha="center",
            va="bottom",
            fontsize=9,
        )


def plot_single_metric(
    df: pd.DataFrame,
    metric_col: str,
    y_max: float,
    output_dir: Path,
    dpi: int,
) -> None:
    x = np.arange(len(df))
    clusters = df["cluster_id"].astype(int).tolist()
    values = pd.to_numeric(df[metric_col], errors="coerce").to_numpy()

    color, hatch = METRIC_STYLES[metric_col]

    fig, ax = plt.subplots(figsize=(12, 6))
    bars = ax.bar(
        x,
        values,
        width=0.72,
        color=color,
        edgecolor="black",
        linewidth=0.9,
        hatch=hatch,
    )

    add_bar_labels(ax, bars, y_max=y_max, fmt="{:.3f}")

    ax.set_xticks(x)
    ax.set_xticklabels([str(c) for c in clusters])
    ax.set_xlabel("Cluster ID")
    ax.set_ylabel(metric_col)
    ax.set_title(f"{metric_col} by Cluster")
    ax.set_ylim(0.0, y_max)
    ax.grid(axis="y", linestyle="--", linewidth=0.5)

    output_base = output_dir / f"{metric_col}_by_cluster"
    save_png_and_eps(fig, output_base=output_base, dpi=dpi)
    plt.close(fig)


def plot_grouped_mape(
    df: pd.DataFrame,
    y_max: float,
    output_dir: Path,
    dpi: int,
) -> None:
    x = np.arange(len(df))
    clusters = df["cluster_id"].astype(int).tolist()
    width = 0.24

    fig, ax = plt.subplots(figsize=(14, 7))

    offsets = {
        "PERT": -width,
        "BB2": 0.0,
        "Lognormal": width,
    }

    method_bars = {}
    for method_name, col in MAPE_COLUMNS.items():
        vals = pd.to_numeric(df[col], errors="coerce").to_numpy()
        bars = ax.bar(
            x + offsets[method_name],
            vals,
            width=width,
            label=method_name,
            color=METHOD_COLORS[method_name],
            edgecolor="black",
            linewidth=0.9,
            hatch=METHOD_HATCHES[method_name],
        )
        method_bars[method_name] = bars

    for method_name, bars in method_bars.items():
        add_bar_labels(ax, bars, y_max=y_max, fmt="{:.2f}")

    ax.set_xticks(x)
    ax.set_xticklabels([str(c) for c in clusters])
    ax.set_xlabel("Cluster ID")
    ax.set_ylabel("Mean Absolute Percent Error (MAPE)")
    ax.set_title("Cluster Mean MAPE by Method")
    ax.set_ylim(0.0, y_max)
    ax.grid(axis="y", linestyle="--", linewidth=0.5)
    ax.legend(frameon=True, edgecolor="black", framealpha=1.0)

    output_base = output_dir / "cluster_mape_grouped_by_method"
    save_png_and_eps(fig, output_base=output_base, dpi=dpi)
    plt.close(fig)


def main() -> None:
    args = parse_args()
    input_csv = Path(args.input_csv).expanduser().resolve()
    if not input_csv.exists():
        raise FileNotFoundError(f"Input CSV not found: {input_csv}")

    output_dir = (
        Path(args.output_dir).expanduser().resolve()
        if args.output_dir is not None
        else input_csv.parent / "graphics"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    apply_plot_style()

    df = pd.read_csv(input_csv)
    validate_schema(df)
    df = df.sort_values("cluster_id").reset_index(drop=True)

    norm_max = float(df[METRIC_COLUMNS].max().max())
    norm_y_max = max(1.08, norm_max * 1.10)

    mape_max = float(df[list(MAPE_COLUMNS.values())].max().max())
    mape_y_max = max(1.0, mape_max * 1.18)

    for metric in METRIC_COLUMNS:
        plot_single_metric(
            df=df,
            metric_col=metric,
            y_max=norm_y_max,
            output_dir=output_dir,
            dpi=args.dpi,
        )

    plot_grouped_mape(
        df=df,
        y_max=mape_y_max,
        output_dir=output_dir,
        dpi=args.dpi,
    )

    print("Cluster summary graph generation complete.")
    print(f"Input CSV: {input_csv}")
    print(f"Output folder: {output_dir}")
    print(f"Exported {len(METRIC_COLUMNS)} single-metric plots + 1 grouped MAPE plot")
    print("Each plot exported as both PNG and EPS.")


if __name__ == "__main__":
    main()
