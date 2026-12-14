"""pipeline.py: controls the workflow.

STRUCTURE ONLY. Nothing here is built yet. Each function below has a name, a
docstring and numbered comments that say what it will do. Build one by finding
its Task ID in the tracker.

The nine steps:
    1 Organize inputs      2 Detect sensor        3 Select analysis
    4 Verify bands         5 Reproject and clip   6 Analyse
    7 Check and compare    8 Export outputs       9 Report

Rules for the pipeline:
    - Work happens in a temporary work folder (TEMP_DIR). Nothing goes to
      output/ until every quality check and the comparison pass.
    - If a check fails: show the report, let the user adjust, rerun.
    - The user chooses the year when running. Folder names carry no year.

Run it with:  uv run pipeline.py
"""

from pathlib import Path

import tools

# ----------------------------------------------------------------------
# KEY VARIABLES
# ----------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
INPUT_DIR = BASE_DIR / "input"
LANDSAT_DIR = INPUT_DIR / tools.LANDSAT_FOLDER
SENTINEL_DIR = INPUT_DIR / tools.SENTINEL_FOLDER
STUDY_AREA_DIR = INPUT_DIR / tools.STUDY_AREA_FOLDER
OUTPUT_DIR = BASE_DIR / "output"
REPORT_DIR = BASE_DIR / "reports"
LOG_DIR = BASE_DIR / "logs"
TEMP_DIR = BASE_DIR / ".work"      # holds results until all checks pass; cleaned at the end

# Analyses shown in the terminal menu (names must match tools.INDEX_FUNCTIONS).
ANALYSES = ["ndvi", "ndwi", "mndwi", "evi", "savi", "ndbi", "nbr"]

# Comparison thresholds between Landsat and Sentinel-2 results.
# None = not agreed yet. The team sets the values (see tracker).
THRESHOLDS = {
    "mean_abs_difference": None,   # at or below
    "rmse": None,                  # at or below
    "correlation_min": None,       # at or above
}

MAX_RERUNS = 3   # how many times a user may adjust and rerun after failed checks

# ----------------------------------------------------------------------
# STEPS OF THE WORKFLOW
# ----------------------------------------------------------------------

def organize_inputs():
    """Step 1: scan input/ and show what was found.

    Task:    T36 (day 7, due 19 Dec)
    Inputs:  none (uses INPUT_DIR).
    Returns: dict with study_area, available_years and image lists.
    """
    # 1. Check the three input folders exist.
    # 2. Load the study area with tools.load_study_area().
    # 3. Call tools.list_available_years().
    # 4. Print a short summary. Stop with a clear message if the study area or images are missing.
    raise NotImplementedError("T36 organize_inputs: not built yet")


def choose_year(available_years):
    """Ask which year to process.

    Task:    T37 (day 7, due 19 Dec)
    Inputs:  available_years from organize_inputs().
    Returns: int.
    """
    # 1. Show the years found.
    # 2. Ask the user to type one.
    # 3. Repeat until the answer is valid.
    raise NotImplementedError("T37 choose_year: not built yet")


def choose_analysis():
    """Step 3: terminal menu to pick the analysis.

    Task:    T38 (day 7, due 19 Dec)
    Inputs:  none (uses ANALYSES).
    Returns: index name, for example "ndvi".
    """
    # 1. Print the numbered list of analyses.
    # 2. Read the user's choice.
    # 3. Repeat until the answer is valid.
    raise NotImplementedError("T38 choose_analysis: not built yet")


def choose_sensor_mode(available_years, year):
    """Ask which sensors to run.

    Task:    T39 (day 7, due 19 Dec)
    Inputs:  available_years and the chosen year.
    Returns: list: ["landsat"], ["sentinel2"] or both.
    """
    # 1. Offer only the sensors that have images for the chosen year.
    # 2. Explain that choosing both runs the comparison.
    # 3. Return the list.
    raise NotImplementedError("T39 choose_sensor_mode: not built yet")


def process_one_sensor(sensor, year, analysis, study_area, target_crs, settings):
    """Steps 2 to 6 for one sensor.

    Task:    T43 (day 8, due 20 Dec)
    Inputs:  sensor, year, analysis, study area, CRS and any settings from ask_adjustment().
    Returns: result dict with the work file path and run details.
    """
    # 1. Find the scene for the chosen year (tools.find_image_files, tools.get_acquisition_year).
    # 2. tools.detect_sensor, then tools.verify_bands. Stop with a clear message if bands are missing.
    # 3. Read the bands, reproject (tools.reproject_raster) and clip (tools.clip_raster) into the TEMP_DIR work folder.
    # 4. Run the index with tools.run_index.
    # 5. Save the result in the work folder only. Nothing is exported yet.
    raise NotImplementedError("T43 process_one_sensor: not built yet")


def run_checks_gate(result, study_area, target_crs):
    """Step 7: quality check gate with adjust and rerun.

    Task:    T52 (day 10, due 22 Dec)
    Inputs:  one result from process_one_sensor().
    Returns: the passing result, or None if the user stops.
    """
    # 1. Call tools.run_quality_checks and tools.write_check_report.
    # 2. If everything passed, return the result.
    # 3. If a check failed, show the report and call ask_adjustment().
    # 4. Rerun process_one_sensor() with the new settings (at most MAX_RERUNS times).
    # 5. Never allow an export while any check is failing.
    raise NotImplementedError("T52 run_checks_gate: not built yet")


def ask_adjustment(failed_checks):
    """Ask the user what to adjust after a failed check.

    Task:    T53 (day 10, due 22 Dec)
    Inputs:  list of failed checks.
    Returns: settings dict for the rerun, or None to stop.
    """
    # 1. Show the failed checks in plain words.
    # 2. Offer the adjustable settings (target CRS, nodata tolerance, a different scene or year).
    # 3. Return the new settings, or None if the user chooses to stop.
    raise NotImplementedError("T53 ask_adjustment: not built yet")


def run_comparison(landsat_result, sentinel_result):
    """Step 7: Landsat vs Sentinel-2 comparison against thresholds.

    Task:    T56 (day 11, due 23 Dec)
    Inputs:  the two passing results.
    Returns: dict with stats, match_result and the report path.
    """
    # 1. Call tools.align_rasters, tools.compare_stats and tools.threshold_match with THRESHOLDS.
    # 2. Call tools.write_comparison_report.
    # 3. If the match fails, show the report and use ask_adjustment() to rerun, like run_checks_gate().
    # 4. Return the comparison result.
    raise NotImplementedError("T56 run_comparison: not built yet")


def export_outputs(results, comparison):
    """Step 8: export outputs only after everything passed.

    Task:    T57 (day 11, due 23 Dec)
    Inputs:  passing results and the comparison (if both sensors ran).
    Returns: list of exported paths.
    """
    # 1. Refuse to run if any result or the comparison has not passed.
    # 2. Call tools.make_output_folder and tools.save_index_raster for each result.
    # 3. Copy the comparison results into the Compare folder.
    # 4. Return the paths.
    raise NotImplementedError("T57 export_outputs: not built yet")


def write_reports(run_info):
    """Step 9: write the final reports.

    Task:    T58 (day 11, due 23 Dec)
    Inputs:  run_info collected through the run.
    Returns: list of report paths.
    """
    # 1. Call tools.build_processing_report.
    # 2. Point to the check report and the comparison report.
    # 3. Print where the reports and the log are.
    raise NotImplementedError("T58 write_reports: not built yet")


# ----------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------

def main():
    """Run the nine steps in order.

    Task:    T59 (day 11, due 23 Dec)
    Inputs:  none.
    Returns: none.
    """
    # 1. tools.setup_logging.
    # 2. organize_inputs, choose_year, choose_analysis, choose_sensor_mode.
    # 3. process_one_sensor then run_checks_gate for each chosen sensor.
    # 4. If both sensors ran, run_comparison.
    # 5. export_outputs, then write_reports. Clean the TEMP_DIR work folder at the end.
    raise NotImplementedError("T59 main: not built yet")



if __name__ == "__main__":
    main()


# ======================================================================
# FUNCTION INDEX: every function that belongs in pipeline.py
# Pick one, find its Task ID in the tracker, and build it.
# ======================================================================
# Task  Function                   What it does
# T36   organize_inputs            Step 1: scan input/ and show what was found
# T37   choose_year                Ask which year to process
# T38   choose_analysis            Step 3: terminal menu to pick the analysis
# T39   choose_sensor_mode         Ask which sensors to run
# T43   process_one_sensor         Steps 2 to 6 for one sensor
# T52   run_checks_gate            Step 7: quality check gate with adjust and rerun
# T53   ask_adjustment             Ask the user what to adjust after a failed check
# T56   run_comparison             Step 7: Landsat vs Sentinel-2 comparison against thresholds
# T57   export_outputs             Step 8: export outputs only after everything passed
# T58   write_reports              Step 9: write the final reports
# T59   main                       Run the nine steps in order
