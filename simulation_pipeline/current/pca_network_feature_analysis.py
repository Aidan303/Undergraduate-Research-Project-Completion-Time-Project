from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


BASE_FEATURES: List[str] = ["SP", "LA", "AD", "TF", "network_most_likely"]
DISTRIBUTION_SOURCE: List[str] = ["is_beta", "is_lognormal"]
ONE_HOT_DIST: List[str] = ["dist_beta", "dist_lognormal", "dist_triangular"]
NODE_COL = "number_of_nodes"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="PCA analysis for network-only features from Master_Output_File_CSV_Version.csv."
    )
    parser.add_argument(
        "--input-csv",
        type=str,
        default=str(
            Path(__file__).resolve().parent
            / "output"
            / "Output 10k Sims Divide by 2"
            / "Master_Output_File_CSV_Version.csv"
        ),
        help="Path to Master_Output_File_CSV_Version.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Output directory. Defaults to <input_csv_parent>/PCA_analysis",
    )
    parser.add_argument(
        "--variance-threshold",
        type=float,
        default=0.95,
        help="Cumulative explained variance threshold for retained PCs.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="DPI for PNG figures.",
    )
    parser.add_argument(
        "--random-state",
        type=int,
        default=42,
        help="Accepted for reproducibility policy; PCA here is deterministic (svd_solver=full).",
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
    required = [*BASE_FEATURES, *DISTRIBUTION_SOURCE]
    missing = [col for col in required if col not in df.columns]
    if missing:
        missing_text = "\n".join(f"- {col}" for col in missing)
        raise ValueError(f"Input CSV is missing required columns:\n{missing_text}")


def build_feature_matrix(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()

    work["dist_beta"] = pd.to_numeric(work["is_beta"], errors="coerce").fillna(0.0)
    work["dist_lognormal"] = pd.to_numeric(work["is_lognormal"], errors="coerce").fillna(0.0)

    work["dist_beta"] = (work["dist_beta"] >= 0.5).astype(int)
    work["dist_lognormal"] = (work["dist_lognormal"] >= 0.5).astype(int)
    work["dist_triangular"] = (
        (work["dist_beta"] == 0) & (work["dist_lognormal"] == 0)
    ).astype(int)

    work[NODE_COL] = 30

    feature_cols = [*BASE_FEATURES, *ONE_HOT_DIST, NODE_COL]
    feature_df = work[feature_cols].apply(pd.to_numeric, errors="coerce")

    # Median-impute missing values per feature.
    for col in feature_df.columns:
        feature_df[col] = feature_df[col].fillna(feature_df[col].median())

    return feature_df


def fit_pca(feature_df: pd.DataFrame) -> tuple[PCA, np.ndarray, StandardScaler, np.ndarray, int]:
    scaler = StandardScaler()
    x_scaled = scaler.fit_transform(feature_df)

    pca_full = PCA(svd_solver="full")
    scores_full = pca_full.fit_transform(x_scaled)

    cumulative = np.cumsum(pca_full.explained_variance_ratio_)
    return pca_full, scores_full, scaler, cumulative, x_scaled.shape[1]


def retained_component_count(cumulative: np.ndarray, threshold: float) -> int:
    if threshold <= 0 or threshold > 1:
        raise ValueError("variance-threshold must be in (0, 1].")
    return int(np.argmax(cumulative >= threshold) + 1)


def export_tables(
    output_dir: Path,
    feature_df: pd.DataFrame,
    pca_full: PCA,
    scores_full: np.ndarray,
    n_retained: int,
) -> pd.DataFrame:
    feature_df.to_csv(output_dir / "pca_feature_matrix.csv", index=False)

    explained_df = pd.DataFrame(
        {
            "component": [f"PC{i + 1}" for i in range(len(pca_full.explained_variance_ratio_))],
            "explained_variance_ratio": pca_full.explained_variance_ratio_,
            "cumulative_explained_variance": np.cumsum(pca_full.explained_variance_ratio_),
            "eigenvalue": pca_full.explained_variance_,
        }
    )
    explained_df.to_csv(output_dir / "pca_explained_variance.csv", index=False)

    loadings_full = pd.DataFrame(
        pca_full.components_.T,
        index=feature_df.columns,
        columns=[f"PC{i + 1}" for i in range(pca_full.components_.shape[0])],
    )
    loadings_full.to_csv(output_dir / "pca_loadings_full.csv", index=True)

    loadings_retained = loadings_full.iloc[:, :n_retained]
    loadings_retained.to_csv(output_dir / "pca_loadings_retained.csv", index=True)

    scores_retained_df = pd.DataFrame(
        scores_full[:, :n_retained],
        columns=[f"PC{i + 1}" for i in range(n_retained)],
    )
    scores_retained_df.to_csv(output_dir / "pca_scores_retained.csv", index=False)

    weights = pca_full.explained_variance_ratio_[:n_retained]
    abs_loadings = np.abs(loadings_retained.values)
    weighted_contrib = abs_loadings * weights
    feature_importance = weighted_contrib.sum(axis=1)
    feature_importance = feature_importance / feature_importance.sum()

    importance_df = pd.DataFrame(
        {
            "feature": loadings_retained.index,
            "importance": feature_importance,
        }
    ).sort_values("importance", ascending=False)
    importance_df.to_csv(output_dir / "pca_feature_importance.csv", index=False)

    return loadings_retained


def plot_scree(pca_full: PCA, n_retained: int, output_dir: Path, dpi: int) -> None:
    n_components = len(pca_full.explained_variance_ratio_)
    x = np.arange(1, n_components + 1)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(
        x,
        pca_full.explained_variance_ratio_,
        color="#c7c7c7",
        edgecolor="black",
        linewidth=0.8,
        hatch="/",
    )
    ax.axvline(n_retained + 0.5, color="black", linestyle="--", linewidth=1.2)
    ax.set_xlabel("Principal Component")
    ax.set_ylabel("Explained Variance Ratio")
    ax.set_title("Scree Plot")
    ax.set_xticks(x)
    ax.grid(axis="y", linestyle=":", linewidth=0.6)

    save_png_and_eps(fig, output_dir / "scree_plot", dpi)
    plt.close(fig)


def plot_cumulative_variance(
    pca_full: PCA,
    n_retained: int,
    threshold: float,
    output_dir: Path,
    dpi: int,
) -> None:
    cum = np.cumsum(pca_full.explained_variance_ratio_)
    x = np.arange(1, len(cum) + 1)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(
        x,
        cum,
        color="black",
        linewidth=1.5,
        marker="o",
        markerfacecolor="white",
        markeredgecolor="black",
        markersize=4,
    )
    ax.axhline(threshold, color="black", linestyle="--", linewidth=1.0)
    ax.axvline(n_retained + 0.5, color="black", linestyle="--", linewidth=1.0)
    ax.set_xlabel("Principal Component")
    ax.set_ylabel("Cumulative Explained Variance")
    ax.set_title("Cumulative Explained Variance")
    ax.set_ylim(0.0, 1.02)
    ax.set_xticks(x)
    ax.grid(axis="y", linestyle=":", linewidth=0.6)

    save_png_and_eps(fig, output_dir / "cumulative_explained_variance", dpi)
    plt.close(fig)


def plot_retained_loadings_heatmap(loadings_retained: pd.DataFrame, output_dir: Path, dpi: int) -> None:
    values = loadings_retained.values
    n_rows, n_cols = values.shape

    fig_w = max(8.0, 1.2 * n_cols + 4.0)
    fig_h = max(5.0, 0.45 * n_rows + 2.0)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    im = ax.imshow(values, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto", interpolation="nearest")

    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(loadings_retained.columns)
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(loadings_retained.index)
    ax.set_xlabel("Principal Components (Retained)")
    ax.set_ylabel("Features")
    ax.set_title("Loadings Heatmap (Retained Components)")

    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("Loading")

    save_png_and_eps(fig, output_dir / "loadings_heatmap_retained", dpi)
    plt.close(fig)


def write_summary(
    output_dir: Path,
    feature_df: pd.DataFrame,
    pca_full: PCA,
    n_retained: int,
    threshold: float,
) -> None:
    explained = pca_full.explained_variance_ratio_
    cum = np.cumsum(explained)
    retained_cum = float(cum[n_retained - 1])

    importance_df = pd.read_csv(output_dir / "pca_feature_importance.csv")
    top_features = importance_df.head(5)

    lines: List[str] = []
    lines.append("# PCA Network Feature Analysis Summary")
    lines.append("")
    lines.append("## Configuration")
    lines.append(f"- Input rows: {len(feature_df)}")
    lines.append(f"- Input features: {feature_df.shape[1]}")
    lines.append(f"- Variance threshold: {threshold:.2%}")
    lines.append(f"- Retained components: {n_retained}")
    lines.append(f"- Cumulative explained variance (retained): {retained_cum:.2%}")
    lines.append("")

    lines.append("## Retained Component Variance")
    for i in range(n_retained):
        lines.append(
            f"- PC{i + 1}: {explained[i]:.4f} ({explained[i] * 100:.2f}%), cumulative={cum[i]:.4f}"
        )
    lines.append("")

    lines.append("## Top Feature Importance (Weighted Loading Contribution)")
    for _, row in top_features.iterrows():
        lines.append(f"- {row['feature']}: {row['importance']:.4f}")
    lines.append("")

    lines.append("## Generated Files")
    lines.append("- pca_feature_matrix.csv")
    lines.append("- pca_explained_variance.csv")
    lines.append("- pca_loadings_full.csv")
    lines.append("- pca_loadings_retained.csv")
    lines.append("- pca_scores_retained.csv")
    lines.append("- pca_feature_importance.csv")
    lines.append("- pca_summary.md")
    lines.append("- scree_plot.png / scree_plot.eps")
    lines.append("- cumulative_explained_variance.png / cumulative_explained_variance.eps")
    lines.append("- loadings_heatmap_retained.png / loadings_heatmap_retained.eps")

    (output_dir / "pca_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    input_csv = Path(args.input_csv).expanduser().resolve()
    if not input_csv.exists():
        raise FileNotFoundError(f"Input CSV not found: {input_csv}")

    output_dir = (
        Path(args.output_dir).expanduser().resolve()
        if args.output_dir is not None
        else input_csv.parent / "PCA_analysis"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    apply_plot_style()

    df = pd.read_csv(input_csv)
    validate_schema(df)
    feature_df = build_feature_matrix(df)

    pca_full, scores_full, _scaler, cumulative, _n_features = fit_pca(feature_df)
    n_retained = retained_component_count(cumulative, args.variance_threshold)

    loadings_retained = export_tables(
        output_dir=output_dir,
        feature_df=feature_df,
        pca_full=pca_full,
        scores_full=scores_full,
        n_retained=n_retained,
    )

    plot_scree(pca_full, n_retained, output_dir, args.dpi)
    plot_cumulative_variance(pca_full, n_retained, args.variance_threshold, output_dir, args.dpi)
    plot_retained_loadings_heatmap(loadings_retained, output_dir, args.dpi)
    write_summary(output_dir, feature_df, pca_full, n_retained, args.variance_threshold)

    print("PCA analysis complete.")
    print(f"Input CSV: {input_csv}")
    print(f"Output directory: {output_dir}")
    print(f"Feature matrix shape: {feature_df.shape}")
    print(f"Retained components (threshold={args.variance_threshold:.2%}): {n_retained}")
    print(f"Cumulative explained variance: {cumulative[n_retained - 1]:.4f}")


if __name__ == "__main__":
    main()
