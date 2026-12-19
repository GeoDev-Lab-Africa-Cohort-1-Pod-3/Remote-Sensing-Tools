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

    Task: T36 (day 7, due 19 Dec)
    Inputs: none (uses INPUT_DIR).
    Returns: dict with study_area, available_years and image lists.
    """

    print("\n" + "=" * 50)
    print("          ORGANISING INPUT DATA")
    print("=" * 50)

    # 1. Check that the three input folders exist.
    required_folders = {
        "Landsat": LANDSAT_DIR,
        "Sentinel-2": SENTINEL_DIR,
        "Study area": STUDY_AREA_DIR,
    }

    for name, folder in required_folders.items():
        if not folder.is_dir():
            raise FileNotFoundError(
                f"{name} folder not found: {folder}"
            )

    print("\nAll three input folders were found.")

    # 2. Load the study area boundary.
    study_area = tools.load_study_area(STUDY_AREA_DIR)

    print("Study area boundary loaded successfully.")

    # 3. Find satellite image files.
    image_extensions = {".tif", ".tiff", ".jp2", ".img"}

    landsat_images = sorted(
        file for file in LANDSAT_DIR.rglob("*")
        if file.is_file() and file.suffix.lower() in image_extensions
    )

    sentinel2_images = sorted(
        file for file in SENTINEL_DIR.rglob("*")
        if file.is_file() and file.suffix.lower() in image_extensions
    )

    if not landsat_images and not sentinel2_images:
        raise FileNotFoundError(
            "No Landsat or Sentinel-2 image files were found."
        )

    # 4. Get available years from the T13 function.
    try:
        available_years = tools.list_available_years(INPUT_DIR)
    except NotImplementedError as error:
        raise RuntimeError(
            "T36 found the input folders and satellite images, "
            "but T13 (list_available_years) is not implemented yet."
        ) from error

    if not any(available_years.values()):
        raise ValueError(
            "No satellite acquisition years are available."
        )

    print("\nINPUT SUMMARY")
    print("-" * 40)
    print(f"Landsat images: {len(landsat_images)}")
    print(f"Sentinel-2 images: {len(sentinel2_images)}")
    print(f"Available years: {available_years}")

    print("\nInput organisation completed.")

    return {
        "study_area": study_area,
        "available_years": available_years,
        "landsat_images": landsat_images,
        "sentinel2_images": sentinel2_images,
    }





from datetime import date


def choose_year(available_years):
    """Ask which year to process.

    Task: T37
    Inputs: available_years dictionary from organize_inputs().
    Returns: int.
    """

    start_year = 1999
    current_year = date.today().year

    # Combine years available from both satellite sensors.
    all_years = sorted(set(
        available_years.get("landsat", [])
        + available_years.get("sentinel2", [])
    ))

    if not all_years:
        raise ValueError("No satellite images are available for processing.")

    print("\n" + "=" * 50)
    print("             AVAILABLE YEARS")
    print("=" * 50)

    print(f"Selectable year range: {start_year} to {current_year}")

    for number, year in enumerate(all_years, start=1):
        print(f"{number}. {year}")

    while True:
        choice = input("\nEnter the year you want to process: ").strip()

        try:
            selected_year = int(choice)
        except ValueError:
            print("Invalid input. Please enter a year using numbers.")
            continue

        if not start_year <= selected_year <= current_year:
            print(f"Enter a year between {start_year} and {current_year}.")
            continue

        if selected_year not in all_years:
            print("No satellite images were detected for that year.")
            continue

        print(f"\nYou selected {selected_year}.")
        return selected_year





def choose_analysis():
    """Allow the user to select a spectral index for analysis.

    Task: T38
    Returns: str (selected analysis name).
    """

    print("\n" + "=" * 50)
    print("       SELECT SATELLITE ANALYSIS")
    print("=" * 50)

    descriptions = {
        "ndvi": "Normalized Difference Vegetation Index - vegetation health",
        "ndwi": "Normalized Difference Water Index - water content",
        "mndwi": "Modified Normalized Difference Water Index - open water",
        "evi": "Enhanced Vegetation Index - vegetation greenness",
        "savi": "Soil Adjusted Vegetation Index - vegetation in exposed soil areas",
        "ndbi": "Normalized Difference Built-up Index - built-up areas",
        "nbr": "Normalized Burn Ratio - burned areas and fire severity",
    }

    while True:
        print("\nAvailable analysis options:")

        for number, analysis in enumerate(ANALYSES, start=1):
            print(f"{number}. {analysis.upper()} - {descriptions[analysis]}")

        choice = input(
            "\nEnter the number of your preferred analysis: "
        ).strip()

        if not choice.isdigit():
            print("Invalid input. Please enter a number.")
            continue

        selected_number = int(choice)

        if 1 <= selected_number <= len(ANALYSES):
            selected_analysis = ANALYSES[selected_number - 1]

            print(f"\nYou selected: {selected_analysis.upper()}")
            return selected_analysis

        print(
            f"Invalid selection. Choose a number between 1 and {len(ANALYSES)}."
        )




def choose_sensor_mode(available_years, year):
    """Ask which satellite sensors to process.

    Task: T39
    Inputs: available_years and selected year.
    Returns: list containing the selected sensor(s).
    """

    # Check which sensors have imagery for the selected year.
    landsat_available = year in available_years.get("landsat", [])
    sentinel_available = year in available_years.get("sentinel2", [])

    available_sensors = []

    if landsat_available:
        available_sensors.append("landsat")

    if sentinel_available:
        available_sensors.append("sentinel2")

    if not available_sensors:
        print(f"\nNo satellite imagery is available for {year}.")
        return []

    print("\n" + "=" * 50)
    print(f"       SELECT SATELLITE SENSOR - {year}")
    print("=" * 50)

    print("\nAvailable sensors:")

    for number, sensor in enumerate(available_sensors, start=1):
        print(f"{number}. {sensor.upper()}")

    if len(available_sensors) == 2:
        print("\n3. BOTH SENSORS")
        print("Selecting both will run Landsat and Sentinel-2 processing")
        print("and enable cross-sensor comparison.")

    while True:
        choice = input("\nEnter your choice: ").strip()

        if not choice.isdigit():
            print("Invalid input. Enter a number.")
            continue

        choice = int(choice)

        if 1 <= choice <= len(available_sensors):
            selected = [available_sensors[choice - 1]]
            print(f"\nSelected sensor: {selected}")
            return selected

        if choice == 3 and len(available_sensors) == 2:
            selected = ["landsat", "sentinel2"]
            print("\nBoth sensors selected. Cross-sensor comparison enabled.")
            return selected

        print("Invalid selection. Please choose an available option.")



def process_one_sensor(sensor, year, analysis, study_area, target_crs, settings):
    """Steps 2 to 6 for one sensor.

    Task:    T43 (day 8, due 20 Dec)
    Inputs:  sensor, year, analysis, study area, CRS and any settings from ask_adjustment().
    Returns: result dict with the work file path and run details.
    """
    settings = settings or {}
    target_crs = settings.get("target_crs", target_crs)
    sensor_dir = {"landsat": LANDSAT_DIR, "sentinel2": SENTINEL_DIR}[sensor]

    # 1. Find the scene for the chosen year.
    scenes = [
        path for path in tools.find_image_files(sensor_dir)
        if tools.get_acquisition_year(path, sensor) == year
    ]
    if not scenes:
        raise ValueError(f"No {sensor} image from {year} was found in {sensor_dir}.")
    scene = scenes[0]

    # 2. Confirm the sensor, then check the bands exist.
    if tools.detect_sensor(scene) != sensor:
        raise ValueError(f"{scene.name} does not look like {sensor} data.")

    bands_ok, missing = tools.verify_bands(scene, sensor, analysis)
    if not bands_ok:
        raise ValueError(
            f"{scene.name} is missing bands for {analysis.upper()}: {', '.join(missing)}."
        )

    # 3. Reproject and clip each band into the work folder, then read it.
    work_dir = TEMP_DIR / f"{analysis}_{sensor}_{year}"
    work_dir.mkdir(parents=True, exist_ok=True)

    bands = {}
    for band in tools.INDEX_REQUIRED_BANDS[analysis]:
        source = tools.get_band_file(scene, sensor, band)
        reprojected = tools.reproject_raster(
            source, work_dir / f"{band}_reprojected.tif", target_crs
        )
        clipped = tools.clip_raster(
            reprojected, work_dir / f"{band}_clipped.tif", study_area
        )
        bands[band], profile = tools.read_raster(clipped)

    # 4. Run the index.
    index_array = tools.run_index(analysis, bands)

    # 5. Save the result in the work folder only. Nothing is exported yet.
    work_path = work_dir / f"{analysis}_{sensor}_{year}.tif"
    tools.write_raster(index_array, profile, work_path)

    return {
        "sensor": sensor,
        "year": year,
        "analysis": analysis,
        "scene": scene,
        "target_crs": target_crs,
        "work_path": work_path,
    }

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
    import shutil

    # 1. Start logging.
    logger = tools.setup_logging(LOG_DIR)
    logger.info("Run started.")

    # 2. Organize inputs and ask the user for the year, the analysis and the sensors.
    inputs = organize_inputs()
    study_area = inputs["study_area"]
    year = choose_year(inputs["available_years"])
    analysis = choose_analysis()
    sensors = choose_sensor_mode(inputs["available_years"], year)
    if not sensors:
        print("Nothing to process. Stopping.")
        return

    target_crs = tools.get_target_crs(study_area)

    # 3. Process each chosen sensor, then pass it through the quality gate.
    passed = {}
    try:
        for sensor in sensors:
            result = process_one_sensor(
                sensor, year, analysis, study_area, target_crs, settings=None
            )
            result = run_checks_gate(result, study_area, target_crs)
            if result is None:
                print(f"Stopped: the {sensor} result did not pass its checks.")
                return
            passed[sensor] = result

        # 4. If both sensors ran, compare them.
        comparison = None
        if len(passed) == 2:
            comparison = run_comparison(passed["landsat"], passed["sentinel2"])
            if comparison is None:
                print("Stopped: the Landsat and Sentinel-2 comparison did not pass.")
                return

        # 5. Export only now, then write the reports.
        exported = export_outputs(list(passed.values()), comparison)
        run_info = {
            "year": year,
            "analysis": analysis,
            "sensors": sensors,
            "results": list(passed.values()),
            "comparison": comparison,
            "exported": exported,
        }
        write_reports(run_info)
        logger.info("Run finished.")
        print("\nRun finished.")

    finally:
        # Clean the temporary work folder, even if something failed.
        shutil.rmtree(TEMP_DIR, ignore_errors=True)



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
