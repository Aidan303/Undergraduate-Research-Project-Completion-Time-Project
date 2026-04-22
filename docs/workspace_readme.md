# Workspace Overview

This repository is organized into feature-based areas with snake_case naming for active code and documentation.

## Audience

This document is intended for new contributors and external reviewers using the public repository.

## Top-Level Layout

- `simulation_pipeline/`: active simulation, complexity, and RCP generation tooling
- `analysis_tools/`: standalone analysis utilities
- `data_libraries/`: source datasets and reference libraries
- `unified_app/`: standalone PySide6 desktop app (kept at root)
- `tooling/`: utility scripts and wrappers
- `docs/`: workspace documentation
- `archive/`: legacy and duplicate snapshots retained for reference

## Root-Level Policy

The repository root is kept intentionally minimal:

- top-level feature folders
- protected original export folder
- this repository README

Project artifacts that were previously mixed into root are now sorted into dedicated folders.

## Active Pipeline

Primary runtime folders:

- `simulation_pipeline/current/`
- `simulation_pipeline/complexity/`
- `simulation_pipeline/rcp_generation/`

Typical sequence from `simulation_pipeline/current/`:

1. `python simulator.py`
2. `python analysis.py <batch_csv>`
3. `python error_analysis_graphics_generator.py <analysis_json_or_folder>`
4. Optional clustering/effect-size/PCA scripts in the same folder

The simulator imports complexity features from:

- `simulation_pipeline/complexity/complexity_measure_generator.py`

Primary batch graph helper is now located at:

- `tooling/batch_generate_mt30_graphs.py`

## Data Libraries

Main datasets and libraries are now grouped under `data_libraries/`.

- `data_libraries/mt/MT30/` contains the MT30 RCP collections
- `data_libraries/dslib/` contains DSLIB assets (including Excel inputs)
- `data_libraries/project_network_graphs/` and `data_libraries/support_excel_sheets/` hold supporting research artifacts

## Unified App

`unified_app/` remains standalone at workspace root by design.

- Start app: `python unified_app/app.py`
- Regenerate bundled sample outputs: `python unified_app/tools/regenerate_sample_outputs.py`

Per constraints, `unified_app/sample_outputs/` remains unchanged as a snapshot output area.

## Legacy and Protected Areas

- `course_files_export_Original (DO NOT MODIFY)/` is intentionally untouched
- `archive/legacy_apps/sim_program_no_edits/` is renamed only (no internal edits)
- `archive/legacy_apps/simulation_program_export/` is preserved as exported legacy copy
- Hidden/system/generated folders are excluded from reorganization (`.venv`, `.vscode`, `__pycache__`, `build`, `dist`, `.Rproj.user`)

## Compatibility Notes

A hybrid compatibility approach is in effect:

- Active code follows snake_case paths and file names.
- Legacy snapshots remain archived and discoverable under `archive/`.
- Compatibility helper scripts live under `compatibility/` where needed.

## Cleanup Notes (April 2026)

Recent cleanup and publishing preparation updates:

- Removed root-level compatibility wrapper for MT30 graph generation
- Moved inventory exports from root to `docs/inventory/`
- Moved root source document to `docs/source_documents/`
- Moved legacy binary and image artifacts from root into archive subfolders
- Removed generated root cache folders (`__pycache__`)
