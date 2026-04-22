$pairs = @(
    @('Simulator Code Correct Version','simulation_pipeline/current'),
    @('Network Complexity Calculator','simulation_pipeline/complexity'),
    @('Empirical RCP','simulation_pipeline/rcp_generation'),
    @('Unified_App','unified_app'),
    @('Method Difference Calculators','analysis_tools/method_difference'),
    @('Project Network Graphs','data_libraries/project_network_graphs'),
    @('Support Excel Sheets','data_libraries/support_excel_sheets'),
    @('Sim Program (No edits)','archive/legacy_apps/sim_program_no_edits'),
    @('Simulation_Program_export','archive/legacy_apps/simulation_program_export'),
    @('course_files_export V1','archive/legacy_course_exports/course_files_export_v1'),
    @('Python Code','python_code'),
    @('R Scripts','r_scripts'),
    @('Simulation Results copy','simulation_results_copy'),
    @('Simulation Results Copy','simulation_results_copy'),
    @('RCP Files','rcp_files'),
    @('Output/','output/')
)

$files = Get-ChildItem -Recurse -File -Include *.md,*.py,*.R,*.qmd,*.spec,*.txt,*.json | Where-Object {
    $_.FullName -notmatch '\\course_files_export_Original \(DO NOT MODIFY\)\\' -and
    $_.FullName -notmatch '\\archive\\legacy_apps\\sim_program_no_edits\\' -and
    $_.FullName -notmatch '\\unified_app\\sample_outputs\\' -and
    $_.Name -ne 'sim_config.json' -and
    $_.FullName -notmatch '\\.venv\\|\\.vscode\\|\\__pycache__\\|\\build\\|\\dist\\|\\.Rproj\.user\\'
}

$changed = @()
foreach ($f in $files) {
    $c = Get-Content -Raw -LiteralPath $f.FullName
    if ($null -eq $c) { continue }
    $n = $c
    foreach ($p in $pairs) {
        $n = $n.Replace($p[0], $p[1])
    }
    if ($n -ne $c) {
        Set-Content -LiteralPath $f.FullName -Value $n -NoNewline
        $changed += $f.FullName
    }
}

Write-Output ("changed=" + $changed.Count)
$changed | ForEach-Object { Write-Output $_ }
