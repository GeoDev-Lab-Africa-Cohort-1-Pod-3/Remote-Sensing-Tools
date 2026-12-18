# Code Tracker: tools.py and pipeline.py

**Project:** Automated Remote Sensing Image Preprocessing & Analysis (GeoDev Lab Africa, Cohort 1, Pod 3)  
**Project manager:** Francis Otia  
**Tracker starts:** Wed 16 Dec 2026  
**Code freeze:** Tue 22 Dec 2026, end of day (WAT)

Priority right now: get `tools.py` and `pipeline.py` written. The README comes after the code.

## How to use this tracker

1. Find your own section below (your name is the heading).
2. Open `tools.py` or `pipeline.py` and search for your Task ID (for example `T18`). The docstring and the numbered comments say what to build. Replace the `NotImplementedError` line with working code.
3. When you start a task, change its Status to `in-progress`. When it is finished and pushed to GitHub, change it to `done`.
4. Edit **only the Status cell of your own rows**. Pull the latest changes before you edit and push straight after, or use the pencil icon on GitHub to edit this file in the browser.
5. Stuck or running late? Tell Francis in the group chat the same day. Do not change someone else's row.

**Status values** (type them exactly): `not-started` (default), `in-progress`, `done`

Deadlines are end of day (WAT). Do your tasks in date order. Some functions need an earlier one, so the dates are set to match.

## Key dates

| Date | What happens |
|---|---|
| Wed 16 Dec | Tracker starts. Tasks are assigned. |
| Thu 17 to Mon 21 Dec | Write your functions (see your deadlines) |
| Tue 22 Dec | **Code freeze.** Every function is built and pushed. `main()` is finished. |
| Wed 23 to Thu 24 Dec | Run the full pipeline, test, fix bugs |
| Thu 24 to Fri 25 Dec | README and slides |
| Sat 26 Dec | Final meeting: confirm the work is ready for submission |
| Wed 30 Dec | Presentation |

## Assignments at a glance

| Member | Tasks | Time (min) | First due | Last due |
|---|---|---|---|---|
| Francis Otia | T59, T43, T60 | 150 | Mon 21 Dec | Tue 22 Dec |
| Abdulkareem Balikis | T08, T10, T11, T13 | 150 | Thu 17 Dec | Sun 20 Dec |
| Jeremiah Salem | T09, T12, T14, T15 | 150 | Thu 17 Dec | Sun 20 Dec |
| Daniela Sunday | T16, T17, T23, T24, T25 | 150 | Fri 18 Dec | Sat 19 Dec |
| Oyinloye Florence Olufemi | T19, T20, T21, T22 | 150 | Fri 18 Dec | Sun 20 Dec |
| Yakubu Enoch | T26, T29, T30, T27, T28, T31 | 150 | Sat 19 Dec | Mon 21 Dec |
| Oloruntoba Christopher Eyitayo | T34, T32, T33, T35, T58 | 165 | Fri 18 Dec | Mon 21 Dec |
| Toluwalase Odunjo | T44, T40, T41, T42, T47 | 165 | Fri 18 Dec | Mon 21 Dec |
| Ganiyu Kowiy | T48, T53, T52 | 150 | Sun 20 Dec | Tue 22 Dec |
| Taiwo Ade-Onojobi | T49, T50, T51 | 150 | Sun 20 Dec | Mon 21 Dec |
| Onyekere Olachi Precious | T57, T55, T56 | 150 | Mon 21 Dec | Tue 22 Dec |
| Olarinre Olanike | T37, T38, T39, T36 | 150 | Fri 18 Dec | Mon 21 Dec |

## 1. Francis Otia (Project manager)

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T43 | `process_one_sensor()`: Steps 2 to 6 for one sensor | pipeline.py | 60 | Mon 21 Dec | Francis Otia | not-started |
| T60 | Agree and set THRESHOLDS (key variable) | pipeline.py | 30 | Mon 21 Dec | Francis Otia | not-started |
| T59 | `main()`: Run the nine steps in order | pipeline.py | 60 | Tue 22 Dec | Francis Otia | not-started |

## 2. Abdulkareem Balikis

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T08 | Fill BAND_MAPS for Landsat 8/9 (key variable) | tools.py | 30 | Thu 17 Dec | Abdulkareem Balikis | not-started |
| T10 | `detect_sensor()`: Tell Landsat from Sentinel-2 | tools.py | 45 | Fri 18 Dec | Abdulkareem Balikis | not-started |
| T11 | `get_acquisition_year()`: Read the acquisition year of an image | tools.py | 45 | Sat 19 Dec | Abdulkareem Balikis | not-started |
| T13 | `list_available_years()`: Work out which years can be processed for each sensor | tools.py | 30 | Sun 20 Dec | Abdulkareem Balikis | not-started |

## 3. Jeremiah Salem

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T09 | Fill BAND_MAPS for Sentinel-2 (key variable) | tools.py | 30 | Thu 17 Dec | Jeremiah Salem | not-started |
| T12 | `find_image_files()`: List the images or scenes inside one sensor folder | tools.py | 30 | Fri 18 Dec | Jeremiah Salem | not-started |
| T14 | `get_band_file()`: Find the file for one band of one scene | tools.py | 45 | Sat 19 Dec | Jeremiah Salem | not-started |
| T15 | `verify_bands()`: Check the required bands exist before processing starts | tools.py | 45 | Sun 20 Dec | Jeremiah Salem | not-started |

## 4. Daniela Sunday

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T16 | `read_raster()`: Read a raster band into an array | tools.py | 45 | Fri 18 Dec | Daniela Sunday | not-started |
| T17 | `write_raster()`: Save an array as a GeoTIFF | tools.py | 45 | Fri 18 Dec | Daniela Sunday | not-started |
| T23 | `normalized_difference()`: Shared helper: (a - b) / (a + b) for any normalized index | tools.py | 20 | Fri 18 Dec | Daniela Sunday | not-started |
| T24 | `calc_ndvi()`: Normalized Difference Vegetation Index | tools.py | 20 | Sat 19 Dec | Daniela Sunday | not-started |
| T25 | `calc_ndwi()`: Normalized Difference Water Index | tools.py | 20 | Sat 19 Dec | Daniela Sunday | not-started |

## 5. Oyinloye Florence Olufemi

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T19 | `load_study_area()`: Load the study area boundary | tools.py | 30 | Fri 18 Dec | Oyinloye Florence Olufemi | not-started |
| T20 | `get_target_crs()`: Choose the projected CRS used for all processing | tools.py | 30 | Sat 19 Dec | Oyinloye Florence Olufemi | not-started |
| T21 | `reproject_raster()`: Move a raster to the target projected CRS | tools.py | 45 | Sun 20 Dec | Oyinloye Florence Olufemi | not-started |
| T22 | `clip_raster()`: Trim a raster to the study area boundary | tools.py | 45 | Sun 20 Dec | Oyinloye Florence Olufemi | not-started |

## 6. Yakubu Enoch

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T26 | `calc_mndwi()`: Modified Normalized Difference Water Index | tools.py | 20 | Sat 19 Dec | Yakubu Enoch | in-progress |
| T29 | `calc_ndbi()`: Normalized Difference Built-up Index | tools.py | 20 | Sat 19 Dec | Yakubu Enoch | in-progress |
| T30 | `calc_nbr()`: Normalized Burn Ratio | tools.py | 20 | Sat 19 Dec | Yakubu Enoch | in-progress |
| T27 | `calc_evi()`: Enhanced Vegetation Index | tools.py | 30 | Sun 20 Dec | Yakubu Enoch | in-progress |
| T28 | `calc_savi()`: Soil Adjusted Vegetation Index | tools.py | 30 | Sun 20 Dec | Yakubu Enoch | in-progress |
| T31 | `run_index()`: Pick and run the right index function | tools.py | 30 | Mon 21 Dec | Yakubu Enoch | in-progress |

## 7. Oloruntoba Christopher Eyitayo

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T34 | `setup_logging()`: Start the log file for this run | tools.py | 30 | Fri 18 Dec | Oloruntoba Christopher Eyitayo | not-started |
| T32 | `make_output_folder()`: Create the output folder for one result | tools.py | 30 | Sat 19 Dec | Oloruntoba Christopher Eyitayo | not-started |
| T33 | `save_index_raster()`: Name and save the final index file | tools.py | 30 | Sun 20 Dec | Oloruntoba Christopher Eyitayo | not-started |
| T35 | `build_processing_report()`: Write the processing report for a run | tools.py | 45 | Mon 21 Dec | Oloruntoba Christopher Eyitayo | not-started |
| T58 | `write_reports()`: Step 9: write the final reports | pipeline.py | 30 | Mon 21 Dec | Oloruntoba Christopher Eyitayo | not-started |

## 8. Toluwalase Odunjo

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T44 | Set VALID_RANGES, MAX_NODATA_PERCENT, MAX_OUT_OF_RANGE_PERCENT (key variables) | tools.py | 30 | Fri 18 Dec | Toluwalase Odunjo | not-started |
| T40 | `check_crs_and_extent()`: Check CRS and extent match the study area | tools.py | 30 | Sat 19 Dec | Toluwalase Odunjo | not-started |
| T41 | `check_nodata_and_nan()`: Check the share of nodata, NaN and inf cells | tools.py | 30 | Sat 19 Dec | Toluwalase Odunjo | not-started |
| T42 | `check_value_range()`: Check index values fall in the expected range | tools.py | 30 | Sun 20 Dec | Toluwalase Odunjo | not-started |
| T47 | `run_quality_checks()`: Run all checks and return one pass/fail result | tools.py | 45 | Mon 21 Dec | Toluwalase Odunjo | not-started |

## 9. Ganiyu Kowiy

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T48 | `write_check_report()`: Save the quality check report | tools.py | 45 | Sun 20 Dec | Ganiyu Kowiy | not-started |
| T53 | `ask_adjustment()`: Ask the user what to adjust after a failed check | pipeline.py | 45 | Sun 20 Dec | Ganiyu Kowiy | not-started |
| T52 | `run_checks_gate()`: Step 7: quality check gate with adjust and rerun | pipeline.py | 60 | Tue 22 Dec | Ganiyu Kowiy | not-started |

## 10. Taiwo Ade-Onojobi

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T49 | `align_rasters()`: Put the Landsat and Sentinel-2 results on the same grid | tools.py | 60 | Sun 20 Dec | Taiwo Ade-Onojobi | not-started |
| T50 | `compare_stats()`: Measure how much the two results agree | tools.py | 45 | Sun 20 Dec | Taiwo Ade-Onojobi | not-started |
| T51 | `threshold_match()`: Match the comparison numbers against the thresholds | tools.py | 45 | Mon 21 Dec | Taiwo Ade-Onojobi | not-started |

## 11. Onyekere Olachi Precious

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T55 | `write_comparison_report()`: Save the Landsat vs Sentinel-2 comparison report | tools.py | 45 | Mon 21 Dec | Onyekere Olachi Precious | not-started |
| T57 | `export_outputs()`: Step 8: export outputs only after everything passed | pipeline.py | 45 | Mon 21 Dec | Onyekere Olachi Precious | not-started |
| T56 | `run_comparison()`: Step 7: Landsat vs Sentinel-2 comparison against thresholds | pipeline.py | 60 | Tue 22 Dec | Onyekere Olachi Precious | not-started |

## 12. Olarinre Olanike

| Task ID | Task | File | Time (min) | Due | Assigned to | Status |
|---|---|---|---|---|---|---|
| T37 | `choose_year()`: Ask which year to process | pipeline.py | 30 | Fri 18 Dec | Olarinre Olanike | not-started |
| T38 | `choose_analysis()`: Step 3: terminal menu to pick the analysis | pipeline.py | 45 | Fri 18 Dec | Olarinre Olanike | not-started |
| T39 | `choose_sensor_mode()`: Ask which sensors to run | pipeline.py | 30 | Sat 19 Dec | Olarinre Olanike | not-started |
| T36 | `organize_inputs()`: Step 1: scan input/ and show what was found | pipeline.py | 45 | Mon 21 Dec | Olarinre Olanike | not-started |

## After the code (assigned on Wed 23 Dec)

Once the code freeze is done, the whole team moves to testing and the README. Francis assigns these on Wed 23 Dec, and each person then edits their own row like above.

| Task ID | Task | Due | Assigned to | Status |
|---|---|---|---|---|
| T63 | Run the full pipeline on Landsat only for one year | Wed 23 Dec | to be assigned | not-started |
| T64 | Run the full pipeline on Sentinel-2 only for one year | Wed 23 Dec | to be assigned | not-started |
| T65 | Run both sensors with the comparison. Confirm the Compare folder and reports appear | Wed 23 Dec | to be assigned | not-started |
| T66 | Force a failed check (for example a wrong CRS). Confirm the report, the adjust-and-rerun step and the export block | Wed 23 Dec | to be assigned | not-started |
| T71 | Fix the top problems found during testing | Thu 24 Dec | to be assigned | not-started |
| T46 | README: fill the usage section with what the tool really asks and prints | Thu 24 Dec | to be assigned | not-started |
| T54 | README: how the quality checks work | Thu 24 Dec | to be assigned | not-started |
| T62 | README: Landsat vs Sentinel-2 comparison and thresholds | Thu 24 Dec | to be assigned | not-started |
| T67 | Check every docstring and comment still matches the finished code (split tools.py and pipeline.py between members) | Thu 24 Dec | to be assigned | not-started |
| T69 | Open the NDVI, NDWI and MNDWI outputs in ArcGIS or QGIS and confirm they look right | Thu 24 Dec | to be assigned | not-started |
| T70 | Open the EVI, SAVI, NDBI and NBR outputs in ArcGIS or QGIS and confirm they look right | Thu 24 Dec | to be assigned | not-started |
| T72 | README: add sample output screenshots | Fri 25 Dec | to be assigned | not-started |
| T68 | Update the proposal slides to match the finished tool (start from the v3 deck) | Fri 25 Dec | to be assigned | not-started |
| T74 | Proofread the final README | Fri 25 Dec | to be assigned | not-started |
