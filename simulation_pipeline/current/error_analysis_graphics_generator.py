from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.patches import Patch

# ── Constants ─────────────────────────────────────────────────────────────────

PERCENTILE_ORDER: List[str] = [
    "p1", "p10", "p20", "p25", "p30", "p40", "p50",
    "p60", "p70", "p75", "p80", "p90", "p95", "p99", "p99_9",
]

PERCENTILE_LABELS: List[str] = [
    "p1", "p10", "p20", "p25", "p30", "p40", "p50",
    "p60", "p70", "p75", "p80", "p90", "p95", "p99", "p99.9",
]

METHODS: List[str] = ["pert", "bb2", "lognormal"]

METHOD_COLORS: Dict[str, str] = {
    "pert": "#1f77b4",
    "bb2": "#ff7f0e",
    "lognormal": "#2ca02c",
    "cross_method": "#d62728",
}

DISTRIBUTION_COLORS: Dict[str, str] = {
    "beta": "#1f77b4",
    "triangular": "#ff7f0e",
    "lognormal": "#2ca02c",
}

DISTRIBUTION_HATCHES: Dict[str, str] = {
    "beta": "/",
    "triangular": "x",
    "lognormal": ".",
}

METHOD_HATCHES: Dict[str, str] = {
    "pert": "/",
    "bb2": "x",
    "lognormal": ".",
}

# Distribution styles for combined comparison plots (color + line + marker)
DISTRIBUTION_LINE_STYLES: Dict[str, str] = {
    "beta": "-",
    "triangular": "--",
    "lognormal": "-.",
}

DISTRIBUTION_MARKERS: Dict[str, str] = {
    "beta": "o",
    "triangular": "s",
    "lognormal": "^",
}

# Single-distribution plot styles (4 distinct combinations for print clarity)
SINGLE_CURVE_STYLES: Dict[str, Dict[str, str]] = {
    "pert": {"linestyle": "-", "marker": "o"},
    "bb2": {"linestyle": "--", "marker": "s"},
    "lognormal": {"linestyle": "-.", "marker": "^"},
    "cross_method": {"linestyle": ":", "marker": "D"},
}

FIGURE_SIZE = (12, 6)


# ── Helpers ────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate error analysis graphs from a batch analysis JSON summary file."
    )
    parser.add_argument(
        "input_path",
        type=str,
        help="Path to a summary JSON file or a folder containing summary JSON files.",
    )
    return parser.parse_args()


def extract_distribution_name(input_csv_path: str) -> str:
    """Extract the distribution label from the input_csv path recorded in JSON metadata.

    Looks for a known distribution token in the filename stem, falling back to
    the full stem if nothing recognizable is found.
    """
    stem = Path(input_csv_path).stem.lower()
    for candidate in ("beta", "lognormal", "triangular"):
        if candidate in stem:
            return candidate
    # Fallback: strip 'batch_results_' prefix if present
    stem = re.sub(r"^batch_results_", "", stem)
    return stem or "unknown"


def resolve_graphics_dir(json_path: Path) -> Path:
    """Return the graphics/ output directory and create it if needed."""
    if json_path.parent.name.lower() == "json":
        graphics_dir = json_path.parent.parent / "graphics"
    else:
        graphics_dir = json_path.parent / "graphics"
    graphics_dir.mkdir(parents=True, exist_ok=True)
    return graphics_dir


def resolve_graphics_dir_from_folder(json_folder: Path) -> Path:
    """Return the graphics/ directory for a JSON folder and create it if needed."""
    if json_folder.name.lower() == "json":
        graphics_dir = json_folder.parent / "graphics"
    else:
        graphics_dir = json_folder / "graphics"
    graphics_dir.mkdir(parents=True, exist_ok=True)
    return graphics_dir


def resolve_combined_graphics_dir(json_folder: Path) -> Path:
    """Return graphics/combined output directory and create it if needed."""
    combined_dir = resolve_graphics_dir_from_folder(json_folder) / "combined"
    combined_dir.mkdir(parents=True, exist_ok=True)
    return combined_dir


def resolve_combined_line_graphs_dir(json_folder: Path) -> Path:
    """Return graphics/combined/line_graphs output directory and create it if needed."""
    line_graphs_dir = resolve_combined_graphics_dir(json_folder) / "line_graphs"
    line_graphs_dir.mkdir(parents=True, exist_ok=True)
    return line_graphs_dir


def resolve_combined_bar_graphs_dir(json_folder: Path) -> Path:
    """Return graphics/combined/bar_graphs output directory and create it if needed."""
    bar_graphs_dir = resolve_combined_graphics_dir(json_folder) / "bar_graphs"
    bar_graphs_dir.mkdir(parents=True, exist_ok=True)
    return bar_graphs_dir


def resolve_distribution_graphics_dir(json_path: Path, distribution: str) -> Path:
    """Return graphics/<distribution> output directory and create it if needed."""
    distribution_dir = resolve_graphics_dir(json_path) / distribution
    distribution_dir.mkdir(parents=True, exist_ok=True)
    return distribution_dir


def extract_line_data(
    summary: Dict, error_type: str
) -> tuple[List[float], Dict[str, List[float]]]:
    """Return cross_method values and a per-method dict of values, in PERCENTILE_ORDER."""
    block = summary[error_type]

    cross_method_values: List[float] = [
        block["percentile_cross_method_final"][p]["value"]
        for p in PERCENTILE_ORDER
    ]

    by_method: Dict[str, List[float]] = {
        method: [
            block["percentile_by_method_final"][p][method]["value"]
            for p in PERCENTILE_ORDER
        ]
        for method in METHODS
    }

    return cross_method_values, by_method


def extract_bar_data(summary: Dict, error_type: str) -> Dict[str, float]:
    """Return method_final values for each method."""
    block = summary[error_type]["method_final"]
    return {method: block[method]["value"] for method in METHODS}


def load_distribution_summaries(json_folder: Path) -> Dict[str, Dict]:
    """Load all JSON summaries in a folder and key them by distribution name."""
    json_files = sorted(json_folder.glob("*.json"))
    if not json_files:
        raise ValueError(f"No JSON files found in folder: {json_folder}")

    summaries: Dict[str, Dict] = {}
    for json_file in json_files:
        with open(json_file, "r", encoding="utf-8") as f:
            summary = json.load(f)
        distribution = extract_distribution_name(summary["metadata"]["input_csv"])
        summaries[distribution] = summary

    required = {"beta", "triangular", "lognormal"}
    missing = required - set(summaries.keys())
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise ValueError(
            "Folder must include summaries for beta, triangular, and lognormal. "
            f"Missing: {missing_list}"
        )

    return summaries


def calculate_shared_ylim(
    curves_by_method: Dict[str, Dict[str, List[float]]],
    error_type: str,
) -> Tuple[float, float]:
    """Compute shared y-limits across all subplots for a given error type."""
    all_values: List[float] = []
    for method_curves in curves_by_method.values():
        for curve in method_curves.values():
            all_values.extend(curve)

    y_min = min(all_values)
    y_max = max(all_values)
    span = max(abs(y_max - y_min), 1.0)
    pad = span * 0.12

    if error_type == "absolute":
        return 0.0, y_max + pad
    return y_min - pad, y_max + pad


def calculate_shared_ylim_from_values(
    values_by_method: Dict[str, Dict[str, float]],
    error_type: str,
) -> Tuple[float, float]:
    """Compute shared y-limits across all method subplots for bar charts."""
    all_values: List[float] = []
    for method_values in values_by_method.values():
        all_values.extend(method_values.values())

    y_min = min(all_values)
    y_max = max(all_values)
    span = max(abs(y_max - y_min), 1.0)
    pad = span * 0.12

    if error_type == "absolute":
        return 0.0, y_max + pad
    return y_min - pad, y_max + pad


def plot_combined_method_comparison(
    distribution_summaries: Dict[str, Dict],
    error_type: str,
    output_path: Path,
) -> None:
    """Create one image with 3 method subplots and 3 distribution curves each."""
    x = np.arange(len(PERCENTILE_ORDER))
    distributions = ["beta", "triangular", "lognormal"]

    curves_by_method: Dict[str, Dict[str, List[float]]] = {method: {} for method in METHODS}
    for method in METHODS:
        for dist in distributions:
            block = distribution_summaries[dist][error_type]["percentile_by_method_final"]
            curves_by_method[method][dist] = [block[p][method]["value"] for p in PERCENTILE_ORDER]

    y_bottom, y_top = calculate_shared_ylim(curves_by_method, error_type)

    fig, axes = plt.subplots(1, 3, figsize=(18, 6), sharex=True, sharey=True)
    for idx, method in enumerate(METHODS):
        ax = axes[idx]
        for dist in distributions:
            ax.plot(
                x,
                curves_by_method[method][dist],
                label=dist.capitalize(),
                color=DISTRIBUTION_COLORS[dist],
                linewidth=2.0,
                linestyle=DISTRIBUTION_LINE_STYLES[dist],
                marker=DISTRIBUTION_MARKERS[dist],
                markersize=4.2,
                markeredgecolor="black",
                markeredgewidth=0.3,
            )

        ax.axhline(y=0, color="black", linewidth=0.8, linestyle="-", alpha=0.4)
        ax.set_ylim(y_bottom, y_top)
        ax.set_xticks(x)
        ax.set_xticklabels(PERCENTILE_LABELS, rotation=45, ha="right")
        ax.set_title(method.upper())
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        # With shared y-axis, force tick labels visible on every subplot.
        ax.tick_params(axis="y", labelleft=True)

        if idx == 0:
            label = "Signed Percent Error (%)" if error_type == "signed" else "Absolute Percent Error (%)"
            ax.set_ylabel(label)

    for ax in axes:
        ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.1f%%"))
        ax.set_xlabel("Percentile")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.96),
        ncol=3,
        frameon=True,
    )
    title_error = "Signed" if error_type == "signed" else "Absolute"
    fig.suptitle(
        f"{title_error} Percent Error by Method Across Beta, Triangular, and Lognormal",
        y=0.995,
    )

    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def plot_combined_method_bars(
    distribution_summaries: Dict[str, Dict],
    error_type: str,
    output_path: Path,
) -> None:
    """Create one image with 3 method subplots and 3 distribution bars each."""
    distributions = ["beta", "triangular", "lognormal"]
    x = np.arange(len(distributions))

    values_by_method: Dict[str, Dict[str, float]] = {method: {} for method in METHODS}
    for method in METHODS:
        for dist in distributions:
            values_by_method[method][dist] = distribution_summaries[dist][error_type]["method_final"][method]["value"]

    y_bottom, y_top = calculate_shared_ylim_from_values(values_by_method, error_type)

    fig, axes = plt.subplots(1, 3, figsize=(18, 6), sharex=True, sharey=True)
    legend_handles = [
        Patch(
            facecolor=DISTRIBUTION_COLORS[dist],
            edgecolor="white",
            hatch=DISTRIBUTION_HATCHES[dist],
            linewidth=0.9,
            label=dist.capitalize(),
        )
        for dist in distributions
    ]

    for idx, method in enumerate(METHODS):
        ax = axes[idx]
        method_values = [values_by_method[method][dist] for dist in distributions]
        colors = [DISTRIBUTION_COLORS[dist] for dist in distributions]

        bars = ax.bar(x, method_values, color=colors, edgecolor="white", linewidth=0.8, width=0.6)

        for bar, dist in zip(bars, distributions):
            bar.set_hatch(DISTRIBUTION_HATCHES[dist])

        label_offset = max((y_top - y_bottom) * 0.02, 0.2)
        for bar, val in zip(bars, method_values):
            label_y = val + (label_offset if val >= 0 else -label_offset)
            va = "bottom" if val >= 0 else "top"
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                label_y,
                f"{val:.2f}%",
                ha="center",
                va=va,
                fontsize=9,
            )

        ax.axhline(y=0, color="black", linewidth=0.8, linestyle="-", alpha=0.4)
        ax.set_ylim(y_bottom, y_top)
        ax.set_xticks(x)
        ax.set_xticklabels([dist.capitalize() for dist in distributions])
        ax.set_title(method.upper())
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.tick_params(axis="y", labelleft=True)

        if idx == 0:
            label = "Signed Percent Error (%)" if error_type == "signed" else "Absolute Percent Error (%)"
            ax.set_ylabel(label)

        ax.set_xlabel("Distribution")
        ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.1f%%"))

    fig.legend(
        handles=legend_handles,
        labels=[dist.capitalize() for dist in distributions],
        loc="upper center",
        bbox_to_anchor=(0.5, 0.96),
        ncol=3,
        frameon=True,
        handlelength=3.0,
        handleheight=1.7,
        borderpad=0.7,
        labelspacing=0.9,
        columnspacing=2.1,
        fontsize=12,
    )
    title_error = "Signed" if error_type == "signed" else "Absolute"
    fig.suptitle(
        f"{title_error} Mean Percent Error by Method Across Beta, Triangular, and Lognormal",
        y=0.995,
    )

    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def plot_combined_distribution_bars(
    distribution_summaries: Dict[str, Dict],
    error_type: str,
    output_paths: List[Path],
) -> None:
    """Create one image with 3 distribution subplots and 3 method bars each."""
    distributions = ["beta", "triangular", "lognormal"]
    x = np.arange(len(METHODS))

    values_by_distribution: Dict[str, Dict[str, float]] = {}
    for dist in distributions:
        values_by_distribution[dist] = {
            method: distribution_summaries[dist][error_type]["method_final"][method]["value"]
            for method in METHODS
        }

    all_values = [
        v
        for dist_vals in values_by_distribution.values()
        for v in dist_vals.values()
    ]
    y_min = min(all_values)
    y_max = max(all_values)
    span = max(abs(y_max - y_min), 1.0)
    pad = span * 0.15

    if error_type == "absolute":
        y_bottom, y_top = 0.0, y_max + pad
    else:
        y_bottom = y_min - pad if y_min < 0 else 0.0
        y_top = y_max + pad

    fig, axes = plt.subplots(1, 3, figsize=(18, 6), sharex=True, sharey=True)

    legend_handles = [
        Patch(
            facecolor=METHOD_COLORS[method],
            edgecolor="white",
            hatch=METHOD_HATCHES[method],
            linewidth=0.9,
            label=method.upper(),
        )
        for method in METHODS
    ]

    for idx, dist in enumerate(distributions):
        ax = axes[idx]
        dist_values = [values_by_distribution[dist][method] for method in METHODS]
        colors = [METHOD_COLORS[method] for method in METHODS]

        bars = ax.bar(x, dist_values, color=colors, edgecolor="white", linewidth=0.8, width=0.6)

        for bar, method in zip(bars, METHODS):
            bar.set_hatch(METHOD_HATCHES[method])

        label_offset = max((y_top - y_bottom) * 0.02, 0.2)
        for bar, val in zip(bars, dist_values):
            label_y = val + (label_offset if val >= 0 else -label_offset)
            va = "bottom" if val >= 0 else "top"
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                label_y,
                f"{val:.2f}%",
                ha="center",
                va=va,
                fontsize=9,
            )

        ax.axhline(y=0, color="black", linewidth=0.8, linestyle="-", alpha=0.4)
        ax.set_ylim(y_bottom, y_top)
        ax.set_xticks(x)
        ax.set_xticklabels([m.upper() for m in METHODS])
        ax.set_title(dist.capitalize())
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.tick_params(axis="y", labelleft=True)

        if idx == 0:
            label = "Signed Percent Error (%)" if error_type == "signed" else "Absolute Percent Error (%)"
            ax.set_ylabel(label)

        ax.set_xlabel("Method")
        ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.1f%%"))

    fig.legend(
        handles=legend_handles,
        labels=[m.upper() for m in METHODS],
        loc="upper center",
        bbox_to_anchor=(0.5, 0.96),
        ncol=3,
        frameon=True,
        handlelength=3.0,
        handleheight=1.7,
        borderpad=0.7,
        labelspacing=0.9,
        columnspacing=2.1,
        fontsize=12,
    )
    title_error = "Signed" if error_type == "signed" else "Absolute"
    fig.suptitle(
        f"{title_error} Mean Percent Error by Distribution Across PERT, BB2, and Lognormal",
        y=0.995,
    )

    fig.tight_layout(rect=[0, 0, 1, 0.88])
    for output_path in output_paths:
        fig.savefig(output_path, dpi=150)
    plt.close(fig)


def generate_combined_bar_graphics(json_folder: Path) -> None:
    """Generate combined method bar graph images from a folder of summary JSON files."""
    distribution_summaries = load_distribution_summaries(json_folder)
    bar_graphs_dir = resolve_combined_bar_graphs_dir(json_folder)

    for error_type in ("signed", "absolute"):
        filename = f"method_comparison_{error_type}_all_distributions_bars.eps"
        output_path = bar_graphs_dir / filename
        plot_combined_method_bars(
            distribution_summaries=distribution_summaries,
            error_type=error_type,
            output_path=output_path,
        )
        print(f"✓ {output_path}")


def generate_combined_distribution_bar_graphics(json_folder: Path) -> None:
    """Generate combined distribution bar graph images (grouped by distribution) from a folder."""
    distribution_summaries = load_distribution_summaries(json_folder)
    bar_graphs_dir = resolve_combined_bar_graphs_dir(json_folder)

    for error_type in ("signed", "absolute"):
        stem = f"distribution_comparison_{error_type}_all_methods_bars"
        eps_path = bar_graphs_dir / f"{stem}.eps"
        png_path = bar_graphs_dir / f"{stem}.png"
        plot_combined_distribution_bars(
            distribution_summaries=distribution_summaries,
            error_type=error_type,
            output_paths=[eps_path, png_path],
        )
        print(f"✓ {eps_path}")
        print(f"✓ {png_path}")


def generate_combined_graphics(json_folder: Path) -> None:
    """Generate combined method comparison images from a folder of summary JSON files."""
    distribution_summaries = load_distribution_summaries(json_folder)
    line_graphs_dir = resolve_combined_line_graphs_dir(json_folder)

    for error_type in ("signed", "absolute"):
        filename = f"method_comparison_{error_type}_all_distributions.eps"
        output_path = line_graphs_dir / filename
        plot_combined_method_comparison(
            distribution_summaries=distribution_summaries,
            error_type=error_type,
            output_path=output_path,
        )
        print(f"✓ {output_path}")

    generate_combined_bar_graphics(json_folder)
    generate_combined_distribution_bar_graphics(json_folder)


# ── Plot functions ─────────────────────────────────────────────────────────────

def plot_line_chart(
    cross_method_values: List[float],
    by_method: Dict[str, List[float]],
    error_type: str,
    distribution: str,
    output_path: Path,
) -> None:
    x = np.arange(len(PERCENTILE_ORDER))

    fig, ax = plt.subplots(figsize=FIGURE_SIZE)

    # Individual method lines (solid)
    for method in METHODS:
        ax.plot(
            x,
            by_method[method],
            label=method.upper(),
            color=METHOD_COLORS[method],
            linewidth=1.8,
            linestyle=SINGLE_CURVE_STYLES[method]["linestyle"],
            marker=SINGLE_CURVE_STYLES[method]["marker"],
            markersize=4.2,
            markeredgecolor="black",
            markeredgewidth=0.3,
        )

    # Cross-method line (dashed, thicker)
    ax.plot(
        x,
        cross_method_values,
        label="Cross-Method Avg",
        color=METHOD_COLORS["cross_method"],
        linewidth=2.6,
        linestyle=SINGLE_CURVE_STYLES["cross_method"]["linestyle"],
        marker=SINGLE_CURVE_STYLES["cross_method"]["marker"],
        markersize=4.8,
        markeredgecolor="black",
        markeredgewidth=0.3,
    )

    ax.axhline(y=0, color="black", linewidth=0.8, linestyle="-", alpha=0.4)
    ax.set_xticks(x)
    ax.set_xticklabels(PERCENTILE_LABELS, rotation=45, ha="right")
    ax.set_xlabel("Percentile")
    ax.set_ylabel("Signed Percent Error (%)" if error_type == "signed" else "Absolute Percent Error (%)")

    if error_type == "absolute":
        ax.set_ylim(bottom=0)

    title_error = "Signed" if error_type == "signed" else "Absolute"
    ax.set_title(
        f"{distribution.capitalize()} Distribution — {title_error} Percent Error by Percentile"
    )
    ax.legend(loc="best")
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.1f%%"))
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def plot_bar_chart(
    bar_data: Dict[str, float],
    error_type: str,
    distribution: str,
    output_path: Path,
) -> None:
    methods = list(bar_data.keys())
    values = [bar_data[m] for m in methods]
    colors = [METHOD_COLORS[m] for m in methods]

    x = np.arange(len(methods))
    width = 0.5

    fig, ax = plt.subplots(figsize=FIGURE_SIZE)

    bars = ax.bar(x, values, width=width, color=colors, edgecolor="white", linewidth=0.8)

    for bar, method in zip(bars, methods):
        bar.set_hatch(METHOD_HATCHES[method])

    # Value labels on each bar
    for bar, val in zip(bars, values):
        label_y = val + (0.3 if val >= 0 else -0.3)
        va = "bottom" if val >= 0 else "top"
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            label_y,
            f"{val:.2f}%",
            ha="center",
            va=va,
            fontsize=9,
        )

    ax.axhline(y=0, color="black", linewidth=1.0, linestyle="-")
    ax.set_xticks(x)
    ax.set_xticklabels([m.upper() for m in methods])
    ax.set_xlabel("Method")
    ax.set_ylabel("Signed Percent Error (%)" if error_type == "signed" else "Absolute Percent Error (%)")

    # Add 15% padding beyond the extreme bar values so data labels don't crowd the axis
    data_min = min(values)
    data_max = max(values)
    data_span = max(abs(data_max - data_min), 1.0)
    pad = data_span * 0.15
    if error_type == "absolute":
        ax.set_ylim(bottom=0, top=data_max + pad)
    else:
        ax.set_ylim(
            bottom=data_min - pad if data_min < 0 else 0,
            top=data_max + pad,
        )

    title_error = "Signed" if error_type == "signed" else "Absolute"
    ax.set_title(
        f"{distribution.capitalize()} Distribution — {title_error} Mean Percent Error by Method"
    )
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.1f%%"))
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


# ── Orchestration ──────────────────────────────────────────────────────────────

def generate_graphics(json_path: Path) -> None:
    with open(json_path, "r", encoding="utf-8") as f:
        summary = json.load(f)

    distribution = extract_distribution_name(summary["metadata"]["input_csv"])
    graphics_dir = resolve_distribution_graphics_dir(json_path, distribution)

    for error_type in ("signed", "absolute"):
        cross_method_values, by_method = extract_line_data(summary, error_type)
        bar_data = extract_bar_data(summary, error_type)

        line_path = graphics_dir / f"{distribution}_{error_type}_line.eps"
        bar_path = graphics_dir / f"{distribution}_{error_type}_bar.eps"

        plot_line_chart(
            cross_method_values=cross_method_values,
            by_method=by_method,
            error_type=error_type,
            distribution=distribution,
            output_path=line_path,
        )
        print(f"✓ {line_path}")

        plot_bar_chart(
            bar_data=bar_data,
            error_type=error_type,
            distribution=distribution,
            output_path=bar_path,
        )
        print(f"✓ {bar_path}")


def main() -> None:
    args = parse_args()
    input_path = Path(args.input_path).expanduser().resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Input path not found: {input_path}")

    if input_path.is_dir():
        generate_combined_graphics(input_path)
        print("\nCombined graphics generated successfully.")
    elif input_path.is_file():
        if not input_path.suffix.lower() == ".json":
            raise ValueError(f"Input must be a .json file: {input_path}")
        generate_graphics(input_path)
        print("\nAll graphics generated successfully.")
    else:
        raise ValueError(f"Input path is neither file nor directory: {input_path}")


if __name__ == "__main__":
    main()
