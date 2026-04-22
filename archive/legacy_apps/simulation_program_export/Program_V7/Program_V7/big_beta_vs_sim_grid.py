import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import argparse
import os
from multiprocessing import Pool
from simulator import Simulator

# Helper to run a single (a, b) pair

def run_pair(args):
    a, b, rcp_path, sim_params, fileNum = args
    sim = Simulator()
    # Set up params for both methods
    param = sim_params.copy()
    param['a'] = a
    param['b'] = b
    param['distribution'] = 'beta'  # Set sim distribution to beta
    print(f"[Checkpoint] Starting (a={a}, b={b})")
    # Run big beta 2 (deterministic)
    # Calculate big beta 2 mean (weighted mean, mu) and 99th percentile
    filename = sim.get_file_name(rcp_path)
    fileString = sim.open_file(rcp_path)
    network = sim.process_file(fileString, filename)
    durations = sim.get_durations(network)
    paths = list()
    sim.generate_path(network, paths, list(), 1)
    cpm = sim.calc_duration(durations, paths)
    a_val = sim.calc_optimist(durations, paths, param)
    m_val = cpm
    b_val = sim.calc_pessimist(durations, paths, param)
    bb2_mean = (a_val + (4 * m_val) + b_val) / 6
    # Run simulation
    sim_mean = sim.run_simulation(rcp_path, param, fileNum)
    if bb2_mean is None or sim_mean is None:
        print(f"[Checkpoint] Error for (a={a}, b={b}) | bb2 mean: {bb2_mean}, sim_mean: {sim_mean}")
        return (a, b, np.nan)
    diff = bb2_mean - sim_mean
    print(f"[Checkpoint] Finished (a={a}, b={b}) | m: {m_val:.3f} | a: {a_val:.3f} | b: {b_val:.3f} | Sim Mean: {sim_mean:.3f} | BB2 Mean: {bb2_mean:.3f} | Diff: {diff:.3f}")
    return (a, b, diff)

def main():
    parser = argparse.ArgumentParser(description='Grid search for big beta 2 vs simulation mean difference.')
    parser.add_argument('rcp_file', help='Path to the project RCP file')
    parser.add_argument('--distribution', default='beta', help='Activity duration distribution (default: beta)')
    parser.add_argument('--n', type=int, default=10000, help='Number of simulations per run (default: 10000)')
    parser.add_argument('--processes', type=int, default=4, help='Number of parallel processes (default: 4)')
    args = parser.parse_args()

    a_range = np.round(np.arange(1.1, 3.31, 0.1), 2)
    b_range = np.round(np.arange(1.1, 3.31, 0.1), 2)

    sim_params = {
        'distribution': args.distribution,
        'n': args.n,
        'advancedMode': False,
        'percentile': 99
    }

    # Prepare all (a, b) pairs
    jobs = [(a, b, args.rcp_file, sim_params, i) for i, (a, b) in enumerate([(a, b) for a in a_range for b in b_range])]
    print(f"[Checkpoint] Prepared {len(jobs)} jobs for grid search.")

    # Run in parallel with progress reporting
    print(f"[Checkpoint] Starting parallel processing with {args.processes} processes...")
    results = []
    with Pool(processes=args.processes) as pool:
        for idx, result in enumerate(pool.imap_unordered(run_pair, jobs), 1):
            results.append(result)
            if idx % max(1, len(jobs)//10) == 0 or idx == len(jobs):
                print(f"[Progress] {idx}/{len(jobs)} jobs completed ({100*idx/len(jobs):.1f}%)")
    print(f"[Checkpoint] All jobs completed.")

    # Build 2D array
    diff_matrix = np.full((len(a_range), len(b_range)), np.nan)
    for a, b, diff in results:
        i = int(round((a - 1.1) / 0.1))
        j = int(round((b - 1.1) / 0.1))
        diff_matrix[i, j] = diff

    # Plot heatmap
    plt.figure(figsize=(12, 10))
    # Use 'seismic' for blue (negative) to red (positive) diverging colormap
    sns.heatmap(diff_matrix, xticklabels=b_range, yticklabels=a_range, cmap='seismic', center=0, annot=True, fmt=".2f", annot_kws={"size": 8})
    plt.xlabel('b (Pessimistic Multiplier)', labelpad=20, loc='left')
    plt.ylabel('a (Optimistic Divider)')
    plt.title('Big Beta 2 Mean - Simulation Mean')
    # Move x-axis label to the top
    plt.gca().xaxis.set_label_position('top')
    plt.gca().xaxis.tick_top()
    plt.tight_layout()
    plt.savefig('big_beta_vs_sim_heatmap.png')
    print('Heatmap saved as big_beta_vs_sim_heatmap.png')

if __name__ == '__main__':
    main()
