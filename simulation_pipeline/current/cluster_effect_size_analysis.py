from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


METHODS: List[str] = ["pert", "bb2", "lognormal"]
MAPE_COLS: Dict[str, str] = {
    "pert": "mape_pert",
    "bb2": "mape_bb2",
    "lognormal": "mape_lognormal",
}
COMPARISONS: List[Tuple[str, str]] = [
    ("bb2", "pert"),
    ("bb2", "lognormal"),
    ("lognormal", "pert"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Compute per-cluster paired effect sizes and bootstrap confidence intervals "
            "for method MAPE differences."
        )
    )
    parser.add_argument(
        "--input-csv",
        type=str,
        default=str(
            Path(__file__).resolve().parent
            / "output"
            / "Output 10k Sims Divide by 2"
            / "Cluster_analysis"
            / "clustering_results_w125(Best Weights)"
            / "network_clusters_row_level.csv"
        ),
        help="Path to network_clusters_row_level.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Output directory. Defaults to <input_csv_parent>/effect_size_analysis",
    )
    parser.add_argument(
        "--n-bootstrap",
        type=int,
        default=2000,
        help="Bootstrap draws per cluster/comparison.",
    )
    parser.add_argument(
        "--ci-level",
        type=float,
        default=0.95,
        help="Confidence interval level (for example 0.95).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for bootstrap reproducibility.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="PNG figure DPI.",
    )
    return parser.parse_args()


def apply_plot_style() -> None:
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
            "legend.frameon": True,
            "legend.edgecolor": "black",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def save_png_and_eps(fig: plt.Figure, output_base: Path, dpi: int) -> None:
    fig.savefig(output_base.with_suffix(".png"), dpi=dpi, bbox_inches="tight")
    fig.savefig(output_base.with_suffix(".eps"), format="eps", bbox_inches="tight")


def validate_schema(df: pd.DataFrame) -> None:
    required = ["cluster_id", *MAPE_COLS.values()]
    missing = [col for col in required if col not in df.columns]
    if missing:
        missing_text = "\n".join(f"- {m}" for m in missing)
        raise ValueError(f"Input CSV is missing required columns:\n{missing_text}")


def paired_effect_size(diff: np.ndarray) -> float:
    sd = np.std(diff, ddof=1)
    if sd <= 0:
        return 0.0
    return float(np.mean(diff) / sd)


def bootstrap_ci(
    diff: np.ndarray,
    n_bootstrap: int,
    ci_level: float,
    rng: np.random.Generator,
) -> Tuple[float, float, float, float]:
    n = diff.size
    if n == 0:
        return np.nan, np.nan, np.nan, np.nan

    boot_mean = np.empty(n_bootstrap, dtype=float)
    boot_d = np.empty(n_bootstrap, dtype=float)

    for i in range(n_bootstrap):
        sample_idx = rng.integers(0, n, size=n)
        sample = diff[sample_idx]
        boot_mean[i] = float(np.mean(sample))
        boot_d[i] = paired_effect_size(sample)

    alpha = 1.0 - ci_level
    low_q = 100.0 * (alpha / 2.0)
    high_q = 100.0 * (1.0 - alpha / 2.0)

    mean_ci_low, mean_ci_high = np.percentile(boot_mean, [low_q, high_q])
    d_ci_low, d_ci_high = np.percentile(boot_d, [low_q, high_q])

    return float(mean_ci_low), float(mean_ci_high), float(d_ci_low), float(d_ci_high)


def analyze_cluster_effects(
    df: pd.DataFrame,
    comparisons: List[Tuple[str, str]],
    n_bootstrap: int,
    ci_level: float,
    seed: int,
) -> pd.DataFrame:
    rows: List[Dict[str, object]] = []

    for cluster_id, group in df.groupby("cluster_id"):
        group = group.copy()

        for method_a, method_b in comparisons:
            col_a = MAPE_COLS[method_a]
            col_b = MAPE_COLS[method_b]
            comp = group[[col_a, col_b]].dropna()

            diff = (comp[col_a].to_numpy(dtype=float) - comp[col_b].to_numpy(dtype=float))
            n_rows = int(diff.size)
            if n_rows == 0:
                rows.append(
                    {
                        "cluster_id": int(cluster_id),
                        "comparison": f"{method_a}_minus_{method_b}",
                        "n_rows": 0,
                        "mean_diff_mape": np.nan,
                        "mean_diff_ci_low": np.nan,
                        "mean_diff_ci_high": np.nan,
                        "paired_d": np.nan,
                        "paired_d_ci_low": np.nan,
                        "paired_d_ci_high": np.nan,
                        "better_method": "unknown",
                    }
                )
                continue

            mean_diff = float(np.mean(diff))
            d_val = paired_effect_size(diff)

            # Comparison-specific RNG seed for deterministic reproducibility.
            local_seed = seed + int(cluster_id) * 1000 + hash((method_a, method_b)) % 997
            rng = np.random.default_rng(local_seed)
            mean_ci_low, mean_ci_high, d_ci_low, d_ci_high = bootstrap_ci(
                diff=diff,
                n_bootstrap=n_bootstrap,
                ci_level=ci_level,
                rng=rng,
            )

            better_method = method_a if mean_diff < 0 else method_b
            if np.isclose(mean_diff, 0.0):
                better_method = "tie"

            rows.append(
                {
                    "cluster_id": int(cluster_id),
                    "comparison": f"{method_a}_minus_{method_b}",
                    "n_rows": n_rows,
                    "mean_diff_mape": mean_diff,
                    "mean_diff_ci_low": mean_ci_low,
                    "mean_diff_ci_high": mean_ci_high,
                    "paired_d": d_val,
                    "paired_d_ci_low": d_ci_low,
                    "paired_d_ci_high": d_ci_high,
                    "better_method": better_method,
                }
            )

    out = pd.DataFrame(rows).sort_values(["cluster_id", "comparison"]).reset_index(drop=True)
    return out


def make_forest_plot(
    effects_df: pd.DataFrame,
    comparison: str,
    output_dir: Path,
    dpi: int,
) -> None:
    sub = effects_df[effects_df["comparison"] == comparison].copy().sort_values("cluster_id")
    if sub.empty:
        return

    y = np.arange(len(sub))
    x = sub["mean_diff_mape"].to_numpy(dtype=float)
    xerr_low = x - sub["mean_diff_ci_low"].to_numpy(dtype=float)
    xerr_high = sub["mean_diff_ci_high"].to_numpy(dtype=float) - x

    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.errorbar(
        x,
        y,
        xerr=[xerr_low, xerr_high],
        fmt="o",
        color="black",
        ecolor="black",
        elinewidth=1.0,
        capsize=3,
        markersize=5,
    )
    ax.axvline(0.0, color="black", linestyle="--", linewidth=1.0)

    ax.set_yticks(y)
    ax.set_yticklabels([f"Cluster {int(c)}" for c in sub["cluster_id"].tolist()])
    ax.set_xlabel("Mean Difference in MAPE (method_a - method_b)")
    ax.set_title(f"Per-Cluster Mean Difference with {int(100*(0.95))}% CI: {comparison}")
    ax.grid(axis="x", linestyle=":", linewidth=0.6)

    base = output_dir / f"forest_{comparison}"
    save_png_and_eps(fig, base, dpi)
    plt.close(fig)


def make_effect_size_bar_plot(
    effects_df: pd.DataFrame,
    comparison: str,
    output_dir: Path,
    dpi: int,
) -> None:
    sub = effects_df[effects_df["comparison"] == comparison].copy().sort_values("cluster_id")
    if sub.empty:
        return

    x = np.arange(len(sub))
    vals = sub["paired_d"].to_numpy(dtype=float)

    fig, ax = plt.subplots(figsize=(10, 6.5))
    bars = ax.bar(
        x,
        vals,
        color="#c7c7c7",
        edgecolor="black",
        linewidth=0.9,
        hatch="/",
    )
    ax.axhline(0.0, color="black", linestyle="--", linewidth=1.0)

    ax.set_xticks(x)
    ax.set_xticklabels([str(int(c)) for c in sub["cluster_id"].tolist()])
    ax.set_xlabel("Cluster ID")
    ax.set_ylabel("Paired Effect Size (d)")
    ax.set_title(f"Per-Cluster Paired Effect Size: {comparison}")
    ax.grid(axis="y", linestyle=":", linewidth=0.6)

    # Add value labels with small offset.
    y_range = max(1e-6, float(np.max(np.abs(vals))))
    pad = 0.04 * y_range
    for bar, v in zip(bars, vals):
        y_text = v + pad if v >= 0 else v - pad
        va = "bottom" if v >= 0 else "top"
        ax.text(bar.get_x() + bar.get_width() / 2.0, y_text, f"{v:.2f}", ha="center", va=va, fontsize=8)

    base = output_dir / f"effect_size_{comparison}"
    save_png_and_eps(fig, base, dpi)
    plt.close(fig)


def write_summary_markdown(
    effects_df: pd.DataFrame,
    output_dir: Path,
    ci_level: float,
    n_bootstrap: int,
) -> None:
    lines: List[str] = []
    lines.append("# Per-Cluster Effect Size and Confidence Interval Summary")
    lines.append("")
    lines.append("## Method")
    lines.append(f"- Metric: row-level MAPE differences per cluster")
    lines.append(f"- Comparisons: {', '.join([f'{a}-minus-{b}' for a, b in COMPARISONS])}")
    lines.append(f"- Confidence level: {ci_level:.2%}")
    lines.append(f"- Bootstrap draws per cluster/comparison: {n_bootstrap}")
    lines.append("")

    lines.append("## Interpretation")
    lines.append("- mean_diff_mape < 0 means the first method in the comparison has lower MAPE (better).")
    lines.append("- If the confidence interval for mean_diff_mape excludes 0, the direction is more stable.")
    lines.append("- paired_d is the paired standardized effect size for row-level differences.")
    lines.append("")

    lines.append("## Quick Cluster-Level Winners by Comparison")
    for comparison in sorted(effects_df["comparison"].unique()):
        sub = effects_df[effects_df["comparison"] == comparison].copy().sort_values("cluster_id")
        winners = sub["better_method"].value_counts().to_dict()
        lines.append(f"- {comparison}: {winners}")
    lines.append("")

    lines.append("## Generated Files")
    lines.append("- per_cluster_effect_sizes.csv")
    for method_a, method_b in COMPARISONS:
        comp_name = f"{method_a}_minus_{method_b}"
        lines.append(f"- forest_{comp_name}.png / forest_{comp_name}.eps")
        lines.append(f"- effect_size_{comp_name}.png / effect_size_{comp_name}.eps")

    (output_dir / "effect_size_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    input_csv = Path(args.input_csv).expanduser().resolve()
    if not input_csv.exists():
        raise FileNotFoundError(f"Input CSV not found: {input_csv}")

    output_dir = (
        Path(args.output_dir).expanduser().resolve()
        if args.output_dir is not None
        else input_csv.parent / "effect_size_analysis"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.n_bootstrap < 200:
        raise ValueError("n-bootstrap should be at least 200 for stable intervals.")
    if args.ci_level <= 0 or args.ci_level >= 1:
        raise ValueError("ci-level must be in (0, 1).")

    apply_plot_style()

    df = pd.read_csv(input_csv)
    validate_schema(df)

    # Numeric safety for MAPE columns and cluster IDs.
    for col in MAPE_COLS.values():
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["cluster_id"] = pd.to_numeric(df["cluster_id"], errors="coerce")
    df = df.dropna(subset=["cluster_id"]).copy()
    df["cluster_id"] = df["cluster_id"].astype(int)

    effects_df = analyze_cluster_effects(
        df=df,
        comparisons=COMPARISONS,
        n_bootstrap=args.n_bootstrap,
        ci_level=args.ci_level,
        seed=args.seed,
    )
    effects_df.to_csv(output_dir / "per_cluster_effect_sizes.csv", index=False)

    for method_a, method_b in COMPARISONS:
        comparison = f"{method_a}_minus_{method_b}"
        make_forest_plot(effects_df, comparison, output_dir, args.dpi)
        make_effect_size_bar_plot(effects_df, comparison, output_dir, args.dpi)

    write_summary_markdown(
        effects_df=effects_df,
        output_dir=output_dir,
        ci_level=args.ci_level,
        n_bootstrap=args.n_bootstrap,
    )

    print("Per-cluster effect size analysis complete.")
    print(f"Input CSV: {input_csv}")
    print(f"Output directory: {output_dir}")
    print(f"Rows analyzed: {len(df)}")
    print(f"Bootstrap draws per comparison: {args.n_bootstrap}")
    print(f"CI level: {args.ci_level:.2%}")


if __name__ == "__main__":
    main()
