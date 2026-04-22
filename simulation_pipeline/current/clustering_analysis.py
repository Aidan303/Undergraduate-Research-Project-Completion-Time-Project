from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text


METHODS: List[str] = ["pert", "bb2", "lognormal"]
COMPLEXITY_FEATURES: List[str] = ["SP", "LA", "AD", "TF"]
DUMMY_FEATURES: List[str] = ["is_beta", "is_lognormal"]

DEFAULT_INPUT_CSV = (
	Path(__file__).resolve().parent
	/ "output"
	/ "Output 10k Sims Divide by 2"
	/ "Master_Output_File_CSV_Version.csv"
)


def parse_args() -> argparse.Namespace:
	parser = argparse.ArgumentParser(
		description=(
			"Cluster networks with hierarchical clustering and compare method "
			"performance using mean absolute percent error (MAPE)."
		)
	)
	parser.add_argument(
		"--input-csv",
		type=str,
		default=str(DEFAULT_INPUT_CSV),
		help="Path to Master_Output_File_CSV_Version.csv.",
	)
	parser.add_argument(
		"--output-dir",
		type=str,
		default=None,
		help="Optional output directory. Defaults to input_csv parent / clustering_results.",
	)
	parser.add_argument(
		"--k-min",
		type=int,
		default=2,
		help="Minimum cluster count candidate for silhouette selection.",
	)
	parser.add_argument(
		"--k-max",
		type=int,
		default=10,
		help="Maximum cluster count candidate for silhouette selection.",
	)
	parser.add_argument(
		"--complexity-weight",
		type=float,
		default=1.0,
		help="Weight multiplier for SP/LA/AD/TF after standardization.",
	)
	parser.add_argument(
		"--dummy-weight",
		type=float,
		default=0.5,
		help="Weight multiplier for distribution dummy features after standardization.",
	)
	parser.add_argument(
		"--eps",
		type=float,
		default=1e-9,
		help="Small denominator threshold for safe percent-error computation.",
	)
	parser.add_argument(
		"--test-size",
		type=float,
		default=0.2,
		help="Holdout fraction for Phase 2 decision-tree evaluation.",
	)
	parser.add_argument(
		"--tree-max-depth",
		type=int,
		default=4,
		help="Maximum depth for decision-tree prototype.",
	)
	parser.add_argument(
		"--random-state",
		type=int,
		default=42,
		help="Random seed for reproducible splitting/modeling.",
	)
	return parser.parse_args()


def percentile_sort_key(percentile_token: str) -> Tuple[int, str]:
	if percentile_token.startswith("p"):
		try:
			return (int(percentile_token[1:].replace("_", "")), percentile_token)
		except ValueError:
			pass
	return (10_000, percentile_token)


def extract_percentile_token(column_name: str, prefix: str) -> str | None:
	pattern = re.compile(rf"^{re.escape(prefix)}_(p\d+(?:_\d+)?)$")
	match = pattern.match(column_name)
	if not match:
		return None
	return match.group(1)


def validate_base_schema(df: pd.DataFrame) -> None:
	required_cols = ["source_file", *COMPLEXITY_FEATURES, *DUMMY_FEATURES]
	missing = [col for col in required_cols if col not in df.columns]
	if missing:
		missing_display = "\n".join(f"- {col}" for col in missing)
		raise ValueError(f"Input CSV is missing required base columns:\n{missing_display}")


def build_percentile_column_map(
	columns: Sequence[str],
) -> Tuple[List[str], Dict[str, Dict[str, str]], Dict[str, str]]:
	method_maps: Dict[str, Dict[str, str]] = {method: {} for method in METHODS}
	for method in METHODS:
		for col in columns:
			token = extract_percentile_token(col, method)
			if token is not None:
				method_maps[method][token] = col

	sim_map: Dict[str, str] = {}
	for col in columns:
		token = extract_percentile_token(col, "sim")
		if token is not None:
			sim_map[token] = col

	common_tokens = set(sim_map.keys())
	for method in METHODS:
		common_tokens &= set(method_maps[method].keys())

	if not common_tokens:
		raise ValueError(
			"No shared percentile columns found across sim/pert/bb2/lognormal. "
			"Expected columns such as method_p50 and sim_p50."
		)

	ordered_tokens = sorted(common_tokens, key=percentile_sort_key)
	return ordered_tokens, method_maps, sim_map


def compute_row_mape_columns(
	df: pd.DataFrame,
	percentile_tokens: Sequence[str],
	method_maps: Dict[str, Dict[str, str]],
	sim_map: Dict[str, str],
	eps: float,
) -> pd.DataFrame:
	out: Dict[str, pd.Series] = {}

	for method in METHODS:
		ape_cols: List[pd.Series] = []
		for token in percentile_tokens:
			method_col = method_maps[method][token]
			sim_col = sim_map[token]

			method_vals = pd.to_numeric(df[method_col], errors="coerce")
			sim_vals = pd.to_numeric(df[sim_col], errors="coerce")

			valid_denom = sim_vals.abs() > eps
			ape = pd.Series(np.nan, index=df.index, dtype=float)
			ape.loc[valid_denom] = (
				(method_vals.loc[valid_denom] - sim_vals.loc[valid_denom]).abs()
				/ sim_vals.loc[valid_denom].abs()
			) * 100.0
			ape_cols.append(ape)

		ape_matrix = pd.concat(ape_cols, axis=1)
		out[f"mape_{method}"] = ape_matrix.mean(axis=1, skipna=True)

	mape_df = pd.DataFrame(out)
	all_nan_rows = mape_df.isna().all(axis=1)
	best_method = mape_df.idxmin(axis=1).str.replace("mape_", "", regex=False)
	best_method.loc[all_nan_rows] = np.nan
	mape_df["best_method"] = best_method
	return mape_df


def normalize_distribution_columns(df: pd.DataFrame) -> pd.DataFrame:
	out = df.copy()
	for col in DUMMY_FEATURES:
		out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0.0)

	# Keep dummies binary and resilient to small numeric noise.
	out["is_beta"] = (out["is_beta"] >= 0.5).astype(int)
	out["is_lognormal"] = (out["is_lognormal"] >= 0.5).astype(int)
	out["distribution"] = np.where(
		out["is_beta"] == 1,
		"beta",
		np.where(out["is_lognormal"] == 1, "lognormal", "triangular"),
	)
	return out


def build_weighted_feature_matrix(
	df: pd.DataFrame,
	complexity_weight: float,
	dummy_weight: float,
) -> Tuple[pd.DataFrame, np.ndarray, np.ndarray]:
	feature_cols = [*COMPLEXITY_FEATURES, *DUMMY_FEATURES]
	features = df[feature_cols].apply(pd.to_numeric, errors="coerce")
	features = features.fillna(features.median(numeric_only=True))

	scaler = StandardScaler()
	x_scaled = scaler.fit_transform(features)

	weights = np.array(
		[
			complexity_weight,
			complexity_weight,
			complexity_weight,
			complexity_weight,
			dummy_weight,
			dummy_weight,
		],
		dtype=float,
	)
	x_weighted = x_scaled * weights
	return features, x_weighted, weights


def choose_cluster_count(
	x_weighted: np.ndarray,
	k_min: int,
	k_max: int,
) -> Tuple[int, pd.DataFrame]:
	n_rows = x_weighted.shape[0]
	if n_rows < 3:
		raise ValueError("Need at least 3 rows to run silhouette-based cluster selection.")

	upper = min(k_max, n_rows - 1)
	lower = max(2, k_min)
	if lower > upper:
		raise ValueError(
			f"Invalid cluster search range after bounds check: lower={lower}, upper={upper}."
		)

	records: List[Dict[str, float]] = []
	best_k = lower
	best_score = -np.inf

	for k in range(lower, upper + 1):
		model = AgglomerativeClustering(n_clusters=k, linkage="ward")
		labels = model.fit_predict(x_weighted)
		if len(np.unique(labels)) < 2:
			continue
		score = float(silhouette_score(x_weighted, labels, metric="euclidean"))
		records.append({"k": k, "silhouette": score})
		if score > best_score:
			best_score = score
			best_k = k

	if not records:
		raise ValueError("Unable to compute silhouette scores for any candidate cluster count.")

	results_df = pd.DataFrame.from_records(records).sort_values("k").reset_index(drop=True)
	return best_k, results_df


def build_cluster_summary(df: pd.DataFrame) -> pd.DataFrame:
	rows: List[Dict[str, float | int | str]] = []

	for cluster_id, group in df.groupby("cluster_id", dropna=False):
		cluster_mapes = {
			method: float(group[f"mape_{method}"].mean(skipna=True)) for method in METHODS
		}
		sorted_methods = sorted(cluster_mapes.items(), key=lambda item: item[1])
		winner_method = sorted_methods[0][0]
		top2_gap = float(sorted_methods[1][1] - sorted_methods[0][1]) if len(sorted_methods) > 1 else np.nan

		record: Dict[str, float | int | str] = {
			"cluster_id": int(cluster_id),
			"row_count": int(len(group)),
			"best_method_cluster_mean": winner_method,
			"best_vs_second_gap_mape_pct": top2_gap,
			"share_beta": float((group["distribution"] == "beta").mean()),
			"share_lognormal": float((group["distribution"] == "lognormal").mean()),
			"share_triangular": float((group["distribution"] == "triangular").mean()),
		}

		for feature in COMPLEXITY_FEATURES:
			record[f"mean_{feature}"] = float(pd.to_numeric(group[feature], errors="coerce").mean(skipna=True))

		for method in METHODS:
			record[f"cluster_mean_mape_{method}"] = cluster_mapes[method]

		rows.append(record)

	return pd.DataFrame(rows).sort_values("cluster_id").reset_index(drop=True)


def _collect_leaf_conditions(
	node_id: int,
	feature_names: Sequence[str],
	children_left: np.ndarray,
	children_right: np.ndarray,
	feature_index: np.ndarray,
	thresholds: np.ndarray,
	active_conditions: List[str],
	out: Dict[int, List[str]],
) -> None:
	is_leaf = children_left[node_id] == children_right[node_id]
	if is_leaf:
		out[node_id] = list(active_conditions)
		return

	feature_name = feature_names[feature_index[node_id]]
	threshold = thresholds[node_id]

	left_rule = f"{feature_name} <= {threshold:.4f}"
	right_rule = f"{feature_name} > {threshold:.4f}"

	_collect_leaf_conditions(
		children_left[node_id],
		feature_names,
		children_left,
		children_right,
		feature_index,
		thresholds,
		[*active_conditions, left_rule],
		out,
	)
	_collect_leaf_conditions(
		children_right[node_id],
		feature_names,
		children_left,
		children_right,
		feature_index,
		thresholds,
		[*active_conditions, right_rule],
		out,
	)


def write_human_rules_report(
	clf: DecisionTreeClassifier,
	x_full: pd.DataFrame,
	y_full: pd.Series,
	feature_names: Sequence[str],
	output_path: Path,
) -> None:
	tree = clf.tree_
	children_left = tree.children_left
	children_right = tree.children_right
	feature_index = tree.feature
	thresholds = tree.threshold

	leaf_conditions: Dict[int, List[str]] = {}
	_collect_leaf_conditions(
		node_id=0,
		feature_names=feature_names,
		children_left=children_left,
		children_right=children_right,
		feature_index=feature_index,
		thresholds=thresholds,
		active_conditions=[],
		out=leaf_conditions,
	)

	leaf_ids = clf.apply(x_full)
	leaf_counts = pd.Series(leaf_ids).value_counts().sort_values(ascending=False)
	global_counts = y_full.value_counts()
	total_rows = int(len(y_full))

	lines: List[str] = []
	lines.append("# Choice Tree Rules (Human Readable)")
	lines.append("")
	lines.append("This report translates the trained decision tree into if/then rules.")
	lines.append("Each leaf section includes support counts from the full labeled dataset.")
	lines.append("")
	lines.append("## Global Label Distribution")
	lines.append(f"- Total rows: {total_rows}")
	for label, count in global_counts.items():
		share = (float(count) / total_rows) * 100.0 if total_rows else 0.0
		lines.append(f"- {label}: {int(count)} ({share:.2f}%)")

	lines.append("")
	lines.append("## Leaf Rules")

	for rank, (leaf_id, support) in enumerate(leaf_counts.items(), start=1):
		mask = leaf_ids == leaf_id
		leaf_labels = y_full.loc[mask]
		label_counts = leaf_labels.value_counts()
		predicted_idx = int(np.argmax(tree.value[int(leaf_id)][0]))
		predicted_label = str(clf.classes_[predicted_idx])
		purity = (
			(float(label_counts.get(predicted_label, 0)) / float(support)) * 100.0
			if support
			else 0.0
		)

		lines.append("")
		lines.append(f"### Leaf {rank} (node={int(leaf_id)})")
		lines.append(f"- Predicted class: {predicted_label}")
		lines.append(f"- Support: {int(support)} rows ({(float(support) / total_rows) * 100.0:.2f}% of dataset)")
		lines.append(f"- Purity: {purity:.2f}%")

		conditions = leaf_conditions.get(int(leaf_id), [])
		if conditions:
			lines.append("- Rule path:")
			for condition in conditions:
				lines.append(f"  - {condition}")

		lines.append("- Class support:")
		for label, count in label_counts.items():
			share = (float(count) / float(support)) * 100.0 if support else 0.0
			lines.append(f"  - {label}: {int(count)} ({share:.2f}%)")

	output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def train_choice_tree(
	df: pd.DataFrame,
	output_dir: Path,
	test_size: float,
	max_depth: int,
	random_state: int,
) -> Dict[str, object]:
	model_features = [*COMPLEXITY_FEATURES, *DUMMY_FEATURES]
	model_df = df[[*model_features, "best_method"]].dropna(subset=["best_method"]).copy()

	if model_df.empty:
		return {
			"status": "skipped",
			"reason": "No rows available with non-null best_method.",
		}

	x = model_df[model_features].apply(pd.to_numeric, errors="coerce")
	x = x.fillna(x.median(numeric_only=True))
	y = model_df["best_method"].astype(str)

	class_counts = y.value_counts()
	if class_counts.min() < 2 or len(class_counts) < 2:
		clf = DecisionTreeClassifier(
			max_depth=max_depth,
			random_state=random_state,
			class_weight="balanced",
		)
		clf.fit(x, y)
		rules_text = export_text(clf, feature_names=model_features)
		(output_dir / "choice_tree_rules.txt").write_text(rules_text, encoding="utf-8")
		write_human_rules_report(
			clf=clf,
			x_full=x,
			y_full=y,
			feature_names=model_features,
			output_path=output_dir / "choice_tree_rules_human_readable.md",
		)

		importance_df = pd.DataFrame(
			{
				"feature": model_features,
				"importance": clf.feature_importances_,
			}
		).sort_values("importance", ascending=False)
		importance_df.to_csv(output_dir / "choice_tree_feature_importance.csv", index=False)

		return {
			"status": "trained_no_holdout",
			"reason": "Insufficient class counts for stratified holdout.",
			"class_counts": {k: int(v) for k, v in class_counts.items()},
		}

	x_train, x_test, y_train, y_test = train_test_split(
		x,
		y,
		test_size=test_size,
		random_state=random_state,
		stratify=y,
	)

	clf = DecisionTreeClassifier(
		max_depth=max_depth,
		random_state=random_state,
		class_weight="balanced",
	)
	clf.fit(x_train, y_train)
	y_pred = clf.predict(x_test)

	acc = float(accuracy_score(y_test, y_pred))
	macro_f1 = float(f1_score(y_test, y_pred, average="macro"))

	labels = sorted(y.unique())
	cm = confusion_matrix(y_test, y_pred, labels=labels)
	cm_df = pd.DataFrame(cm, index=[f"actual_{c}" for c in labels], columns=[f"pred_{c}" for c in labels])
	cm_df.to_csv(output_dir / "choice_tree_confusion_matrix.csv", index=True)

	rules_text = export_text(clf, feature_names=model_features)
	(output_dir / "choice_tree_rules.txt").write_text(rules_text, encoding="utf-8")
	write_human_rules_report(
		clf=clf,
		x_full=x,
		y_full=y,
		feature_names=model_features,
		output_path=output_dir / "choice_tree_rules_human_readable.md",
	)

	importance_df = pd.DataFrame(
		{
			"feature": model_features,
			"importance": clf.feature_importances_,
		}
	).sort_values("importance", ascending=False)
	importance_df.to_csv(output_dir / "choice_tree_feature_importance.csv", index=False)

	return {
		"status": "trained_holdout",
		"accuracy": acc,
		"macro_f1": macro_f1,
		"n_train": int(len(x_train)),
		"n_test": int(len(x_test)),
		"class_counts": {k: int(v) for k, v in class_counts.items()},
	}


def build_run_summary(
	input_csv: Path,
	output_dir: Path,
	percentiles_used: Sequence[str],
	best_k: int,
	silhouette_df: pd.DataFrame,
	weights: np.ndarray,
	choice_tree_info: Dict[str, object],
	row_df: pd.DataFrame,
	cluster_summary_df: pd.DataFrame,
) -> Dict[str, object]:
	overall_method_means = {
		method: float(row_df[f"mape_{method}"].mean(skipna=True)) for method in METHODS
	}

	return {
		"metadata": {
			"created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
			"input_csv": str(input_csv),
			"output_dir": str(output_dir),
			"analysis_version": "1.0.0",
		},
		"settings": {
			"methods": METHODS,
			"complexity_features": COMPLEXITY_FEATURES,
			"dummy_features": DUMMY_FEATURES,
			"percentiles_used": list(percentiles_used),
			"feature_weights": {
				"complexity_weight": float(weights[0]),
				"dummy_weight": float(weights[-1]),
			},
		},
		"clustering": {
			"selected_k": int(best_k),
			"silhouette_by_k": silhouette_df.to_dict(orient="records"),
			"cluster_sizes": (
				row_df["cluster_id"].value_counts().sort_index().rename_axis("cluster_id").to_dict()
			),
		},
		"performance": {
			"overall_method_mean_mape": overall_method_means,
			"best_overall_method": min(overall_method_means, key=overall_method_means.get),
			"cluster_winners": cluster_summary_df[
				["cluster_id", "best_method_cluster_mean", "best_vs_second_gap_mape_pct"]
			].to_dict(orient="records"),
		},
		"choice_tree": choice_tree_info,
	}


def main() -> None:
	args = parse_args()
	input_csv = Path(args.input_csv).expanduser().resolve()
	if not input_csv.exists():
		raise FileNotFoundError(f"Input CSV does not exist: {input_csv}")

	if args.k_min < 2:
		raise ValueError("k_min must be at least 2.")
	if args.k_max < args.k_min:
		raise ValueError("k_max must be >= k_min.")

	output_dir = (
		Path(args.output_dir).expanduser().resolve()
		if args.output_dir is not None
		else input_csv.parent / "clustering_results"
	)
	output_dir.mkdir(parents=True, exist_ok=True)

	df = pd.read_csv(input_csv)
	validate_base_schema(df)
	df = normalize_distribution_columns(df)

	percentile_tokens, method_maps, sim_map = build_percentile_column_map(df.columns)
	mape_df = compute_row_mape_columns(
		df=df,
		percentile_tokens=percentile_tokens,
		method_maps=method_maps,
		sim_map=sim_map,
		eps=float(args.eps),
	)

	row_df = pd.concat([df.copy(), mape_df], axis=1)

	_, x_weighted, weights = build_weighted_feature_matrix(
		row_df,
		complexity_weight=float(args.complexity_weight),
		dummy_weight=float(args.dummy_weight),
	)

	best_k, silhouette_df = choose_cluster_count(
		x_weighted=x_weighted,
		k_min=int(args.k_min),
		k_max=int(args.k_max),
	)

	clusterer = AgglomerativeClustering(n_clusters=best_k, linkage="ward")
	row_df["cluster_id"] = clusterer.fit_predict(x_weighted).astype(int)

	cluster_summary_df = build_cluster_summary(row_df)

	row_output_path = output_dir / "network_clusters_row_level.csv"
	cluster_output_path = output_dir / "cluster_summary.csv"
	silhouette_output_path = output_dir / "silhouette_by_k.csv"
	row_df.to_csv(row_output_path, index=False)
	cluster_summary_df.to_csv(cluster_output_path, index=False)
	silhouette_df.to_csv(silhouette_output_path, index=False)

	choice_tree_info = train_choice_tree(
		df=row_df,
		output_dir=output_dir,
		test_size=float(args.test_size),
		max_depth=int(args.tree_max_depth),
		random_state=int(args.random_state),
	)

	summary = build_run_summary(
		input_csv=input_csv,
		output_dir=output_dir,
		percentiles_used=percentile_tokens,
		best_k=best_k,
		silhouette_df=silhouette_df,
		weights=weights,
		choice_tree_info=choice_tree_info,
		row_df=row_df,
		cluster_summary_df=cluster_summary_df,
	)

	json_path = output_dir / "clustering_run_summary.json"
	json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

	print("Clustering analysis complete.")
	print(f"Input CSV: {input_csv}")
	print(f"Rows analyzed: {len(row_df)}")
	print(f"Percentiles used: {', '.join(percentile_tokens)}")
	print(f"Selected clusters (k): {best_k}")
	print(f"Row-level output: {row_output_path}")
	print(f"Cluster summary output: {cluster_output_path}")
	print(f"Silhouette output: {silhouette_output_path}")
	print(f"Run summary JSON: {json_path}")


if __name__ == "__main__":
	main()
