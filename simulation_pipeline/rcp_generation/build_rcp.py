"""Build an RCP file from a project workbook and the DSLIB reference."""

from __future__ import annotations

import argparse
import re
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from openpyxl import load_workbook


DEFAULT_DSLIB_SHEET = "DSLIB"
DEFAULT_BASELINE_SHEET = "Baseline Schedule"


def decimal_to_str(value: Decimal) -> str:
    text = format(value, "f")
    text = text.rstrip("0").rstrip(".")
    return text or "0"


def format_num(value: object) -> str:
    if value is None:
        return "0"
    if isinstance(value, Decimal):
        return decimal_to_str(value)
    try:
        num = Decimal(str(value))
    except InvalidOperation:
        return str(value)
    return decimal_to_str(num)


def parse_decimal(text: str, default: Decimal = Decimal("1")) -> Decimal:
    match = re.search(r"[-+]?[0-9]*[.,]?[0-9]+", text)
    if not match:
        return default
    return Decimal(match.group(0).replace(",", "."))


def load_header_map(ws, header_row: int) -> Dict[str, int]:
    header_map: Dict[str, int] = {}
    for col in range(1, ws.max_column + 1):
        value = ws.cell(row=header_row, column=col).value
        if isinstance(value, str) and value.strip():
            header_map[value.strip()] = col
    return header_map


def find_header_row(ws, required: Iterable[str], search_rows: int = 10) -> int:
    required_set = {name.strip() for name in required}
    for row in range(1, search_rows + 1):
        row_values = {
            ws.cell(row=row, column=col).value
            for col in range(1, ws.max_column + 1)
        }
        row_names = {value.strip() for value in row_values if isinstance(value, str)}
        if required_set.issubset(row_names):
            return row
    raise ValueError(f"Could not find header row containing: {sorted(required_set)}")


def detect_activity_fill(ws, id_col: int, start_row: int) -> Tuple[str, str, str]:
    counter = Counter()
    for row in range(start_row, ws.max_row + 1):
        cell = ws.cell(row=row, column=id_col)
        fill = cell.fill
        key = (fill.patternType, fill.fgColor.type, fill.fgColor.value)
        counter[key] += 1
    if not counter:
        raise ValueError("No fills found when detecting activity rows.")
    return counter.most_common(1)[0][0]


def parse_resources(text: Optional[str]) -> List[Tuple[str, Decimal]]:
    if not text or not isinstance(text, str):
        return []
    parts = [part.strip() for part in text.split(";") if part.strip()]
    results: List[Tuple[str, Decimal]] = []
    for part in parts:
        match = re.match(r"^(.*?)\s*\[(.*)\]$", part)
        if match:
            name = match.group(1).strip()
            quantity = parse_decimal(match.group(2), default=Decimal("1"))
        else:
            name = part.strip()
            quantity = Decimal("1")
        if name:
            results.append((name, quantity))
    return results


def parse_successors(value: object) -> List[int]:
    if value is None:
        return []
    text = str(value)
    return [int(match) for match in re.findall(r"\d+", text)]


def find_dslib_row(
    ws,
    header_map: Dict[str, int],
    file_stem: str,
    project_code: Optional[str],
    project_name: Optional[str],
    dslib_row: Optional[int],
) -> int:
    if dslib_row:
        return dslib_row

    code_col = header_map.get("Code")
    name_col = header_map.get("Project name")

    if project_code and code_col:
        for row in range(4, ws.max_row + 1):
            if ws.cell(row=row, column=code_col).value == project_code:
                return row

    if project_name and name_col:
        for row in range(4, ws.max_row + 1):
            if ws.cell(row=row, column=name_col).value == project_name:
                return row

    if not code_col and not name_col:
        raise ValueError("DSLIB sheet does not include Code or Project name columns.")

    stem_lower = file_stem.lower()
    best_row = None
    best_score = 0
    for row in range(4, ws.max_row + 1):
        score = 0
        code_val = ws.cell(row=row, column=code_col).value if code_col else None
        name_val = ws.cell(row=row, column=name_col).value if name_col else None
        if isinstance(code_val, str) and code_val.lower() in stem_lower:
            score += 2
        if isinstance(name_val, str) and name_val.lower() in stem_lower:
            score += 1
        if score > best_score:
            best_score = score
            best_row = row

    if best_row:
        return best_row

    raise ValueError(
        "Could not match a DSLIB row. Provide --project-code, --project-name, "
        "or --dslib-row."
    )


def build_rcp(project_path: Path, output_path: Path, baseline_sheet: str) -> Tuple[int, int]:
    project_wb = load_workbook(project_path, data_only=True)
    baseline_ws = project_wb[baseline_sheet]

    baseline_header_row = find_header_row(
        baseline_ws, ["ID", "Successors", "Resource Demand", "Baseline duration (in calendar days)"]
    )
    baseline_header_map = load_header_map(baseline_ws, baseline_header_row)

    id_col = baseline_header_map["ID"]
    resource_col = baseline_header_map["Resource Demand"]
    successors_col = baseline_header_map["Successors"]
    duration_col = baseline_header_map["Baseline duration (in calendar days)"]

    activity_fill = detect_activity_fill(baseline_ws, id_col, baseline_header_row + 1)

    activities = []
    resource_order: List[str] = []
    resource_index: Dict[str, int] = {}

    for row in range(baseline_header_row + 1, baseline_ws.max_row + 1):
        id_cell = baseline_ws.cell(row=row, column=id_col)
        fill = id_cell.fill
        fill_key = (fill.patternType, fill.fgColor.type, fill.fgColor.value)
        if fill_key != activity_fill:
            continue

        original_id = id_cell.value
        duration_value = baseline_ws.cell(row=row, column=duration_col).value
        resources_text = baseline_ws.cell(row=row, column=resource_col).value
        successors_value = baseline_ws.cell(row=row, column=successors_col).value

        resource_demands: Dict[str, Decimal] = {}
        for name, quantity in parse_resources(resources_text):
            if name not in resource_index:
                resource_index[name] = len(resource_order)
                resource_order.append(name)
            resource_demands[name] = resource_demands.get(name, Decimal("0")) + quantity

        activities.append(
            {
                "original_id": original_id,
                "duration": duration_value,
                "resources": resource_demands,
                "successors": parse_successors(successors_value),
            }
        )

    if not activities:
        raise ValueError("No activity rows found. Check the green fill detection.")

    # If no resources found, create 4 default resources with max 10
    if not resource_order:
        default_resources = ["Resource_1", "Resource_2", "Resource_3", "Resource_4"]
        for resource_name in default_resources:
            resource_index[resource_name] = len(resource_order)
            resource_order.append(resource_name)
        # Add these resources to each activity with usage of 10
        for activity in activities:
            for resource_name in default_resources:
                activity["resources"][resource_name] = Decimal("10")

    id_map = {activity["original_id"]: idx + 1 for idx, activity in enumerate(activities)}

    resource_count = len(resource_order)
    demands_matrix: List[List[Decimal]] = []
    successors_matrix: List[List[int]] = []

    warnings: List[str] = []
    for activity in activities:
        row_demands = [Decimal("0") for _ in range(resource_count)]
        for name, quantity in activity["resources"].items():
            row_demands[resource_index[name]] = quantity
        demands_matrix.append(row_demands)

        mapped_successors = []
        for succ_id in activity["successors"]:
            if succ_id in id_map:
                mapped_successors.append(id_map[succ_id])
            else:
                warnings.append(
                    f"Successor ID {succ_id} not found in activity list; skipped."
                )
        successors_matrix.append(mapped_successors)

    capacities = [max(col) for col in zip(*demands_matrix)]

    lines: List[str] = []
    lines.append("")
    lines.append(f"{len(activities)} {resource_count}")
    lines.append("  " + "  ".join(format_num(value) for value in capacities))
    lines.append("")

    for activity, demands, successors in zip(activities, demands_matrix, successors_matrix):
        parts = [format_num(activity["duration"])]
        parts.extend(format_num(value) for value in demands)
        parts.append(str(len(successors)))
        parts.extend(str(value) for value in successors)
        lines.append("  " + "  ".join(parts))

    terminator = ["0"] + ["0"] * resource_count + ["0"]
    lines.append("  " + "  ".join(terminator))
    lines.append("")

    output_path.write_text("\n".join(lines), encoding="ascii")

    if warnings:
        warning_text = "\n".join(warnings)
        print("Warnings:\n" + warning_text)

    return len(activities), resource_count


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an RCP file from a project workbook.")
    parser.add_argument(
        "project_path",
        help="Path to the project workbook (e.g., C2011-01 Nursing Home Noordhinder.xlsx)",
    )
    parser.add_argument(
        "--dslib-path",
        default="DSLIB_Analysis_Scheet.xlsx",
        help="Path to the DSLIB analysis workbook.",
    )
    parser.add_argument(
        "--baseline-sheet",
        default=DEFAULT_BASELINE_SHEET,
        help="Sheet name containing the baseline schedule.",
    )
    parser.add_argument(
        "--output",
        default="nursing_home.rcp",
        help="Output RCP filename.",
    )
    parser.add_argument("--project-code", help="Project code to match in DSLIB.")
    parser.add_argument("--project-name", help="Project name to match in DSLIB.")
    parser.add_argument("--dslib-row", type=int, help="Explicit DSLIB row number.")
    args = parser.parse_args()

    project_path = Path(args.project_path)
    dslib_path = Path(args.dslib_path)
    output_path = Path(args.output)

    dslib_wb = load_workbook(dslib_path, data_only=True)
    dslib_ws = dslib_wb[DEFAULT_DSLIB_SHEET]
    dslib_header_row = find_header_row(dslib_ws, ["Code", "Project name", "# activities"])
    dslib_header_map = load_header_map(dslib_ws, dslib_header_row)

    dslib_row = find_dslib_row(
        dslib_ws,
        dslib_header_map,
        project_path.stem,
        args.project_code,
        args.project_name,
        args.dslib_row,
    )

    activities_col = dslib_header_map.get("# activities")
    renewable_col = dslib_header_map.get("Renewable")
    consumable_col = dslib_header_map.get("Consumable")

    dslib_activities = (
        dslib_ws.cell(row=dslib_row, column=activities_col).value
        if activities_col
        else None
    )
    renewable = (
        dslib_ws.cell(row=dslib_row, column=renewable_col).value
        if renewable_col
        else None
    )
    consumable = (
        dslib_ws.cell(row=dslib_row, column=consumable_col).value
        if consumable_col
        else None
    )

    if dslib_activities is not None:
        print(f"DSLIB # activities: {dslib_activities}")
    if renewable is not None or consumable is not None:
        total_resources = Decimal("0")
        for value in (renewable, consumable):
            if value is None or value == "-":
                continue
            try:
                total_resources += Decimal(str(value))
            except InvalidOperation:
                continue
        print(
            "DSLIB total resources (renewable + consumable): "
            f"{format_num(total_resources)}"
        )

    activity_count, resource_count = build_rcp(
        project_path, output_path, args.baseline_sheet
    )
    if dslib_activities is not None and activity_count != int(dslib_activities):
        print(
            "Warning: activity count from DSLIB does not match green rows "
            f"({dslib_activities} vs {activity_count})."
        )
    print(f"Wrote {output_path} ({activity_count} activities, {resource_count} resources)")


if __name__ == "__main__":
    main()
