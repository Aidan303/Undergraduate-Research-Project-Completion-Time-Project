#!/usr/bin/env python3
"""
Batch graph generation script for MT30 dataset.
Generates 123 graphs (41 networks x 3 distributions) with overlaid analytical curves.
- Set 1 SP: 8 files (EV1, EV101, EV201, EV301, EV401, EV501, EV601, EV701, EV801)
- All other sets (8 total): 4 files each (EV1, EV101, EV201, EV301)
Total: 9 + (8 * 4) = 41 files
Distributions: beta, lognormal, triangular
Total graphs: 41 * 3 = 123
"""

import os
import sys
import time
from pathlib import Path

# Add Simulator module to path
workspace_root = Path(__file__).resolve().parents[1]
simulator_dir = workspace_root / 'simulation_pipeline' / 'current'
sys.path.insert(0, str(simulator_dir))

# Import get_simulation_metrics from Simulator module
try:
    from simulator import get_simulation_metrics
except ImportError:
    print("ERROR: Could not import Simulator module.")
    print(f"Checked path: {simulator_dir}")
    sys.exit(1)

# Configuration
HARDCODED_PARAMS = {
    'num_simulations': 10000,
    'percentile': 0.999,
    'optimistic_scalar': 2,
    'pessimistic_scalar': 2,
}

DISTRIBUTIONS = ['beta', 'lognormal', 'triangular']

MT30_BASE = workspace_root / 'data_libraries' / 'mt' / 'MT30'

# Define set folders and their target files
SET_CONFIGS = {
    'Set 1 SP': ['EV1', 'EV101', 'EV201', 'EV301', 'EV401', 'EV501', 'EV601', 'EV701', 'EV801'],
    'Set 2.1 AD (low SP)': ['EV1', 'EV101', 'EV201', 'EV301'],
    'Set 2.2 AD (mid SP)': ['EV1', 'EV101', 'EV201', 'EV301'],
    'Set 3.1 LA (low SP)': ['EV1', 'EV101', 'EV201', 'EV301'],
    'Set 3.2 LA (mid SP)': ['EV1', 'EV101', 'EV201', 'EV301'],
    'Set 3.3 LA (high SP)': ['EV1', 'EV101', 'EV201', 'EV301'],
    'Set 4.1 TF (low SP)': ['EV1', 'EV101', 'EV201', 'EV301'],
    'Set 4.2 TF (mid SP)': ['EV1', 'EV101', 'EV201', 'EV301'],
    'Set 4.3 TF (high SP)': ['EV1', 'EV101', 'EV201', 'EV301'],
}


def main():
    print("=" * 80)
    print("MT30 Batch Graph Generation")
    print("=" * 80)
    print(f"\nConfiguration:")
    print(f"  Simulations per file: {HARDCODED_PARAMS['num_simulations']}")
    print(f"  Percentile: {HARDCODED_PARAMS['percentile']}")
    print(f"  Optimistic scalar: {HARDCODED_PARAMS['optimistic_scalar']}")
    print(f"  Pessimistic scalar: {HARDCODED_PARAMS['pessimistic_scalar']}")
    print(f"  Distributions: {', '.join(DISTRIBUTIONS)}")
    print()

    # Calculate total graphs
    total_files = sum(len(files) for files in SET_CONFIGS.values())
    total_graphs = total_files * len(DISTRIBUTIONS)
    print(f"Target: {total_files} files x {len(DISTRIBUTIONS)} distributions = {total_graphs} graphs\n")

    # Build file list
    job_queue = []
    for dist in DISTRIBUTIONS:
        for set_name, target_files in SET_CONFIGS.items():
            set_path = os.path.join(str(MT30_BASE), set_name)
            if not os.path.isdir(set_path):
                print(f"⚠ WARNING: Set folder not found: {set_path}")
                continue
            
            for file_name in target_files:
                rcp_file = os.path.join(set_path, f"{file_name}.rcp")
                if os.path.exists(rcp_file):
                    job_queue.append({
                        'set_name': set_name,
                        'file_name': file_name,
                        'distribution': dist,
                        'rcp_path': rcp_file,
                    })
                else:
                    print(f"⚠ WARNING: RCP file not found: {rcp_file}")

    if not job_queue:
        print("ERROR: No valid RCP files found. Exiting.")
        return

    print(f"Found {len(job_queue)} valid files to process.\n")
    print("=" * 80)
    print("Starting batch processing...\n")

    start_time = time.time()
    successful = 0
    failed = 0

    for idx, job in enumerate(job_queue, 1):
        set_name = job['set_name']
        file_name = job['file_name']
        dist = job['distribution']
        rcp_path = job['rcp_path']

        progress = f"[{idx}/{len(job_queue)}]"
        status_msg = f"{progress} {set_name} - {file_name} ({dist})"
        print(status_msg, end='', flush=True)

        try:
            # Call get_simulation_metrics with distribution_name
            result = get_simulation_metrics(
                rcp_path=rcp_path,
                optimistic_scalar=HARDCODED_PARAMS['optimistic_scalar'],
                pessimistic_scalar=HARDCODED_PARAMS['pessimistic_scalar'],
                distribution_type=dist,
                num_simulations=HARDCODED_PARAMS['num_simulations'],
                percentile=HARDCODED_PARAMS['percentile'],
                distribution_name=dist,
            )
            print(" ✓")
            successful += 1
        except Exception as e:
            print(f" ✗ ERROR: {str(e)}")
            failed += 1
            continue

    elapsed = time.time() - start_time
    print("\n" + "=" * 80)
    print("Batch Processing Complete")
    print("=" * 80)
    print(f"Successful: {successful}/{len(job_queue)}")
    print(f"Failed: {failed}/{len(job_queue)}")
    print(f"Total time: {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)")
    print()


if __name__ == "__main__":
    main()
