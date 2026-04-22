## build_rcp.py

A reusable Python script to generate RCP (Resource-Constrained Project Scheduling) files from project workbooks using the DSLIB analysis sheet as a reference.

### Overview

This script reads a project workbook (e.g., an Excel file containing a "Baseline Schedule" sheet) and generates an RCP file in the standardized format used for project scheduling research. The script validates activity counts and resource totals against the DSLIB reference workbook.

### Requirements

- Python 3.7+
- openpyxl
- pandas (optional, for initial data exploration)

### Usage

#### Basic Usage

```bash
python build_rcp.py PROJECT_WORKBOOK.xlsx
```

This generates `nursing_home.rcp` (default output) by matching the project workbook name to the DSLIB sheet.

#### Command-Line Options

```bash
python build_rcp.py PROJECT_WORKBOOK.xlsx [OPTIONS]
```

**Arguments:**
- `PROJECT_WORKBOOK.xlsx` (required): Path to the project Excel workbook (e.g., "C2011-01 Nursing Home Noordhinder.xlsx")

**Options:**
- `--dslib-path DSLIB.xlsx`: Path to the DSLIB analysis workbook (default: `DSLIB_Analysis_Scheet.xlsx`). Must contain a "DSLIB" sheet with columns "Code", "Project name", "# activities", "Renewable", and "Consumable".
- `--baseline-sheet SHEET_NAME`: Name of the sheet in the project workbook containing the baseline schedule (default: `Baseline Schedule`). The sheet must have columns "ID", "Predecessors", "Successors", "Resource Demand", and "Baseline duration (in calendar days)".
- `--output OUTPUT.rcp`: Output RCP filename (default: `nursing_home.rcp`).
- `--project-code CODE`: Explicit project code to match in the DSLIB sheet (e.g., "C2011-01"). Useful if auto-detection fails.
- `--project-name NAME`: Explicit project name to match in DSLIB. Useful if auto-detection fails.
- `--dslib-row ROW`: Explicit row number in the DSLIB sheet (1-indexed). Use if auto-detection fails.

#### Examples

```bash
# Generate RCP for the C2011 nursing home project
python build_rcp.py "C2011-01 Nursing Home Noordhinder.xlsx" --output nursing_home.rcp

# Use explicit project code
python build_rcp.py "C2011-01 Nursing Home Noordhinder.xlsx" --project-code "C2011-01"

# Specify custom DSLIB and output paths
python build_rcp.py "project.xlsx" --dslib-path "/path/to/DSLIB.xlsx" --output "/output/project.rcp"

# Use a different baseline schedule sheet name
python build_rcp.py "project.xlsx" --baseline-sheet "Schedule (Final)" --output project.rcp
```

### Input Format

#### Project Workbook

The project workbook must contain a "Baseline Schedule" sheet (or custom sheet specified by `--baseline-sheet`) with the following columns:

| Column | Description |
|--------|-------------|
| **ID** | Unique activity identifier (numeric or alphanumeric) |
| **Name** | Activity name (optional, for reference) |
| **Predecessors** | Predecessor activity IDs (optional, not used in RCP) |
| **Successors** | Successor activity IDs as "ID1FS, ID2FS, ..." (FS is stripped; only numeric IDs are retained) |
| **Baseline duration (in calendar days)** | Activity duration (numeric; decimals allowed) |
| **Resource Demand** | Resource list as "ResourceName[quantity1];ResourceName2[quantity2];..." (e.g., "Handlanger[2.00];Betoneerder[0.5]"). Multiple resources per activity are supported. Resources without explicit quantities default to "1". |

**Green Fill Detection:** Activities are identified by green cell fill color in the **ID** column. Only rows with matching fills are included in the RCP. Non-green rows (e.g., headers, subtotals) are skipped.

#### DSLIB Workbook

The DSLIB workbook must have a "DSLIB" sheet containing a header row (row 3) with at least these columns:

| Column | Description |
|--------|-------------|
| **Code** | Project code (e.g., "C2011-01") |
| **Project name** | Project name for matching |
| **# activities** | Expected activity count (validated against green rows in the project workbook) |
| **Renewable** | Number of renewable resources |
| **Consumable** | Number of consumable resources, or "-" if none |

### Output Format

The RCP file follows the standardized format:

```
<blank line>
<# activities> <# resources>
<capacity_1> <capacity_2> ... <capacity_N>
<blank line>
<duration> <resource_demand_1> ... <resource_demand_N> <# successors> <successor_1> <successor_2> ...
<duration> <resource_demand_1> ... <resource_demand_N> <# successors> <successor_1> <successor_2> ...
...
0 0 0 ... 0 0  <# terminator>
<blank line>
```

**Fields:**
- **# activities**: Total count of green rows from the project workbook.
- **# resources**: Unique resources found across all activities.
- **Capacities**: One per-resource value (derived as the max demand for that resource across all activities).
- **Duration**: Baseline duration of the activity (decimals preserved as-is).
- **Resource demands**: One numeric value per resource (quantity used; 0 if unused).
- **Successors**: Count followed by successor activity indices (1-based, within 1..# activities).
- **Terminator**: A row of zeros indicating end of file.

### Behavior

1. **Resource Ordering**: Resources are ordered by their first appearance in the project workbook's Baseline Schedule sheet.
2. **Activity Numbering**: Activities are numbered 1..N in the order they appear (after green rows).
3. **Capacities**: Per-resource capacity is set to the maximum demand observed across all activities (no external capacity data is required).
4. **Successor Validation**: Successors are matched by original activity ID; unmatched IDs are skipped with a warning.
5. **DSLIB Matching**: The script auto-detects the matching DSLIB row by project code or name unless overridden with `--project-code`, `--project-name`, or `--dslib-row`.

### Validation

- The script reports the activity count and resource count upon success.
- If the activity count in the generated RCP does not match DSLIB's "# activities", a warning is printed but processing continues.
- Unmatched successor IDs generate warnings but do not halt execution.

### Warnings

Common warnings and their meanings:

| Warning | Cause | Action |
|---------|-------|--------|
| "Could not find header row containing..." | Baseline Schedule sheet has unexpected headers | Use `--baseline-sheet` to specify the correct sheet name |
| "No activity rows found" | No rows with the green fill color detected | Check that activities in the project workbook are visually highlighted in green |
| "Successor ID X not found in activity list" | A successor ID references a non-existent activity | Verify successor relationships in the project workbook |
| "activity count from DSLIB does not match green rows" | Mismatch between DSLIB and Baseline Schedule | Verify both sources; update as needed |

### Example Workflow

```bash
# For the C2011 Nursing Home project:
python build_rcp.py "C2011-01 Nursing Home Noordhinder.xlsx" \
    --dslib-path "DSLIB_Analysis_Scheet.xlsx" \
    --baseline-sheet "Baseline Schedule" \
    --output "nursing_home.rcp"

# Output:
# DSLIB # activities: 153
# DSLIB total resources (renewable + consumable): 12
# Wrote nursing_home.rcp (153 activities, 12 resources)

# For a different project (e.g., "EV4"):
python build_rcp.py "EV4.xlsx" --output "ev4.rcp"
```

### Troubleshooting

**Script fails with "Could not find header row"**
- Check that the specified baseline sheet contains the expected column headers.
- Use `--baseline-sheet` to override the sheet name if it differs from "Baseline Schedule".

**Script fails with "No activity rows found"**
- Ensure that activity rows in the project workbook are highlighted with green fill color.
- Verify the green color is exactly in column A (ID column).

**DSLIB row matching fails**
- Use `--project-code` or `--dslib-row` to explicitly specify the matching row.
- Check that the DSLIB sheet name is "DSLIB" or update `DEFAULT_DSLIB_SHEET` in the script.

**Successor IDs do not match**
- Verify that activity IDs in the Successors column use the same format as the ID column.
- Check that all referenced successor IDs appear as green rows in the Baseline Schedule.

### Extensibility

To adapt the script for different project workbook formats:

1. **Change the Baseline Schedule sheet name**: Use `--baseline-sheet` or update `DEFAULT_BASELINE_SHEET`.
2. **Change the resource parsing format**: Modify the `parse_resources()` function to handle different delimiters or formats.
3. **Change the fill color detection**: Modify the `detect_activity_fill()` and fill detection logic to match a different color.
4. **Override DSLIB matching**: Use `--project-code`, `--project-name`, or `--dslib-row` options.

### Notes

- Durations are preserved exactly as they appear in the project workbook (including decimals).
- Resource quantities are summed if the same resource appears multiple times for a single activity.
- The script uses **decimal arithmetic** to avoid floating-point precision issues when computing capacities.
- The output RCP file uses ASCII encoding; ensure all resource names and activity IDs are ASCII-compatible.
