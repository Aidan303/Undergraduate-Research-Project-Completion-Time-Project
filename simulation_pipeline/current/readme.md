# simulation_pipeline/current

This folder is the active simulation and analysis pipeline.

## What Is Here

- `simulator.py`: core Monte Carlo simulation and deterministic estimator calculations on RCP networks
- `analysis.py`: percent-error analysis on simulator batch output CSVs
- `error_analysis_graphics_generator.py`: chart generation from analysis JSON summaries
- `clustering_analysis.py`: hierarchical clustering and method-selection analysis
- `cluster_effect_size_analysis.py`: per-cluster effect size and bootstrap CI analysis
- `cluster_summary_graphics_generator.py`: publication-style cluster summary figures
- `pca_network_feature_analysis.py`: PCA decomposition and diagnostics for network features
- `complexity_5d_slice_visualizer.py`: 3D/5D-inspired complexity-distribution visualization
- `simulator_working_gold.py`: preserved baseline variant of simulator logic
- `test_file.rcp`: local test network
- `output/`: generated artifacts (CSV, JSON, PNG/EPS/HTML, markdown summaries)

## Data Flow

1. Run `simulator.py` to generate row-level outputs from one file/folder of `.rcp` networks.
2. Run `analysis.py` on produced CSV outputs to compute method and percentile error summaries.
3. Run `error_analysis_graphics_generator.py` to create comparison plots.
4. Optionally run `clustering_analysis.py` and downstream cluster/effect-size scripts.
5. Optionally run `pca_network_feature_analysis.py` for orthogonal feature diagnostics.

## Dependencies

- numpy
- pandas
- scipy
- matplotlib
- scikit-learn
- plotly (optional; needed only for interactive HTML outputs from `complexity_5d_slice_visualizer.py`)

Install:

```bash
pip install numpy pandas scipy matplotlib scikit-learn plotly
```

Local module dependency:

- `simulator.py` and `simulator_working_gold.py` import `calculate_complexity_measures` from `../complexity/complexity_measure_generator.py`

## Typical Commands

```bash
python simulator.py
python analysis.py "output/Output 10k Sims Divide by 2/batch_results.csv"
python error_analysis_graphics_generator.py "output/Output 10k Sims Divide by 2/json"
python clustering_analysis.py --input-csv "output/Output 10k Sims Divide by 2/Master_Output_File_CSV_Version.csv"
python cluster_effect_size_analysis.py
python cluster_summary_graphics_generator.py "output/Output 10k Sims Divide by 2/Cluster_analysis/clustering_results_w125(Best Weights)/cluster_summary.csv"
python pca_network_feature_analysis.py
python complexity_5d_slice_visualizer.py "output/Output 10k Sims Divide by 2/Cluster_analysis/clustering_results_w125(Best Weights)/network_clusters_row_level.csv"
```
