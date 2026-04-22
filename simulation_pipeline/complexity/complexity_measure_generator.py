import os
import pandas as pd

	
# Helper: Calculate progressive level for each node (longest path from start to node)
def calculate_progressive_levels(filename):
	node_successors = parse_rcp_file(filename)
	num_nodes = len(node_successors)
	predecessors = build_predecessors(node_successors)
	progressive = [None] * num_nodes
	# Exclude dummy start (0) and end (num_nodes-1) from predecessor checks
	for i in range(num_nodes):
		filtered_preds = [p for p in predecessors[i] if p != 0 and p != num_nodes-1]
		if not filtered_preds:
			progressive[i] = 1
	changed = True
	while changed:
		changed = False
		for i in range(num_nodes):
			filtered_preds = [p for p in predecessors[i] if p != 0 and p != num_nodes-1]
			if progressive[i] is None and filtered_preds:
				pred_levels = [progressive[p] for p in filtered_preds if progressive[p] is not None]
				if len(pred_levels) == len(filtered_preds):
					max_pred = max(pred_levels)
					new_val = max_pred + 1
					if progressive[i] != new_val:
						progressive[i] = new_val
						changed = True
	# Ensure all nodes with no (non-dummy) predecessors are set to 1
	for i in range(num_nodes):
		filtered_preds = [p for p in predecessors[i] if p != 0 and p != num_nodes-1]
		if not filtered_preds:
			progressive[i] = 1
	return progressive

# Helper: Calculate regressive level for each node (longest path from node to end)
def calculate_regressive_levels(filename):
	node_successors = parse_rcp_file(filename)
	num_nodes = len(node_successors)
	mpl, _ = calculate_mpl(filename)
	regressive = [None] * num_nodes
	# Exclude dummy start (0) and end (num_nodes-1) from successor checks
	for i in range(num_nodes):
		filtered_succs = [s for s in node_successors[i] if s != 0 and s != num_nodes-1]
		if not filtered_succs:
			regressive[i] = mpl
	changed = True
	while changed:
		changed = False
		for i in range(num_nodes):
			filtered_succs = [s for s in node_successors[i] if s != 0 and s != num_nodes-1]
			if regressive[i] is None and filtered_succs:
				succ_levels = [regressive[s] for s in filtered_succs if regressive[s] is not None]
				if len(succ_levels) == len(filtered_succs):
					min_succ = min(succ_levels)
					new_val = min_succ - 1
					if regressive[i] != new_val:
						regressive[i] = new_val
						changed = True
	# Ensure all nodes with no (non-dummy) successors are set to MPL
	for i in range(num_nodes):
		filtered_succs = [s for s in node_successors[i] if s != 0 and s != num_nodes-1]
		if not filtered_succs:
			regressive[i] = mpl
	return regressive

def parse_rcp_file(filename):
	with open(filename, 'r') as f:
		lines = [line.strip() for line in f if line.strip()]
	num_nodes = int(lines[0].split()[0])
	# Data starts at line 3 (0-based index 2)
	node_successors = [[] for _ in range(num_nodes)]
	for idx, line in enumerate(lines[2:2+num_nodes]):
		parts = line.split()
		num_succ = int(parts[5])
		if num_succ > 0:
			successors = [int(x)-1 for x in parts[6:6+num_succ]]
			node_successors[idx] = successors
	return node_successors

def build_predecessors(node_successors):
	num_nodes = len(node_successors)
	predecessors = [[] for _ in range(num_nodes)]
	for node, succs in enumerate(node_successors):
		for succ in succs:
			predecessors[succ].append(node)
	return predecessors

def calculate_mpl(filename):
	# Dummy nodes are included for path anchoring, but PL calculation ignores dummy predecessors
	progressive = calculate_progressive_levels(filename)
	max_level = max(progressive)
	# For path reconstruction, use previous logic if needed, but for MPL just return max progressive level
	return max_level-1, []

# Stub functions for complexity measures
def calculate_SP(filename):
	node_successors = parse_rcp_file(filename)
	num_nodes = len(node_successors)
	predecessors = build_predecessors(node_successors)
	progressive = calculate_progressive_levels(filename)
	regressive = calculate_regressive_levels(filename)
	# Exclude dummy start (index 0) and dummy end (index num_nodes-1) from predecessor/successor counts
	for i in range(num_nodes):
		# Exclude dummy start node (0) from predecessors
		pred_count = len([p for p in predecessors[i] if p != 0 and p != num_nodes-1])
		# Exclude dummy end node (num_nodes-1) from successors
		succ_count = len([s for s in node_successors[i] if s != 0 and s != num_nodes-1])
	mpl, _ = calculate_mpl(filename)
	# Exclude dummy start and end nodes from total node count for metrics
	effective_nodes = num_nodes - 2 if num_nodes > 2 else 1
	if effective_nodes == 1:
		return 1
	else:
		return  round((mpl - 1) / (effective_nodes - 1), 3)
		

def calculate_TF(filename):
	node_successors = parse_rcp_file(filename)
	num_nodes = len(node_successors)
	mpl, _ = calculate_mpl(filename)
	# Exclude dummy start and end nodes from total node count for metrics
	effective_nodes = num_nodes - 2 if num_nodes > 2 else 1
	if mpl == 1 or mpl == effective_nodes:
		return 0
	progressive = calculate_progressive_levels(filename)
	regressive = calculate_regressive_levels(filename)
	total = 0
	for i in range(num_nodes):
		total += regressive[i] - progressive[i]
	denominator = (mpl - 1) * (effective_nodes - mpl)
	if denominator == 0:
		return 0
	return round(total / denominator, 3)

def calculate_AD(filename):
    
	node_successors = parse_rcp_file(filename)
	num_nodes = len(node_successors)
	mpl, _ = calculate_mpl(filename)
	# Exclude dummy start and end nodes
	non_dummy_indices = list(range(1, num_nodes-1)) if num_nodes > 2 else []
	num_non_dummy = len(non_dummy_indices)
	if mpl == 1 or mpl == num_non_dummy:
		return 0
	progressive = calculate_progressive_levels(filename)
	# Compute w_hat
	w_hat = num_non_dummy / mpl
	# Count activities at each PL level (excluding dummy nodes)
	wa_by_level = {level: 0 for level in range(1, mpl+1)}
	for i in non_dummy_indices:
		pl = progressive[i]
		if 1 <= pl <= mpl:
			wa_by_level[pl] += 1
	# Calculate aw (total absolute deviation)
	aw = sum(abs(wa_by_level[a] - w_hat) for a in range(1, mpl+1))
	# Calculate amax
	amax = 2 * (mpl - 1) * (w_hat - 1)
	if amax == 0:
		return 0
	return round(aw / amax, 3)

def calculate_LA(filename):
    
	node_successors = parse_rcp_file(filename)
	num_nodes = len(node_successors)
	mpl, _ = calculate_mpl(filename)
	# Exclude dummy start and end nodes
	non_dummy_indices = list(range(1, num_nodes-1)) if num_nodes > 2 else []
	n = len(non_dummy_indices)
	if n == 0 or mpl < 2:
		return 0
	progressive = calculate_progressive_levels(filename)
	# Count activities at each PL level (excluding dummy nodes)
	wa_by_level = {level: 0 for level in range(1, mpl+1)}
	for i in non_dummy_indices:
		pl = progressive[i]
		if 1 <= pl <= mpl:
			wa_by_level[pl] += 1
	w1 = wa_by_level[1]
	# Count arcs of length l between non-dummy nodes
	n0_1 = 0
	for i in non_dummy_indices:
		for j in node_successors[i]:
			if j in non_dummy_indices:
				l = progressive[j] - progressive[i]
				if l == 1:
					n0_1 += 1
	# Compute D = sum_{a=1}^{mpl-1} wa * wa+1
	D = sum(wa_by_level[a] * wa_by_level[a+1] for a in range(1, mpl))
	if D == n - w1:
		return 1
	elif D > n - w1:
		return round((n0_1 - n + w1) / (D - n + w1), 3)
	else:
		return 0


def calculate_complexity_measures(filename):
    sp = calculate_SP(filename)
    tf = calculate_TF(filename)
    ad = calculate_AD(filename)
    la = calculate_LA(filename)
    return sp, tf, ad, la

def process_all_files_and_update_csv(
	csv_path="data_libraries/support_excel_sheets/complexity_organized_sets.csv",
	base_folder="data_libraries/mt/MT30"
):
	"""
	Iterates through all .rcp files in specified subfolders in numeric order, computes SP, LA, AD, TF,
	and writes the results to the output CSV, row-by-row, matching DataFrame row order to CSV row order (excluding header).
	"""
	import re
	df = pd.read_csv(csv_path)
	# Folder prefixes in numeric order
	folder_prefixes = ["1", "2.1", "2.2", "3.1", "3.2", "3.3", "4.1", "4.2", "4.3"]
	# Find all relevant folders in base_folder
	all_folders = [f for f in os.listdir(base_folder) if os.path.isdir(os.path.join(base_folder, f))]
	def folder_sort_key(name):
		# Sort by prefix order, then lexicographically
		for i, prefix in enumerate(folder_prefixes):
			if name.startswith(prefix):
				return (i, name)
		return (len(folder_prefixes), name)
	sorted_folders = sorted(all_folders, key=folder_sort_key)
	# Gather all .rcp files in order
	rcp_files = []
	for folder in sorted_folders:
		folder_path = os.path.join(base_folder, folder)
		files = [f for f in os.listdir(folder_path) if f.lower().endswith('.rcp')]
		# Sort files numerically by EV number if possible
		def file_sort_key(name):
			m = re.search(r'EV(\d+)', name)
			return int(m.group(1)) if m else name
		files_sorted = sorted(files, key=file_sort_key)
		for f in files_sorted:
			rcp_files.append(os.path.join(folder_path, f))
	# Compute measures for each file
	results = []
	for idx, file_path in enumerate(rcp_files):
		try:
			sp = calculate_SP(file_path)
			la = calculate_LA(file_path)
			ad = calculate_AD(file_path)
			tf = calculate_TF(file_path)
			if isinstance(sp, tuple):
				sp = sp[-1]
			results.append((sp, la, ad, tf))
		except Exception as e:
			print(f"[ERROR] Calculation failed for file {file_path}: {e}")
			results.append((None, None, None, None))
	# Write results to the output CSV, row-by-row (skip header row)
	for i, (sp, la, ad, tf) in enumerate(results):
		if i >= len(df):
			break
		df.at[i, 'SP'] = sp
		df.at[i, 'LA'] = la
		df.at[i, 'AD'] = ad
		df.at[i, 'TF'] = tf
	df.to_csv(csv_path, index=False)
	print("Processing complete. CSV updated.")
	
if __name__ == "__main__":
	process_all_files_and_update_csv()