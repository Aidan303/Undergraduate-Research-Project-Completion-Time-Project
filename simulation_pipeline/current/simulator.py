# Imports
import os
import sys
import json
import time
import numpy as np
import matplotlib.pyplot as plt
import glob
from scipy.stats import norm
import pandas as pd
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'complexity')))
from complexity_measure_generator import calculate_complexity_measures
from scipy.stats import beta as beta_dist

# --- Histogram Save Function ---
def save_histogram(
    data,
    output_dir,
    filename='completion_time_histogram.png',
    pert_mean=None,
    pert_sd=None,
    bb2_alpha=None,
    bb2_beta=None,
    bb2_optimistic=None,
    bb2_pessimistic=None,
    lognormal_mu=None,
    lognormal_sigma=None,
    lognormal_optimistic=None,
    distribution_name=None,
    percentile=.99,
):
    from scipy.stats import norm, lognorm, beta as beta_dist
    import numpy as np
    import matplotlib.pyplot as plt
    import os

    # If distribution_name is provided, update path and filename
    if distribution_name:
        output_dir = os.path.join(output_dir, distribution_name)
        # Insert distribution name before .png extension
        filename = filename.replace('.png', f'_({distribution_name}).png')

    os.makedirs(output_dir, exist_ok=True)
    counts, bin_edges = np.histogram(data, bins=100)
    bin_width = bin_edges[1] - bin_edges[0]
    scale = len(data) * bin_width

    data_min = float(np.min(data))
    data_max = float(np.max(data))

    # Start from simulated data bounds, then expand using analytical support.
    x_min = data_min
    x_max = data_max

    # Beta support is finite on [optimistic, pessimistic].
    if (bb2_optimistic is not None and bb2_pessimistic is not None
            and bb2_pessimistic > bb2_optimistic):
        x_min = min(x_min, float(bb2_optimistic))
        x_max = max(x_max, float(bb2_pessimistic))

    # Lognormal support is [optimistic, +inf); use a high quantile for plotting tail.
    if (lognormal_mu is not None and lognormal_sigma is not None
            and lognormal_optimistic is not None and lognormal_sigma > 0):
        lognorm_right = float(lognorm.ppf(percentile, s=lognormal_sigma,
                                          scale=np.exp(lognormal_mu),
                                          loc=(lognormal_optimistic)))
        if np.isfinite(lognorm_right):
            x_min = min(x_min, float(lognormal_optimistic))
            x_max = max(x_max, lognorm_right)

    x_span = x_max - x_min
    x_padding = 0.08 * x_span if x_span > 0 else 1.0
    x_min = x_min - x_padding
    x_max = x_max + x_padding

    # Update title with distribution name if provided
    title = 'Monte Carlo Simulation: Project Completion Time Distribution'
    if distribution_name:
        title = f'Monte Carlo Simulation ({distribution_name.capitalize()}): Project Completion Time Distribution'

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(data, bins=100, color='black', edgecolor='black', label='Simulation')
    x = np.linspace(0, x_max + (bb2_pessimistic + bb2_optimistic), 500)

    if pert_mean is not None and pert_sd is not None and pert_sd > 0:
        ax.plot(x, norm.pdf(x, pert_mean, pert_sd) * scale,
                color='red', linewidth=2, label='PERT')

    if (bb2_alpha is not None and bb2_beta is not None
            and bb2_optimistic is not None and bb2_pessimistic is not None
            and bb2_pessimistic > bb2_optimistic):
        ax.plot(x, beta_dist.pdf(x, bb2_alpha, bb2_beta,
                loc=bb2_optimistic, scale=bb2_pessimistic - bb2_optimistic) * scale,
                color='green', linewidth=2, label='BB/2 (Beta)')

    if (lognormal_mu is not None and lognormal_sigma is not None
            and lognormal_optimistic is not None and lognormal_sigma > 0):
        shifted = x - lognormal_optimistic
        valid = shifted > 0
        y = np.zeros_like(x)
        y[valid] = lognorm.pdf(shifted[valid], s=lognormal_sigma,
                scale=np.exp(lognormal_mu)) * scale
        ax.plot(x, y, color='blue', linewidth=2, label='Lognormal')

    ax.set_title(title)
    ax.set_xlabel('Project Completion Time')
    ax.set_ylabel('Frequency')
    ax.set_xlim(x_min, x_max)
    ax.grid(True, linestyle='--', alpha=0.6)
    ax.legend()

    hist_path = os.path.join(output_dir, filename)
    plt.savefig(hist_path)
    plt.close()
    print(f"Histogram saved to {hist_path}")

# --- Distribution Sampling Functions ---
def sample_beta_activities(most_likely_list, optimistic_list, pessimistic_list, num_simulations):
    """Return a list of arrays (one per activity) of beta-distributed samples."""
    activity_samples = []
    for idx, (m, o, p) in enumerate(zip(most_likely_list, optimistic_list, pessimistic_list)):
        if m is None or o is None or p is None:
            activity_samples.append(np.zeros(num_simulations))
            continue
        mean = (o + 4 * m + p) / 6
        sd = ((p - o) / 6)
        if p > o and sd > 0:
            alpha = ((mean - o) / (p - o)) * (((mean - o) * (p - mean) / (sd ** 2)) - 1)
            beta_param = ((p - mean) / (p - o)) * (((mean - o) * (p - mean) / (sd ** 2)) - 1)
        else:
            alpha = 2
            beta_param = 2
        if alpha <= 0 or beta_param <= 0 or np.isnan(alpha) or np.isnan(beta_param):
            alpha = 2
            beta_param = 2
        samples = np.random.beta(alpha, beta_param, num_simulations)
        samples = o + samples * (p - o)
        activity_samples.append(samples)
        # if idx < 6:
        #     print(f"Activity {idx}: mean={mean:.4f}, sd={sd:.4f}, alpha={alpha:.4f}, beta={beta_param:.4f}")
    return activity_samples

def sample_lognormal_activities(most_likely_list, optimistic_list, pessimistic_list, num_simulations):
    """Return a list of arrays (one per activity) of lognormal-distributed samples."""
    activity_samples = []
    zscore = norm.ppf(0.99)
    for idx, (m, o, p) in enumerate(zip(most_likely_list, optimistic_list, pessimistic_list)):
        if m is None or o is None or p is None or p <= o or m <= o:
            activity_samples.append(np.zeros(num_simulations))
            continue
        try:
            ln_p_o = np.log(p - o)
            ln_m_o = np.log(m - o)
            # SD formula
            sd = (-zscore + np.sqrt(zscore**2 - 4 * (ln_m_o - ln_p_o))) / 2
            # mean formula
            mean = ln_p_o - zscore * sd
            mu = mean
            sigma = sd
            samples = np.random.lognormal(mu, sigma, num_simulations) + o
            activity_samples.append(samples)
            # if idx < 6:
            #     print(f"Activity {idx}: ln_p_o={ln_p_o:.4f}, ln_m_o={ln_m_o:.4f}, zscore={zscore:.4f}, mean={mean:.4f}, sd={sd:.4f}, mu={mu:.4f}, sigma={sigma:.4f}")
        except Exception as e:
            print(f"Activity {idx}: Error in lognormal calculation: {e}")
            activity_samples.append(np.zeros(num_simulations))
    return activity_samples

def sample_triangular_activities(most_likely_list, optimistic_list, pessimistic_list, num_simulations):
    """Return a list of arrays (one per activity) of triangular-distributed samples."""
    activity_samples = []
    for idx, (m, o, p) in enumerate(zip(most_likely_list, optimistic_list, pessimistic_list)):
        if m is None or o is None or p is None:
            activity_samples.append(np.zeros(num_simulations))
            continue
        samples = np.random.triangular(o, m, p, num_simulations)
        activity_samples.append(samples)
        # if idx < 6:
        #     print(f"Activity {idx}: optimistic={o:.4f}, most_likely={m:.4f}, pessimistic={p:.4f}")
    return activity_samples


# --- Path Finder ---
def find_all_paths(activities, start_idx=0, end_idx=None):
    """
    Returns a list of all possible paths from start_idx to end_idx (inclusive).
    Each path is a list of activity indices.
     """
    if end_idx is None:
        end_idx = len(activities) - 1
    paths = []
    stack = [(start_idx, [start_idx])]
    while stack:
        current, path = stack.pop()
        if current == end_idx:
            paths.append(path)
        else:
            for succ in activities[current]['successors']:
                if succ not in path:  # avoid cycles
                    stack.append((succ - 1, path + [succ - 1]))  # successor numbers are 1-based
    return paths


# --- RCP File Parser ---
def parse_rcp_file(rcp_path):
    """
    Parses the RCP file and returns a list of activities.
    Each activity is a dict: {'duration': int, 'successors': [int, ...]}
     """
    with open(rcp_path, 'r') as f:
        lines = [line.strip() for line in f if line.strip()]

    num_activities = int(lines[0].split()[0])
    # lines[1] is ignored
    activities = []
    for row in lines[2:]:
        parts = row.split()
        duration = int(parts[0])
        num_successors = int(parts[5])
        successors = [int(x) for x in parts[6:6+num_successors]] if num_successors > 0 else []
        activities.append({'duration': duration, 'successors': successors})
    return activities

# --- Monte Carlo Simulator ---
def run_monte_carlo_simulator(
    rcp_path,
    optimistic_scalar,
    pessimistic_scalar,
    distribution_type,
    num_simulations,
    output_dir=None):

    """
    Runs the Monte Carlo simulation for the project network in the RCP file.
    Returns (max_durations, all_paths, activities) for further analysis.
    """
    # Set output directory to be within this script's folder if not provided
    if output_dir is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        output_dir = os.path.join(script_dir, 'output')

    # Parse activities
    activities = parse_rcp_file(rcp_path)

    # Find all possible paths from start to end
    all_paths = find_all_paths(activities)
    print(f"Parsed {len(activities)} activities from {rcp_path}")
    print(f"Found {len(all_paths)} possible paths from start to end.")
    # Example: print first 5 paths (excluding dummy start/end nodes)
    # for i, path in enumerate(all_paths[:5]):
    #     activity_path = path[1:-1] if len(path) > 2 else []
    #     print(f"Path {i+1}: {activity_path}")

    # Set hardcoded optimistic and pessimistic values for each activity (update as needed)
    # hardcoded_optimistic = [None, 4, 4, 8, 5, 1, 3, 6, 7, 5, 5, None]
    # hardcoded_pessimistic = [None, 16, 10, 20, 12, 5, 13, 24, 12, 10, 14, None]
    for idx, activity in enumerate(activities):
        # Scalar-based calculation (commented out for reference):
        most_likely = activity['duration']
        optimistic = most_likely * optimistic_scalar
        pessimistic = most_likely * pessimistic_scalar
        activity['optimistic'] = optimistic
        activity['pessimistic'] = pessimistic
        # activity['optimistic'] = hardcoded_optimistic[idx] if idx < len(hardcoded_optimistic) else None
        # activity['pessimistic'] = hardcoded_pessimistic[idx] if idx < len(hardcoded_pessimistic) else None

    # Prepare lists for distribution functions
    most_likely_list = []
    optimistic_list = []
    pessimistic_list = []
    for idx, activity in enumerate(activities):
        if idx == 0 or idx == len(activities) - 1:
            most_likely_list.append(None)
            optimistic_list.append(None)
            pessimistic_list.append(None)
        else:
            most_likely_list.append(activity['duration'])
            optimistic_list.append(activity['optimistic'])
            pessimistic_list.append(activity['pessimistic'])

    # --- Distribution Sampling Setup ---
    if distribution_type == 'beta':
        activity_samples = sample_beta_activities(most_likely_list, optimistic_list, pessimistic_list, num_simulations)
    elif distribution_type == 'lognormal':
        activity_samples = sample_lognormal_activities(most_likely_list, optimistic_list, pessimistic_list, num_simulations)
    elif distribution_type == 'triangular':
        activity_samples = sample_triangular_activities(most_likely_list, optimistic_list, pessimistic_list, num_simulations)
    else:
        raise ValueError(f"Unsupported distribution type: {distribution_type}")

    # --- Simulate Project Completion Times ---
    max_durations = []
    for sim_idx in range(num_simulations):
        path_durations = []
        for path in all_paths:
            # Exclude dummy start/end nodes
            activity_indices = path[1:-1] if len(path) > 2 else []
            duration = sum(activity_samples[idx][sim_idx] for idx in activity_indices)
            path_durations.append(duration)
        max_duration = max(path_durations) if path_durations else 0
        max_durations.append(max_duration)
    print(f"Simulated {num_simulations} runs. Example critical path durations: {max_durations[:5]}")

    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    print(f"Simulation complete. Results saved to {output_dir}")

    return max_durations, all_paths, activities


# --- Deterministic Critical Path Calculations ---
def critical_path_duration(duration_list, all_paths):
    path_durations = []
    for path in all_paths:
        activity_indices = path[1:-1] if len(path) > 2 else []
        duration = sum(duration_list[idx] for idx in activity_indices)
        path_durations.append(duration)
        print(duration)
    return max(path_durations) if path_durations else 0


PERCENTILE_LEVELS = [1, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99, 99.9]


def percentile_label(percentile):
    return str(percentile).replace('.', '_')


def add_prefixed_percentiles(metrics, prefix, percentile_values):
    for percentile, value in percentile_values.items():
        metrics[f"{prefix}_p{percentile_label(percentile)}"] = value


def beta_triplet_percentiles(optimistic, most_likely, pessimistic, percentiles, shape_weight=4):
    if (
        optimistic is None
        or most_likely is None
        or pessimistic is None
        or pessimistic <= optimistic
        or most_likely < optimistic
        or most_likely > pessimistic
    ):
        return {percentile: -1 for percentile in percentiles}, None, None

    scale = pessimistic - optimistic
    alpha = 1 + shape_weight * (most_likely - optimistic) / scale
    beta_param = 1 + shape_weight * (pessimistic - most_likely) / scale

    values = {
        percentile: float(
            beta_dist.ppf(percentile / 100.0, alpha, beta_param, loc=optimistic, scale=scale)
        )
        for percentile in percentiles
    }
    return values, alpha, beta_param

# --- Simulation Metrics Function ---
def get_simulation_metrics(
    rcp_path,
    optimistic_scalar,
    pessimistic_scalar,
    distribution_type,
    num_simulations,
    complexity_func=None,
    percentile=0.99,
    distribution_name=None,
):
    """
    Computes simulation and deterministic metrics for a single RCP file.
    Returns a pandas DataFrame row (as a dict) with all required metrics.
    """

    # Run simulation and get results
    simulation_start_time = time.perf_counter()
    max_durations, all_paths, activities = run_monte_carlo_simulator(
        rcp_path,
        optimistic_scalar,
        pessimistic_scalar,
        distribution_type,
        num_simulations,
        output_dir=None
    )
    simulation_runtime_seconds = time.perf_counter() - simulation_start_time
    
    max_durations = np.array(max_durations)

    # PERT (mean): (o + 4m + p) / 6
    most_likely_list = []
    optimistic_list = []
    pessimistic_list = []
    for idx, activity in enumerate(activities):
        if idx == 0 or idx == len(activities) - 1:
            most_likely_list.append(None)
            optimistic_list.append(None)
            pessimistic_list.append(None)
        else:
            most_likely_list.append(activity['duration'])
            optimistic_list.append(activity['optimistic'])
            pessimistic_list.append(activity['pessimistic'])

    pert_durations = []
    for idx in range(len(most_likely_list)):
        m, o, p = most_likely_list[idx], optimistic_list[idx], pessimistic_list[idx]
        if m is None or o is None or p is None:
            pert_durations.append(0)
        else:
            pert_durations.append((o + 4 * m + p) / 6)
    pert_critical = critical_path_duration(pert_durations, all_paths)

    
    alpha = None
    beta_val = None
    ln_mu = None
    ln_sigma = None

    # --- Lognormal Deterministic Critical Path Calculation ---
    path_durations = []
    path_optimistics = []
    path_pessimistics = []
    for path in all_paths:
        activity_indices = path[1:-1] if len(path) > 2 else []
        path_durations.append(sum(most_likely_list[idx] for idx in activity_indices))
        path_optimistics.append(sum(optimistic_list[idx] for idx in activity_indices))
        path_pessimistics.append(sum(pessimistic_list[idx] for idx in activity_indices))
    # Print all paths and their pessimistic durations
    # (No lognormal value prints)
    if path_durations:
        crit_idx = int(np.argmax(path_durations))
        crit_most_likely = path_durations[crit_idx]
        crit_pessimistic = max(path_pessimistics)
        crit_optimistic = max(path_optimistics)
        zscore = np.float32(norm.ppf(np.float32(percentile)))
        try:
            ln_p_o = np.log(crit_pessimistic - crit_optimistic)
            ln_m_o = np.log(crit_most_likely - crit_optimistic)
            sigma = (-zscore + np.sqrt(zscore**2 + 4 * (ln_p_o - ln_m_o))) / 2
            mu = ln_p_o - zscore * sigma
            ln_mu = mu
            ln_sigma = sigma
            lognormal_critical_mean = float(np.exp(mu + (sigma**2)/2) + crit_optimistic)
            lognormal_critical_sd = float(np.sqrt((np.exp(sigma**2) - 1) * np.exp(2 * mu + sigma**2)))
            lognormal_critical_p99 = float(np.exp(mu + sigma * norm.ppf(np.float32(.99))) + crit_optimistic)
            lognormal_percentiles = {
                percentile: float(
                    np.exp(mu + sigma * norm.ppf(np.float32(percentile) / 100.0)) + crit_optimistic
                )
                for percentile in PERCENTILE_LEVELS
            }
        except Exception as e:
            lognormal_critical_mean = -1
            lognormal_critical_sd = -1
            lognormal_critical_p99 = -1
            ln_mu = None
            ln_sigma = None
            lognormal_percentiles = {percentile: -1 for percentile in PERCENTILE_LEVELS}
    else:
        lognormal_critical_mean = -1
        lognormal_critical_sd = -1
        lognormal_critical_p99 = -1
        lognormal_percentiles = {percentile: -1 for percentile in PERCENTILE_LEVELS}


    # --- BB/2 Deterministic Critical Path Calculation (Project-level) ---
    if path_durations:
        crit_idx = int(np.argmax(path_durations))
        crit_most_likely = path_durations[crit_idx]
        crit_optimistic = max(path_optimistics)
        crit_pessimistic = max(path_pessimistics)
        #print(f"BB/2 network optimistic: {crit_optimistic}, most likely: {crit_most_likely}, pessimistic: {crit_pessimistic}")
        # Project-level beta parameters
        mu = (crit_optimistic + 4 * crit_most_likely + crit_pessimistic) / 6
        sigma = ((crit_pessimistic - crit_optimistic) / 6) / 2
        if crit_pessimistic > crit_optimistic and sigma > 0:
            alpha = ((mu - crit_optimistic) / (crit_pessimistic - crit_optimistic)) * (((mu - crit_optimistic) * (crit_pessimistic - mu) / (sigma ** 2)) - 1)
            beta_val = ((crit_pessimistic - mu) / (crit_pessimistic - crit_optimistic)) * (((mu - crit_optimistic) * (crit_pessimistic - mu) / (sigma ** 2)) - 1)
        else:
            alpha = 2
            beta_val = 2
        if alpha <= 0 or beta_val <= 0 or np.isnan(alpha) or np.isnan(beta_val):
            alpha = 2
            beta_val = 2
        # Mean and SD for beta distribution
        bb2_critical_mean = mu
        bb2_critical_sd = sigma
        # 99th percentile
        bb2_critical_p99 = float(beta_dist.ppf(.99, alpha, beta_val, loc=crit_optimistic, scale=crit_pessimistic - crit_optimistic))
        bb2_percentiles = {
            percentile: float(
                beta_dist.ppf(
                    percentile / 100.0,
                    alpha,
                    beta_val,
                    loc=crit_optimistic,
                    scale=crit_pessimistic - crit_optimistic,
                )
            )
            for percentile in PERCENTILE_LEVELS
        }
        #print(f"BB/2 project-level: mu={mu}, sigma={sigma}, alpha={alpha}, beta={beta_val}, p99={bb2_critical_p99}")
    else:
        bb2_critical_mean = -1
        bb2_critical_sd = -1
        bb2_critical_p99 = -1
        bb2_percentiles = {percentile: -1 for percentile in PERCENTILE_LEVELS}


    # --- New Metrics ---
    # 1. Network optimistic completion time
    network_optimistic = critical_path_duration(optimistic_list, all_paths)
    # 2. Network pessimistic completion time
    network_pessimistic = critical_path_duration(pessimistic_list, all_paths)
    # 3. Network most likely completion time
    network_most_likely = critical_path_duration(most_likely_list, all_paths)
    # 4. PERT SD for the critical path
    # Find the critical path for PERT (using pert_durations)
    crit_path = []
    max_duration = -1
    for path in all_paths:
        activity_indices = path[1:-1] if len(path) > 2 else []
        duration = sum(pert_durations[idx] for idx in activity_indices)
        if duration > max_duration:
            max_duration = duration
            crit_path = activity_indices
    # For PERT SD, sum variances of activities on the critical path
    pert_variance = 0
    for idx in crit_path:
        o = optimistic_list[idx]
        p = pessimistic_list[idx]
        if o is not None and p is not None:
            pert_variance += ((p - o) / 6) ** 2
    pert_sd = np.sqrt(pert_variance)

    pert_percentiles, pert_alpha, pert_beta = beta_triplet_percentiles(
        network_optimistic,
        network_most_likely,
        network_pessimistic,
        PERCENTILE_LEVELS,
        shape_weight=4,
    )
    sim_percentiles = {
        percentile: float(np.percentile(max_durations, percentile))
        for percentile in PERCENTILE_LEVELS
    }

    # Extract parent folder and file name (without extension) for source_file
    parent_folder = os.path.basename(os.path.dirname(rcp_path))
    file_stem = os.path.splitext(os.path.basename(rcp_path))[0]
    source_name = f"{parent_folder}_{file_stem}"

    metrics = {
        'source_file': source_name,
        'distribution': distribution_type,
        'num_simulations': num_simulations,
        'network_optimistic': network_optimistic,
        'network_pessimistic': network_pessimistic,
        'network_most_likely': network_most_likely,
        'pert_critical': pert_critical,
        'pert_sd': pert_sd,
        'bb2_critical_mean': bb2_critical_mean,
        'bb2_critical_sd': bb2_critical_sd,
        'bb2_critical_p99': bb2_critical_p99,
        'bb2_critical_p10': bb2_percentiles[10],
        'bb2_critical_p25': bb2_percentiles[25],
        'lognormal_critical_mean': lognormal_critical_mean,
        'lognormal_critical_sd': lognormal_critical_sd,
        'lognormal_critical_p99': lognormal_critical_p99,
        'lognormal_critical_p10': lognormal_percentiles[10],
        'lognormal_critical_p25': lognormal_percentiles[25],
        'sim_mean': float(np.mean(max_durations)),
        'sim_std': float(np.std(max_durations)),
        'sim_min': float(np.min(max_durations)),
        'sim_p10': sim_percentiles[10],
        'sim_p25': sim_percentiles[25],
        'sim_max': float(np.max(max_durations)),
        'sim_p50': float(np.percentile(max_durations, 50)),
        'sim_p90': float(np.percentile(max_durations, 90)),
        'sim_p95': float(np.percentile(max_durations, 95)),
        'sim_p99': float(np.percentile(max_durations, 99)),
    }

    add_prefixed_percentiles(metrics, 'pert', pert_percentiles)
    add_prefixed_percentiles(metrics, 'bb2', bb2_percentiles)
    add_prefixed_percentiles(metrics, 'lognormal', lognormal_percentiles)
    add_prefixed_percentiles(metrics, 'sim', sim_percentiles)


    # Add complexity measures from imported function
    try:
        sp, tf, ad, la = calculate_complexity_measures(rcp_path)
        metrics['SP'] = sp
        metrics['TF'] = tf
        metrics['AD'] = ad
        metrics['LA'] = la
    except Exception as e:
        print(f"Error in calculate_complexity_measures: {e}")

    metrics['simulation_runtime_seconds'] = simulation_runtime_seconds

    # Save histogram with overlaid analytical curves
    
    hist_output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output', 'Graphs Divide by 2')
    hist_filename = f"{source_name}_histogram.png"
    save_histogram(
        max_durations,
        hist_output_dir,
        filename=hist_filename,
        pert_mean=metrics['pert_critical'],
        pert_sd=metrics['pert_sd'],
        bb2_alpha=alpha,
        bb2_beta=beta_val,
        bb2_optimistic=metrics['network_optimistic'],
        bb2_pessimistic=metrics['network_pessimistic'],
        lognormal_mu=ln_mu,
        lognormal_sigma=ln_sigma,
        lognormal_optimistic=metrics['network_optimistic'],
        distribution_name=distribution_name,
        percentile=percentile
    )
    
    return pd.DataFrame([metrics])

def find_rcp_files(folder):
        # Recursively find all .rcp files in folder and subfolders
        return [y for x in os.walk(folder) for y in glob.glob(os.path.join(x[0], '*.rcp'))]

# Example usage (to be replaced with CLI or function call)
if __name__ == "__main__":

    save_path = None
    mode = input("Process a single file or a folder? (file/folder): ").strip().lower()
    if mode == 'file':
        filepath = input("Enter the path to the RCP file: ").strip()
        output = get_simulation_metrics(
            rcp_path=filepath,
            optimistic_scalar=0.8,
            pessimistic_scalar=1.9,
            distribution_type='triangular',
            num_simulations=10000,
            percentile = .999
        )
        save_choice = input("Would you like to save the results to a CSV file? (y/n): ").strip().lower()
        if save_choice == 'y':
            save_filename = input("Enter the desired CSV file name (without extension): ").strip()
            if not save_filename.endswith('.csv'):
                save_filename += '.csv'
            output_dir = os.path.join(os.path.dirname(__file__), 'output')
            os.makedirs(output_dir, exist_ok=True)
            save_path = os.path.join(output_dir, save_filename)
            output.to_csv(save_path, index=False)
            print(f"Results saved to {save_path}")
        else:
            print("Results not saved.")
    elif mode == 'folder':
        folder = input("Enter the path to the folder containing RCP files: ").strip()
        rcp_files = find_rcp_files(folder)
        results_dict = {}
        for rcp_file in rcp_files:
            df = get_simulation_metrics(
                rcp_path=rcp_file,
                optimistic_scalar=0.8,
                pessimistic_scalar=1.9,
                distribution_type='triangular',
                num_simulations=10000,
                percentile=.999
            )
            # Use source_name as key (already first column in df)
            results_dict[rcp_file] = df
        print(f"Processed {len(results_dict)} files.")
        # Auto-save all results to a single CSV file
        save_filename = 'batch_results.csv'
        output_dir = os.path.join(
            os.path.dirname(__file__),
            'output',
            'Output 10k Sims Divide by 2'
        )
        os.makedirs(output_dir, exist_ok=True)
        save_path = os.path.join(output_dir, save_filename)
        # Concatenate all DataFrames (each is a single row)
        all_df = pd.concat([df for df in results_dict.values()], ignore_index=True)
        all_df.to_csv(save_path, index=False)
        print(f"All results saved to {save_path}")
    else:
        print("Invalid mode selected.")



