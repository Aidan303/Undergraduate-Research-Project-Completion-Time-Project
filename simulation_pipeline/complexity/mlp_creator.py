import sys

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

def compute_progression_levels(node_successors):
	num_nodes = len(node_successors)
	predecessors = build_predecessors(node_successors)
	progression = [0] * num_nodes
	# For path reconstruction
	prev_node = [None] * num_nodes
	# Topological sort (Kahn's algorithm)
	in_degree = [len(pred) for pred in predecessors]
	queue = [i for i, deg in enumerate(in_degree) if deg == 0]
	for node in queue:
		progression[node] = 1
	processed = 0
	while queue:
		current = queue.pop(0)
		for succ in node_successors[current]:
			in_degree[succ] -= 1
			if progression[succ] < progression[current] + 1:
				progression[succ] = progression[current] + 1
				prev_node[succ] = current
			if in_degree[succ] == 0:
				queue.append(succ)
		processed += 1
	if processed != num_nodes:
		raise ValueError("Cycle detected in network")
	max_level = max(progression)
	# Find all nodes with maximal progression
	end_nodes = [i for i, lvl in enumerate(progression) if lvl == max_level]
	# Reconstruct paths
	paths = []
	for end in end_nodes:
		path = []
		node = end
		while node is not None:
			path.append(node)  # Keep as 0-based index
			node = prev_node[node]
		paths.append(list(reversed(path)))
	return max_level, paths

if __name__ == "__main__":
	if len(sys.argv) != 2:
		print("Usage: python MLP_Creator.py <path_to_rcp_file>")
		sys.exit(1)
	rcp_file = sys.argv[1]
	node_successors = parse_rcp_file(rcp_file)
	maximal_progression, paths = compute_progression_levels(node_successors)
	print(f"Maximal Progression Level (including node 0 as start): {maximal_progression}")
	print(f"If you ignore node 0, the Maximal Progression Level is: {maximal_progression - 1}")
	print("Note: This script now uses 0-based node indices. Node 0 is the start node. If you wish to report MPL from the first activity after the start node, subtract 1 from the above value.")
	print("\nPath(s) achieving Maximal Progression Level (0-based indices):")
	for path in paths:
		if path:
			path_str = " -> ".join(str(n) for n in path[:-1])
			end_str = f"{path[-1]} (end)"
			if path_str:
				print(f"{path_str} -> {end_str}")
			else:
				print(end_str)
