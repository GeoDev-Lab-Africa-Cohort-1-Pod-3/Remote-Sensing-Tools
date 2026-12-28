# Remote-Sensing-Tools

GeoDev Lab Africa Cohort 1 Pod 3 first team project titled Automated Remote Sensing Preprocessing and Analysis, a python based tool for landsat and sentinel-2 imagery. The tool automates raster reprojection, clipping, spectral index calculations, quality checks, cross-sensor comparison, and GeoTIFF exports, alongside processing reports and logs.

Visit the [Remote-Sensing-Tools](https://geodev-lab-africa-cohort-1-pod-3.github.io/Remote-Sensing-Tools/) website.

---

## Contents

1. [What the tool does](#1-what-the-tool-does)
2. [Clone the repository](#2-clone-the-repository)
3. [Install uv and the packages](#3-install-uv-and-the-packages)
4. [Set up your input folders](#4-set-up-your-input-folders)
5. [Settings you can edit](#5-settings-you-can-edit)
6. [Run the tool](#6-run-the-tool)
7. [What you get](#7-what-you-get)
8. [Quality checks and the sensor comparison](#8-quality-checks-and-the-sensor-comparison)
9. [Troubleshooting](#9-troubleshooting)
   - [Sample outputs](#91-sample-outputs)
10. [Known limits](#10-known-limits)
11. [Project structure](#11-project-structure)
12. [Team](#12-team)

---

## 1. What the tool does

You give it satellite images and a study area boundary. It then works through nine steps:

1. **Organize inputs**: scans the `input/` folders and finds the years you have data for.
2. **Detect sensor**: tells Landsat from Sentinel-2.
3. **Select analysis**: you pick the year, the index and the sensor from a terminal menu.
4. **Verify bands**: checks that the bands the index needs are present.
5. **Prepare the bands**: removes clouds, reprojects and clips to the study area, and mosaics several scenes if one is not enough.
6. **Analyse**: calculates the chosen index.
7. **Check and compare**: runs quality checks and, if you chose both sensors, compares Landsat with Sentinel-2 against thresholds.
8. **Export outputs**: saves the index GeoTIFF, a styled PNG and SVG map, and the clipped bands, but only after every check and the comparison pass.
9. **Report**: writes the processing report and a log.

If a check fails you are told why, you adjust a setting and the tool reruns. Nothing reaches `output/` while a check is failing. Work in progress lives in a temporary `.work/` folder that is deleted when the run ends.

**Indices available:** NDVI, NDWI, MNDWI, EVI, SAVI, NDBI, NBR.

---

## 2. Clone the repository

You need [Git](https://git-scm.com/downloads) (or [GitHub Desktop](https://desktop.github.com/)).

**Command line**

```bash
git clone <repository-url>
cd Remote-Sensing-Tools
```

Replace `<repository-url>` with the address from the green **Code** button on the GitHub page. If your folder has a different name (for example `remote_sensing_tool`), use `cd` with that name.

**GitHub Desktop**

1. Open **File**, then **Clone repository**.
2. Choose the **GitHub.com** tab and pick the repository (or use the **URL** tab and paste the address).
3. Choose where to save it and click **Clone**.
4. Click **Repository**, then **Open in Terminal** (or open the folder in your editor) to continue.

---

## 3. Install uv and the packages

This project uses [uv](https://docs.astral.sh/uv/) to manage Python and the packages.

**Install uv (once per computer)**

```bash
# macOS or Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Close and reopen the terminal, then check it works:

```bash
uv --version
```

**Install the project packages**

From the project folder (the one that contains `pipeline.py`):

```bash
uv sync
```

This reads `pyproject.toml` and installs everything the tool needs (rasterio, geopandas, numpy, shapely, pandas, matplotlib and their dependencies). You only do this once, and again after you pull changes that add packages.

> **Always run the tool with `uv run`.** Running `python pipeline.py` directly may fail with "No module named ..." because the packages live in uv's environment.

*Maintainers only, if the repository has no `pyproject.toml` yet:*

```bash
uv init
uv add rasterio geopandas numpy shapely pandas matplotlib
```

Delete the `main.py` that `uv init` creates, because `pipeline.py` is the entry point. Then commit `pyproject.toml`, `uv.lock` and `.python-version`.

---

## 4. Set up your input folders

Create these three folders inside `input/`. **The names must match exactly, in lowercase** (macOS and Linux treat `Landsat` and `landsat` as different folders).

```
input/
├── landsat/        your Landsat scenes
├── sentinel_2/     your Sentinel-2 scenes
└── study_area/     your study area boundary
```

Folder names carry no year. You choose the year when you run the tool.

### Study area

Put **one** boundary file in `input/study_area/`:

- `.shp` (keep the `.shx`, `.dbf` and `.prj` files next to it), `.gpkg` or `.geojson`
- it must contain at least one polygon
- it must have a coordinate system (CRS) defined

If there is more than one boundary file in the folder, the tool stops and asks you to keep one.

### Landsat

Use **Landsat 8 or 9 Collection 2 Level-2 surface reflectance** scenes (download from [USGS EarthExplorer](https://earthexplorer.usgs.gov/)). Unzip each scene into its own folder inside `input/landsat/`, or place the band files directly in the folder:

```
input/landsat/
└── LC09_L2SP_190055_20250111_20250112_02_T1/
    ├── LC09_L2SP_190055_20250111_20250112_02_T1_SR_B2.TIF
    ├── LC09_L2SP_190055_20250111_20250112_02_T1_SR_B3.TIF
    └── ...
```

### Sentinel-2

Use **Level-2A** scenes (download from the [Copernicus Browser](https://browser.dataspace.copernicus.eu/)). Place each unzipped scene, or its band files, inside `input/sentinel_2/`:

```
input/sentinel_2/
└── S2B_MSIL2A_20250111T100301_N0511_R122_T31NEJ_20250111T123456.SAFE/
    └── ... (the band files, for example T31NEJ_20250111T100301_B04_10m.jp2)
```

### Rules that make the tool find your files

- **Keep the original file and folder names.** The tool reads the acquisition date from the name (Landsat: `_YYYYMMDD_`, Sentinel-2: `_YYYYMMDDTHHMMSS`) and finds each band by its code in the file name.
- Supported image formats: `.tif`, `.tiff`, `.jp2`.
- For the **comparison**, use a Landsat scene and a Sentinel-2 scene of the **same area and the same year**, with dates as close together as possible, and low cloud cover.
- You can add several scenes from the same year (see [combining scenes](#combining-scenes)).

### Cloud mask files

Add these next to the bands of every scene. Without them, the tool warns you and clouds are **not** removed.

| Sensor | File needed | Where to find it |
|---|---|---|
| Sentinel-2 | `..._SCL_20m.jp2` | `GRANULE/.../IMG_DATA/R20m/` |
| Landsat | `..._QA_PIXEL.TIF` | In the downloaded scene folder |

### Combining scenes

The tool removes clouds and shadows, then starts with the scene that has the most clear pixels. If that scene is not enough, others from the **same year** fill the gaps, closest date first. Added scenes are adjusted to match where they overlap. At least 90% of the study area must be covered.

### Windows long paths

Windows may not open paths longer than 260 characters, which `.SAFE` folders can exceed. Use one folder per scene, named like the `.SAFE` folder without `.SAFE`, and copy the needed files straight into it:

```text
input/sentinel_2/
└── S2A_MSIL2A_20251104T095211_N0511_R079_T32PLQ_20251104T131512/
    ├── T32PLQ_20251104T095211_B04_10m.jp2
    ├── T32PLQ_20251104T095211_B08_10m.jp2
    └── T32PLQ_20251104T095211_SCL_20m.jp2
```

MNDWI, NDBI and NBR use 10 m and 20 m Sentinel-2 bands. The 20 m bands are resampled to 10 m with bilinear interpolation, which adds no real detail.

### Bands each index needs

| Index | Bands | Landsat band codes | Sentinel-2 band codes |
|---|---|---|---|
| NDVI | nir, red | SR_B5, SR_B4 | B08, B04 |
| NDWI | green, nir | SR_B3, SR_B5 | B03, B08 |
| MNDWI | green, swir1 | SR_B3, SR_B6 | B03, B11 |
| EVI | nir, red, blue | SR_B5, SR_B4, SR_B2 | B08, B04, B02 |
| SAVI | nir, red | SR_B5, SR_B4 | B08, B04 |
| NDBI | swir1, nir | SR_B6, SR_B5 | B11, B08 |
| NBR | nir, swir2 | SR_B5, SR_B7 | B08, B12 |

---

## 5. Settings you can edit

Open `tools.py` and `pipeline.py` in an editor. The settings sit near the top of each file, under **KEY VARIABLES**.

### In `tools.py`

| Setting | What it does | Suggested value |
|---|---|---|
| `TARGET_CRS` | The projected CRS used for all processing. `None` picks the UTM zone of your study area automatically. To force one, use for example `"EPSG:32631"`. It must be projected (metres). | `None` |
| `VALID_RANGES` | The expected minimum and maximum for each index. Every index needs a range, not `None`. | NDVI, NDWI, MNDWI, NDBI, NBR: `(-1.0, 1.0)`; EVI: `(-1.0, 1.0)`; SAVI: `(-1.5, 1.5)` |
| `MAX_NODATA_PERCENT` | The quality check fails if more than this percentage of cells is nodata, NaN or inf. **Must be a number.** | `20` |
| `MAX_OUT_OF_RANGE_PERCENT` | The quality check fails if more than this percentage of valid cells falls outside the range. **Must be a number.** | `1` |
| `BAND_MAPS` | Band names per sensor. Change only if your files use different band codes. | already filled in |
| `SAVI_L` | The soil adjustment factor for SAVI. | `0.5` |

Example:

```python
VALID_RANGES = {
    "ndvi": (-1.0, 1.0),
    "ndwi": (-1.0, 1.0),
    "mndwi": (-1.0, 1.0),
    "evi": (-1.0, 1.0),
    "savi": (-1.5, 1.5),
    "ndbi": (-1.0, 1.0),
    "nbr": (-1.0, 1.0),
}
MAX_NODATA_PERCENT = 20
MAX_OUT_OF_RANGE_PERCENT = 1
```

### In `pipeline.py`

| Setting | What it does | Current value |
|---|---|---|
| `THRESHOLDS` | The limits for the Landsat vs Sentinel-2 comparison (see [section 8](#8-quality-checks-and-the-sensor-comparison)). | `0.10`, `0.10`, `0.80` |
| `MAX_RERUNS` | How many times you can adjust and rerun after a failed check. | `3` |
| `ANALYSES` | The indices shown in the menu. Names must match the ones in `tools.py`. | all seven |

No other edits are needed to run the tool.

---

## 6. Run the tool

1. Check that your data is in place (section 4) and the settings are numbers, not `None` (section 5).
2. In the terminal, from the project folder:

```bash
uv run pipeline.py
```

3. Answer the prompts:

| Prompt | What to enter |
|---|---|
| Enter the year you want to process | A year listed on screen, for example `2025` |
| Enter the number of your preferred analysis | `1` to `7` (NDVI, NDWI, MNDWI, EVI, SAVI, NDBI, NBR) |
| Select satellite sensor | The Landsat option, the Sentinel-2 option, or **BOTH SENSORS** (this runs the comparison) |

4. Watch the progress. At the end you see the exported file paths and where the reports and log are.

A short run looks like this:

```
==================================================
          ORGANISING INPUT DATA
==================================================
All three input folders were found.
...
Enter the year you want to process: 2025
...
Enter the number of your preferred analysis: 1
...
All quality checks passed for landsat. Report: reports/check_report_....txt
...
Exported:
  output/NDVI Landsat 2025/NDVI_landsat_2025.tif
  output/NDVI Landsat 2025/NDVI_landsat_2025.png
  output/NDVI Landsat 2025/NDVI_landsat_2025.svg
  output/NDVI Landsat 2025/clipped_bands/landsat_2025_nir_clipped.tif
  output/NDVI Landsat 2025/clipped_bands/landsat_2025_red_clipped.tif
```

### If a quality check fails

The tool prints the failed checks and a menu:

1. Change the **target CRS** (for example `32631`)
2. Change the **nodata limit** (the highest percentage of bad cells allowed)
3. Change the **year**
4. **Stop**

After your change it reruns the sensor and checks again. You can do this up to `MAX_RERUNS` times. Nothing is exported until everything passes.

If both sensors are selected and you change the year, both are processed for the new year.

---

## 7. What you get

The tool creates these folders itself. You do not need to make them.

```
output/
├── NDVI Landsat 2025/
│   ├── NDVI_landsat_2025.tif          the index as a GeoTIFF
│   ├── NDVI_landsat_2025.png          styled map with title, legend, scale bar and north arrow
│   ├── NDVI_landsat_2025.svg          the same map as an editable vector file
│   └── clipped_bands/                 the clipped input bands, ready to reuse
│       ├── landsat_2025_nir_clipped.tif
│       └── landsat_2025_red_clipped.tif
├── NDVI Sentinel-2 2025/              same layout, when Sentinel-2 was run
│   ├── NDVI_sentinel2_2025.tif
│   ├── NDVI_sentinel2_2025.png
│   ├── NDVI_sentinel2_2025.svg
│   └── clipped_bands/
└── Compare NDVI 2025/                 only when both sensors were run
    └── comparison_report_<date>_<time>.txt

reports/
├── processing_report_<date>_<time>.csv      what was run and where the outputs are
├── processing_report_<date>_<time>.txt      the same, readable as text
├── check_report_<date>_<time>.txt           PASS or FAIL for every quality check
└── comparison_report_<date>_<time>.txt      Landsat vs Sentinel-2 numbers and limits

logs/
└── run_<date>_<time>.log                    a log of the run
```

Running the same analysis, sensor and year again overwrites the files in that folder. A different year, sensor or analysis creates a new folder.

### The files explained

| File | Use it for |
|---|---|
| `.tif` index | Analysis in ArcGIS Pro or QGIS. It keeps the coordinates and the real values. |
| `.png` map | Reports, slides and quick sharing. It is a finished map with a title, the sensor and year, a legend, a scale bar, a north arrow, your study area outline, the CRS and the scene name. |
| `.svg` map | Editing the same map in Inkscape or Illustrator, or printing at any size without losing sharpness. |
| `clipped_bands/*.tif` | The input bands after reprojecting and clipping to your study area. Use them for your own work, for example a different index or a colour composite. The values are raw (not reflectance) and may be adjusted where scenes were combined (see [Known limits](#10-known-limits)). |

The colours on the map stretch from the 2nd to the 98th percentile of the values, so the pattern is easy to read. Cells with no data are left blank.

## 8. Quality checks and the sensor comparison

### Quality checks

Every result is checked before it can be exported:

| Check | Passes when |
|---|---|
| CRS and extent | The raster is in the target CRS and covers the study area |
| Nodata and NaN | The share of bad cells is below `MAX_NODATA_PERCENT` |
| Value range | The share of cells outside the expected range is below `MAX_OUT_OF_RANGE_PERCENT` |

The result is saved in `reports/check_report_*.txt`.

Cells with reflectance outside 0 to 1 are set to nodata when the bands are read, so they count toward the nodata check.

### Landsat vs Sentinel-2 comparison

If you choose **both sensors**, the tool puts the two results on the same grid, measures how well they agree, and compares the numbers with `THRESHOLDS` in `pipeline.py`:

| Number | Meaning | Passes when |
|---|---|---|
| `mean_abs_difference` | Average size of the difference between the two results | at or below the limit |
| `rmse` | Root mean square error between the two results | at or below the limit |
| `correlation` | How closely the two results move together | at or above `correlation_min` |

The current limits are starting values. After a real run, read the numbers in the comparison report and set limits that suit your data:

```python
THRESHOLDS = {
    "mean_abs_difference": 0.10,   # at or below
    "rmse": 0.10,                  # at or below
    "correlation_min": 0.80,       # at or above
}
```

If a threshold is left as `None`, that number is skipped. If all three are `None`, the comparison cannot pass.

---

## 9. Troubleshooting

| Message or problem | What it means and what to do |
|---|---|
| `No module named ...` | You ran `python` directly. Use `uv run pipeline.py`, and run `uv sync` first. |
| `Landsat folder not found` (or Sentinel-2 / Study area) | The folder is missing or named differently. Use `input/landsat`, `input/sentinel_2` and `input/study_area`, all lowercase. |
| `No boundary file (.shp, .gpkg or .geojson)` | Put a boundary file in `input/study_area/`. |
| `Keep one boundary file ...` | Remove extra `.shp`, `.gpkg` or `.geojson` files so only one is left. |
| `... has no CRS; set it before running` | Define a CRS for the boundary in ArcGIS Pro or QGIS and save it again. |
| `No Landsat or Sentinel-2 image files were found` | The `input` folders are empty, or the files are not `.tif`, `.tiff` or `.jp2`. |
| `Acquisition date not found` | The file or folder name was changed. Use the original name, which contains the date. |
| `No landsat image from <year>` | There is no scene for that year in the folder. Choose a year listed on screen. |
| `... is missing the bands needed for ...` | A band file is missing, or its name does not contain the band code (see the table in section 4). |
| `TypeError` mentioning `NoneType` and `<` | `MAX_NODATA_PERCENT` or `MAX_OUT_OF_RANGE_PERCENT` is still `None`. Set both to numbers (section 5). |
| `No valid range set for <index>` | The index has `None` in `VALID_RANGES`. Give it a range (section 5). |
| `Landsat and Sentinel-2 results do not overlap` | The two scenes cover different areas. Use scenes that both cover the study area. |
| A quality check keeps failing | Read `reports/check_report_*.txt`. Common causes are clouds or scene edges (high nodata) and a wrong CRS. Try another scene, or adjust a setting from the menu. |
| The comparison fails | Read `reports/comparison_report_*.txt`. Large gaps between the two dates, clouds, or different processing levels make the numbers worse. |
| `No module named 'matplotlib'` | Run `uv add matplotlib` once (maintainers) or `uv sync` after pulling the change. |
| `WARNING: no SCL file` or `no QA_PIXEL file` | Add the cloud mask file to that scene (section 4). |
| `Clear ... pixels cover only ...%` | Add clearer scenes from the same year. |
| `could not be matched; check for seams` | The scenes barely overlap. Check the map for visible joins. |
| Sentinel-2 files are not detected on Windows | The paths may be too long. See section 4. |
| Nothing was exported | By design. Export only happens after every check and the comparison pass. |

---

## 9.1. Sample Outputs

**NDVI, Landsat**

<img width="2200" height="1700" alt="NDVI_landsat_2025" src="https://github.com/user-attachments/assets/a8e49db9-504d-411a-9d02-5fdb965e6de8" />

**NDWI, Landsat**

<img width="2200" height="1700" alt="NDWI_landsat_2025" src="https://github.com/user-attachments/assets/ab8b9af8-0284-4c08-b44a-d870c09f4434" />

**MNDWI, Landsat**

<img width="2200" height="1700" alt="MNDWI_landsat_2025" src="https://github.com/user-attachments/assets/ca7441a0-f411-413d-b220-cc94fbbb9168" />

---

## 10. Known limits

- **Reflectance scaling is applied.** Landsat uses a scale of 0.0000275 and an offset of -0.2. Sentinel-2 is divided by 10000, with an offset of -1000 for processing baseline 04.00 or later. Values outside 0 to 1 become nodata.
- **Cloud masking is not perfect.** Thin haze and cloud edges can remain.
- **Mosaics can show seams.** Scenes from different dates may differ because vegetation and weather changed.
- Reports and map footers name only the first scene used. The terminal lists all of them.
- Large study areas at 10 m can be slow and need a lot of memory.
- `clipped_bands/` holds only the bands the chosen analysis uses.
- The comparison runs on one analysis and one year at a time, and needs both sensors.
- The year you can pick is limited to 1999 up to the current year.

---

## 11. Project structure

```
Remote-Sensing-Tools/
├── tools.py          reusable functions (rasters, indices, checks, comparison, reports)
├── pipeline.py       controls the workflow and the terminal menus
├── README.md         this file
├── pyproject.toml    packages (created by uv)
├── uv.lock           exact package versions (created by uv)
└── input/
    ├── landsat/
    ├── sentinel_2/
    └── study_area/
```

`output/`, `reports/`, `logs/` and `.work/` are created by the tool when it runs. Satellite images and results are not stored in Git.

---

## 12. Team

GeoDev Lab Africa, Cohort 1, Pod 3 (12 members).

| Name | Title | LinkedIn | GitHub |
|---|---|---|---|
| Francis Otia | Project Manager, GeoDev Lab Africa Cohort 1 Pod 3 | [LinkedIn](https://www.linkedin.com/in/francis-otia-8652bb181/) | [GitHub](https://github.com/FrancisOtia/) |
| Oyinloye Florence Olufemi | Senior Geo-Developer, Pod 3 | [LinkedIn](https://www.linkedin.com/in/florence-oyinloye-6018a534b) | [GitHub](https://github.com/Florence-Femi) |
| Daniela Sunday | Senior Geo-Developer, Pod 3 | [LinkedIn](https://bit.ly/4AndYAn) | [GitHub](https://github.com/sundaydaniela04-alt) |
| Taiwo Ade-Onojobi | GIS Specialist/Team's Graphics Designer, Pod 3 | [LinkedIn](https://www.linkedin.com/in/taiwoade-onojobi) | [GitHub](https://github.com/tadeonojobi-bit/Forest-Fire-Risk-Environmental-Monitoring-System-for-Yankari-Game-Reserve-Bauchi-State-Nigeria.git) |
| Jeremiah Salem | GIS Specialist, Pod 3 | [LinkedIn](https://www.linkedin.com/in/salem-jeremiah-a07040261?) | [GitHub](https://github.com/JeremiahSalem) |
| Yakubu Enoch | GIS Specialist, Pod 3 | [LinkedIn](https://www.linkedin.com/in/climateguide-ai-57587a40b) | [GitHub](https://github.com/enoch-20) |
| Abdulkareem Balikis | GIS Specialist, Pod 3 | [LinkedIn](https://www.linkedin.com/in/abdulkareem-balikis-373627396) | [GitHub](https://github.com/Bal-kis) |
| Toluwalase Odunjo | GIS Specialist, Pod 3 | [LinkedIn](https://www.linkedin.com/in/toluwalase-odunjo-639a3637a) | [GitHub](https://github.com/T-Odunjo/geodev-lab-project) |
| Olarinre Olanike | GIS Specialist, Pod 3 | [LinkedIn](https://www.linkedin.com/in/olarinre-olanike-4a2777288/) | [GitHub](https://github.com/Abosedaynike1) |
| Ganiyu Kowiy | Member, Pod 3 | [LinkedIn](https://linkedin.com/in/kowiy-ganiyu-568a52296) | [GitHub](https://github.com/ganiyu-kowiy/) |
| Onyekere Olachi Precious | Member, Pod 3 | [LinkedIn](https://www.linkedin.com/in/olachiprecious042) | [GitHub](https://github.com/onyekereolachi1-a11y) |
| Oloruntoba Christopher Eyitayo | Member, Pod 3 | [LinkedIn](https://www.linkedin.com/in/oloruntoba-christopher-eyitayo-08685016a) | [GitHub](https://github.com/christopheroloruntoba/geodev.lab-project) |


## Licence

© 2026 GeoDev Lab Africa, Cohort 1, Pod 3 team members. Released under the [MIT License](LICENSE).

**Data sources**
- **Landsat:** courtesy of the U.S. Geological Survey (USGS), downloaded from EarthExplorer.
- **Sentinel-2:** contains modified Copernicus Sentinel data 2025, downloaded from the Copernicus Data Space Ecosystem.