# Data Structures & Algorithms — Course Waiver Portfolio
**Applicant:** Aidan  
**Date:** April 17, 2026  
**Purpose:** Demonstration of prior mastery of Data Structures and Algorithms concepts as evidence for graduate course waiver

---

## Overview

This document presents concrete examples of Data Structures and Algorithms concepts drawn from two independent coding projects:

1. **Monte Carlo Project Scheduling Simulator** (`Independent Study` workspace) — 44+ Python files implementing a full simulation pipeline, from network graph parsing and path generation to statistical clustering and complexity analysis.
2. **March Madness ML Prediction System** (GitHub: `Aidan303/March-Madness-ML-Prediction`) — A machine learning pipeline for NCAA bracket prediction, including feature engineering, model selection, and bracket visualization.

All examples were written for real, applied purposes — not as classroom exercises. The examples below correspond directly to the core topics covered in the bridging course.

---

## 1. Graph Representation & Adjacency Lists

**Concept:** Graphs are one of the most fundamental data structures in computer science, typically represented as adjacency lists or adjacency matrices.

**Example — `simulation_pipeline/current/simulator.py`, `simulation_pipeline/rcp_generation/build_rcp.py`**

Project schedules are modeled as directed acyclic graphs (DAGs), where nodes represent activities and directed edges represent precedence relationships. The graph is explicitly constructed as an adjacency list using dictionaries:

```python
# node_successors maps each node ID to a list of successor node IDs
node_successors = {1: [2, 3], 2: [4], 3: [4], 4: []}
```

This structure supports O(1) neighbor lookup by node ID and is the standard adjacency-list representation taught in introductory DSA courses.

---

## 2. Stack-Based Depth-First Search (DFS) with Cycle Avoidance

**Concept:** Depth-first search using an explicit stack is a foundational graph traversal algorithm. Cycle avoidance is a standard extension used in path enumeration problems.

**Example — `simulation_pipeline/current/simulator.py`, lines 192–200**

The simulation engine enumerates all paths from the source node to the sink node through the project network. This is implemented as a textbook iterative DFS using an explicit stack of `(node, path)` tuples:

```python
stack = [(start_node, [start_node])]
while stack:
    node, path = stack.pop()
    for succ in node_successors[node]:
        if succ not in path:  # avoid cycles
            new_path = path + [succ]
            if succ == end_node:
                all_paths.append(new_path)
            else:
                stack.append((succ, new_path))
```

**DSA concepts demonstrated:**
- Explicit stack structure (list with `.append()` / `.pop()`)
- Iterative DFS traversal
- Visited-set-style cycle detection via path membership check
- All-paths enumeration in a DAG

---

## 3. Topological Sort (Kahn's Algorithm) with Cycle Detection

**Concept:** Topological sorting is a canonical graph algorithm applied to DAGs. Kahn's algorithm uses a queue of zero-in-degree nodes and is the standard taught implementation.

**Example — `simulation_pipeline/complexity/mlp_creator.py`, lines 31–48**

The network validator implements Kahn's algorithm in full, including cycle detection:

```python
# Initialize in-degree counts for all nodes
in_degree = {node: 0 for node in graph}
for node in graph:
    for successor in graph[node]:
        in_degree[successor] += 1

# Start with all nodes that have no predecessors
queue = [node for node in graph if in_degree[node] == 0]
topo_order = []

while queue:
    node = queue.pop(0)
    topo_order.append(node)
    for successor in graph[node]:
        in_degree[successor] -= 1
        if in_degree[successor] == 0:
            queue.append(successor)

if len(topo_order) != len(graph):
    raise ValueError("Cycle detected in network")
```

**DSA concepts demonstrated:**
- Kahn's topological sort algorithm
- Queue data structure (list used as FIFO)
- In-degree tracking via hash map
- Cycle detection as a correctness guarantee

---

## 4. Longest Path on a DAG (Dynamic Programming)

**Concept:** Dynamic programming solves problems by breaking them into overlapping subproblems and storing intermediate results. Computing the longest path on a DAG is a classic DP problem.

**Example — `simulation_pipeline/complexity/complexity_measure_generator.py`, lines 5–62**

The complexity analyzer computes "progressive levels" (longest path from source to each node) and "regressive levels" (longest path from each node to sink) for every node in the project network. This follows the standard bottom-up DP pattern:

```python
# Initialize all levels to 0
progressive_levels = {node: 0 for node in nodes}

# Iteratively update: a node's level = max of its predecessors' levels + 1
changed = True
while changed:
    changed = False
    for node in nodes:
        for pred in predecessors[node]:
            new_level = progressive_levels[pred] + 1
            if new_level > progressive_levels[node]:
                progressive_levels[node] = new_level
                changed = True
```

**DSA concepts demonstrated:**
- Bottom-up dynamic programming on a DAG
- Optimal substructure: longest path to node N depends on longest paths to its predecessors
- Iterative convergence pattern (equivalent to relaxation in Bellman-Ford)

---

## 5. Recursive Tree Traversal

**Concept:** Recursion and tree traversal are core topics in both data structures and algorithm design. Binary trees are traversed using pre-order, in-order, or post-order recursive strategies.

**Example — `simulation_pipeline/current/clustering_analysis.py`, lines 305–362**

A decision tree trained on simulation output is interpreted by recursively traversing its binary tree structure. The function `_collect_leaf_conditions()` follows a standard recursive tree traversal pattern:

```python
def _collect_leaf_conditions(tree, node_id, conditions, results):
    # Base case: leaf node
    if tree.children_left[node_id] == TREE_LEAF:
        results.append(list(conditions))
        return
    
    # Recurse left (condition true)
    feature = tree.feature[node_id]
    threshold = tree.threshold[node_id]
    conditions.append((feature, "<=", threshold))
    _collect_leaf_conditions(tree, tree.children_left[node_id], conditions, results)
    conditions.pop()
    
    # Recurse right (condition false)
    conditions.append((feature, ">", threshold))
    _collect_leaf_conditions(tree, tree.children_right[node_id], conditions, results)
    conditions.pop()
```

**DSA concepts demonstrated:**
- Recursive function design with a clear base case and recursive case
- Binary tree traversal (both children explored)
- Backtracking pattern (appending/popping conditions)
- Accumulation of results across recursive calls

---

## 6. Recursive Path Generation in a Directed Graph

**Concept:** Recursion applied to graph traversal — enumerating all paths from a source node by branching at each decision point.

**Example — `archive/legacy_course_exports/course_files_export_v1/Project Time Completion Project/python_code/Path Generator/path_generator.py`, lines 80–130**

```python
def generate_path(current_node, current_path, all_paths, successors):
    if not successors[current_node]:  # base case: sink node
        all_paths.append(list(current_path))
        return
    for next_node in successors[current_node]:
        current_path.append(next_node)
        generate_path(next_node, current_path, all_paths, successors)
        current_path.pop()  # backtrack
```

**DSA concepts demonstrated:**
- Recursive graph traversal
- Backtracking (append/pop pattern)
- All-paths enumeration

---

## 7. Hash Tables — O(1) Lookup & Mapping

**Concept:** Hash tables (Python `dict`) provide O(1) average-case insertion and lookup. Using dicts over lists for keyed access is a fundamental algorithmic efficiency choice.

**Example — `simulation_pipeline/rcp_generation/build_rcp.py`, lines 44–45, 216**

```python
# Column header to index mapping — O(1) lookup instead of O(n) list search
header_map: Dict[str, int] = {header: idx for idx, header in enumerate(headers)}

# Activity ID remapping with a dict comprehension
id_map = {activity["original_id"]: idx + 1
          for idx, activity in enumerate(activities)}
```

**Example — `simulation_pipeline/current/clustering_analysis.py`, line 128**

```python
# Nested dict for multi-level O(1) lookup: method -> percentile -> column name
method_maps: Dict[str, Dict[str, str]] = {}
```

**DSA concepts demonstrated:**
- Hash map construction via dict comprehension
- O(1) keyed access vs. O(n) linear search
- Nested hash map (multi-level indexing)

---

## 8. Frequency Counting with a Heap-Backed Structure (`Counter`)

**Concept:** Counting frequencies is a common algorithmic pattern. Python's `collections.Counter` uses a heap internally for `.most_common()`, making it a practical application of the heap/priority-queue concept.

**Example — `simulation_pipeline/rcp_generation/build_rcp.py`, lines 67–75**

```python
from collections import Counter

counter = Counter()
for cell in column_cells:
    counter[cell.fill.type] += 1

most_common_fill = counter.most_common(1)[0][0]  # O(n) heap extraction
```

**DSA concepts demonstrated:**
- Frequency counting pattern
- `Counter` as a hash map specialized for counting
- `.most_common(k)` backed by a heap — practical use of priority queue semantics

---

## 9. Custom Sorting with Key Functions & Lambda Comparators

**Concept:** Sorting is among the most studied algorithmic topics. Writing custom key functions and comparators demonstrates understanding of how comparison-based sorting algorithms generalize.

**Example — `simulation_pipeline/complexity/complexity_measure_generator.py`, lines 220–236**

```python
import re

def file_sort_key(name):
    # Extract numeric EV index for numeric (not lexicographic) sort order
    m = re.search(r'EV(\d+)', name)
    return int(m.group(1)) if m else float('inf')

files.sort(key=file_sort_key)
```

**Example — `simulation_pipeline/current/clustering_analysis.py`, lines 101, 281**

```python
# Sort percentile labels numerically by extracted value
sorted_tokens = sorted(common_tokens, key=percentile_sort_key)

# Sort clustering results by MAPE error metric
best_to_worst = sorted(cluster_mapes.items(), key=lambda item: item[1])
```

**DSA concepts demonstrated:**
- Stable sort with custom key extraction
- Lambda comparators
- Numeric vs. lexicographic sort distinction
- Multi-criteria ordering

---

## 10. Set Operations

**Concept:** Sets implement the mathematical set with O(1) average membership testing and support for union, intersection, and difference operations.

**Example — `simulation_pipeline/current/clustering_analysis.py`, lines 143–151**

```python
# Use set intersection to find columns present in ALL methods
common_tokens = set(sim_map.keys())
for method in method_maps:
    common_tokens &= set(method_maps[method].keys())  # intersection
```

**Example — `simulation_pipeline/rcp_generation/build_rcp.py`, lines 54–62**

```python
# Set comprehension for O(1) membership validation
required_set = {name.strip() for name in required_headers}
row_names = {value.strip() for value in header_row}
missing = required_set - row_names  # set difference
```

**DSA concepts demonstrated:**
- Set construction and comprehensions
- Set intersection (`&=`) and difference (`-`)
- O(1) membership testing vs. O(n) list containment

---

## 11. Multi-Key Sorting & Tournament Slot Ordering

**Concept:** Real-world sorting problems often require ordering by multiple criteria simultaneously. Multi-key sorts (primary key, secondary key, etc.) are a standard topic in DSA courses alongside basic comparison sorts.

**Example — `March-Madness-ML-Prediction`: `build_2026_tourney_slots_from_seeds.py`**

Tournament bracket slots must be assigned in a specific conventional order (rounds first, play-ins last). The code constructs the ordering with a multi-key sort on a structured DataFrame:

```python
out.sort_values(["round_order", "slot_type", "slot_id"], inplace=True)
```

A set is also built from seed entries to validate slot membership before insertion:

```python
seed_set = set(seeds["Seed"])
if slot_seed not in seed_set:   # O(1) average — set membership
    missing.append(slot_seed)
```

**Big-O analysis:**
- Multi-key sort on n rows: O(n log n)
- Set construction from n seeds: O(n) time, O(n) space
- Per-item membership check: O(1) average

**DSA concepts demonstrated:**
- Multi-key comparison sort
- Ordering invariants as a correctness constraint
- Set used deliberately for O(1) membership over O(n) list scan

---

## 12. Top-K Selection via Sort-Then-Slice

**Concept:** Selecting the k best items from a collection is a classical DSA problem. The naive approach is to sort all n items and take the first k — O(n log n) — which is optimal when k is not much smaller than n.

**Example — `March-Madness-ML-Prediction`: `select_top2_feature_sets.py`**

Candidate model feature sets are ranked by multiple metrics (log loss, AUC, upset accuracy) and the top 2 are selected for final training:

```python
rankings = runs_df.sort_values(
    ["log_loss", "auc", "upset_acc"],
    ascending=[True, False, False]
)
top2 = rankings.head(2)
```

**Big-O analysis:**
- Sorting n candidate runs: O(n log n)
- Selecting top-2 after sort: O(1) (O(k) for top-k in general)
- Overall: O(n log n), dominated by the sort

**DSA concepts demonstrated:**
- Sort-based top-K selection
- Multi-criteria ranking with mixed ascending/descending keys
- Understanding that k-selection cost after sorting is O(k), not O(n)

---

## 13. Search via Hash-Map Membership (Required Key Validation)

**Concept:** Searching for the presence of required keys in a collection is a fundamental operation. Using a hash map reduces each lookup from O(n) (linear scan) to O(1) average.

**Example — `March-Madness-ML-Prediction`: `build_bracket_visuals.py`**

Before rendering the bracket, the code validates that every required slot has a prediction entry. Rather than scanning a list for each slot, a dictionary of predictions is used to make each check O(1):

```python
required_slots = build_required_slot_list()
missing = [slot for slot in required_slots if slot not in predictions]
```

**Big-O analysis:**
- Let r = number of required slots
- Loop: O(r)
- Each `slot not in predictions` check (dict): O(1) average
- Overall: O(r) — vs. O(r × n) if predictions were stored in a list

**DSA concepts demonstrated:**
- Hash map used explicitly to reduce search cost
- List comprehension as a filtered search pattern
- Quantitative distinction between O(1) and O(n) search

---

## 14. Approximate String Matching (Closest-Match Search)

**Concept:** Not all search is exact. Approximate search algorithms — which find the "closest" match under some distance metric — appear in DSA courses as an extension of basic search and string algorithms.

**Example — `March-Madness-ML-Prediction`: `build_2026_tourney_seeds_from_bracket_csv.py`**

When a team name in the input CSV does not exactly match the known name list, the code falls back through a structured resolution pipeline, ending with approximate matching via `difflib`:

```python
# Resolution order: exact override → builtin alias → known map → approximate
if name in overrides:
    return overrides[name]                        # O(1)
if name in builtin_aliases:
    return builtin_aliases[name]                  # O(1)
if name in known_name_map:
    return known_name_map[name]                   # O(1)

# Fall back to approximate search
suggestions = difflib.get_close_matches(name, known_names, n=3, cutoff=0.6)
```

**Big-O analysis:**
- Exact dict lookups: O(1) each
- `get_close_matches` over N candidates: O(N × L) where L is average string length — characteristically more expensive than hash lookup, motivating the exact-first design

**DSA concepts demonstrated:**
- Cascaded search with decreasing efficiency (exact → approximate)
- String similarity as a search metric
- Deliberate algorithmic trade-off: cheap exact lookups as a fast path before expensive approximate search

---

## 15. Registry Pattern: Dictionary-Backed Metadata Store with Filtering & Sorting

**Concept:** A registry is a dictionary-based data structure that maps keys to structured metadata objects. It combines hash-map lookup with iteration, filtering, and sorting — demonstrating multiple DS operations in sequence.

**Example — `March-Madness-ML-Prediction`: `stat_engine/registry.py`**

```python
STAT_REGISTRY: Dict[str, StatDefinition] = { ... }

def get_stat(abbrev: str) -> StatDefinition:
    if abbrev not in STAT_REGISTRY:               # O(1)
        raise KeyError(f"Unknown stat: {abbrev}")
    return STAT_REGISTRY[abbrev]                  # O(1)

def list_stats(category: str = None) -> List[str]:
    entries = STAT_REGISTRY.items()               # O(n) iteration
    if category:
        entries = [(k, v) for k, v in entries     # O(n) filter
                   if v.category == category]
    return sorted(k for k, _ in entries)          # O(m log m) sort
```

**Big-O analysis:**
- Direct lookup: O(1) average
- Filtered iteration over n registry entries: O(n)
- Sorting m results: O(m log m)

**DSA concepts demonstrated:**
- Dictionary as a structured metadata store
- Error-handling on failed lookup (standard map contract)
- Filtering followed by sorting — composition of linear and log-linear operations

---

## 16. Temporal Fold Construction (Sorting + Chunking + Set Splits)

**Concept:** Building time-aware cross-validation folds requires sorting, chunking an array into equal parts, and constructing set-based train/test splits — a practical composition of multiple fundamental DSA operations.

**Example — `March-Madness-ML-Prediction`: `run_feature_usefulness_analysis.py`**

```python
unique_seasons = sorted(df["Season"].unique())   # sort: O(s log s)
fold_size = len(unique_seasons) // n_folds

folds = []
for i in range(n_folds):
    test_seasons = set(unique_seasons[i*fold_size:(i+1)*fold_size])  # O(fold_size)
    train_seasons = set(unique_seasons) - test_seasons               # set difference O(s)
    if len(train_seasons) >= min_train:
        folds.append((train_seasons, test_seasons))
```

**Big-O analysis:**
- Sorting s unique seasons: O(s log s)
- Slicing and set construction per fold: O(s) total
- Overall: O(s log s) dominated by sort

**DSA concepts demonstrated:**
- Sort as a prerequisite to correct chunking
- Array slicing with computed index bounds
- Set difference for complement computation
- Correctness constraint checked before accumulating results

---

## 17. Data Cleaning Algorithm: Max-Length Scan, Column Diffing, and the List-vs-Set Trade-off

**Concept:** A key theme in DSA is that the choice of data structure directly determines algorithmic complexity. This example makes that trade-off explicit.

**Example — `Aidan303/Project-Prediction-Analysis`: `python_code/File Combination/data_cleaning.py`**

When combining heterogeneous datasets, columns vary per file. The cleaning algorithm finds the maximum column count, identifies missing columns per file, and pads them:

```python
max_length = max(len(v) for v in datasets.values())   # O(F)

for name, dataset in datasets.items():
    # If columns stored as list: O(C²) — each 'not in list' is O(C)
    missing_cols = [col for col in master_cols if col not in dataset.columns]
    
    # If columns stored as set: O(C) — each 'not in set' is O(1)
    col_set = set(dataset.columns)
    missing_cols = [col for col in master_cols if col not in col_set]
    
    for col in missing_cols:
        dataset[col] = None   # pad missing columns
```

**Big-O analysis:**
- Finding max_length across F files: O(F)
- Missing column detection — list approach: O(C²) per file → O(F × C²) total
- Missing column detection — set approach: O(C) per file → O(F × C) total
- This is a concrete case where replacing a list with a set reduces a quadratic operation to linear

**DSA concepts demonstrated:**
- Linear scan for maximum value: O(n)
- Explicit O(C²) → O(C) optimization by switching from list to set membership
- Data structure choice as the primary lever for algorithmic improvement

---

## Concept Coverage Summary

| Course Topic | Demonstrated | Key File(s) |
|---|:---:|---|
| Sorting algorithms & comparators | ✅ | `clustering_analysis.py`, `complexity_measure_generator.py`, `build_2026_tourney_slots_from_seeds.py` |
| Top-K selection | ✅ | `select_top2_feature_sets.py` |
| Multi-key sorting | ✅ | `build_2026_tourney_slots_from_seeds.py`, `clustering_analysis.py` |
| Searching (exact — hash map) | ✅ | `build_bracket_visuals.py`, `simulator.py` |
| Searching (approximate — string match) | ✅ | `build_2026_tourney_seeds_from_bracket_csv.py` |
| Big-O awareness (O(1) vs O(n) trade-offs) | ✅ | `build_rcp.py`, `clustering_analysis.py`, `data_cleaning.py` |
| Stacks | ✅ | `simulator.py` |
| Queues | ✅ | `mlp_creator.py` (Kahn's algorithm) |
| Heaps / Priority Queues | ✅ | `build_rcp.py` (`Counter.most_common`) |
| Hash tables / Dictionaries | ✅ | `build_rcp.py`, `clustering_analysis.py`, `registry.py`, `kenpom_loader.py` |
| Sets | ✅ | `clustering_analysis.py`, `build_rcp.py`, `build_2026_tourney_slots_from_seeds.py`, `data_cleaning.py` |
| Graphs (adjacency list) | ✅ | `simulator.py`, `build_rcp.py` |
| Graph traversal (DFS) | ✅ | `simulator.py` |
| Topological sort | ✅ | `mlp_creator.py` |
| Cycle detection | ✅ | `mlp_creator.py`, `simulator.py` |
| Trees & recursive tree traversal | ✅ | `clustering_analysis.py` |
| Recursion & backtracking | ✅ | `path_generator.py`, `clustering_analysis.py` |
| Dynamic programming | ✅ | `complexity_measure_generator.py` |
| Registry / metadata store pattern | ✅ | `registry.py` |
| Temporal/fold-based data partitioning | ✅ | `run_feature_usefulness_analysis.py` |

---

## Context & Significance

The examples in this document are drawn from two independent applied projects — not coursework or tutorials. The Monte Carlo simulation system was built for graduate-level independent research on project schedule risk. The March Madness prediction system is a full ML pipeline covering data acquisition, feature engineering, model selection, and visualization, written entirely outside of any academic requirement.

The algorithmic choices throughout reflect genuine engagement with performance trade-offs: hash maps chosen deliberately over lists to reduce search complexity, sets used for O(1) membership over O(n) containment, and sort-based top-K used with explicit awareness of its O(n log n) cost. Several examples — Kahn's topological sort with cycle detection, longest-path DP on a DAG, and the cascaded exact-to-approximate search design — represent concepts typically introduced at an intermediate or graduate level, well beyond the scope of an introductory bridging course.
