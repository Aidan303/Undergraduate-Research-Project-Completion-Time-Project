# Independent Study Workspace

This repository contains project-network simulation, complexity analysis, clustering, and desktop tooling for research workflows built around RCP datasets.

The codebase has been reorganized into feature-based domains with snake_case naming for active code and docs.

## Repository Overview

- `simulation_pipeline/`: active simulation runtime, complexity metrics, and RCP generation
- `analysis_tools/`: focused standalone analysis utilities
- `data_libraries/`: MT30, DSLIB, and supporting datasets
- `tooling/`: utility scripts and automation helpers
- `unified_app/`: standalone PySide6 desktop application
- `docs/`: workspace documentation and inventory/source artifacts
- `archive/`: legacy snapshots and protected historical material

## Start Here

- Workspace documentation: `docs/workspace_readme.md`
- Active pipeline docs: `simulation_pipeline/current/readme.md`
- Unified app docs: `unified_app/readme.md`

## Publishing Notes

- Root is intentionally kept minimal: folders plus this README.
- Legacy and do-not-modify materials remain preserved under `archive/` and `course_files_export_Original (DO NOT MODIFY)/`.
- Cleanup artifacts that were previously at root were moved into:
	- `docs/inventory/`
	- `docs/source_documents/`
	- `archive/legacy_outputs/`
	- `archive/legacy_apps/binaries/`
