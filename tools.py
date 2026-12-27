"""tools.py: reusable functions for the remote sensing tool.

STRUCTURE ONLY. Nothing here is built yet. Each function below has a name, a
docstring and numbered comments that say what it will do. To build one: find
its Task ID in the tracker, claim it, replace the NotImplementedError with the
working code, keep the docstring up to date, and mark the task Done.

pipeline.py calls these functions. The full list is at the bottom of this file.
"""

from pathlib import Path 
import shutil
import re

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask
from rasterio.warp import calculate_default_transform, reproject, Resampling, transform_bounds
from rasterio.windows import from_bounds
from shapely.geometry import box
from pyproj import CRS
import logging
from datetime import datetime

# ----------------------------------------------------------------------
# KEY VARIABLES
# ----------------------------------------------------------------------

# Input subfolders. No year in the names: the user picks the year when running.
LANDSAT_FOLDER = "landsat"
SENTINEL_FOLDER = "sentinel_2"
STUDY_AREA_FOLDER = "study_area"

SENSORS = ("landsat", "sentinel2")

# Generic band name -> band name used by each sensor.
# Filled in by the Setup tasks (Landsat 8/9 and Sentinel-2).
# Example shape: {"blue": "B2", "green": "B3", "red": "B4", "nir": "B5", "swir1": "B6", "swir2": "B7"}
BAND_MAPS = {
    "landsat": {
       "blue": "SR_B2", 
       "green": "SR_B3",
       "red": "SR_B4",
       "nir": "SR_B5",
       "swir1": "SR_B6",
       "swir2": "SR_B7"
    },
          "sentinel2": {
        "blue": "B02",
        "green": "B03",
        "red": "B04",
        "nir": "B08",
        "swir1": "B11",
        "swir2": "B12",
    },
}

# Product type: Landsat 8/9 Collection 2 Level-2 Surface Reflectance
# Reflectance scale factor: 0.0000275
# Reflectance offset: -0.2

# Product type: Sentinel-2 Level-2A Surface Reflectance
# B02, B03, B04 and B08 are 10 m pixels; B11 and B12 are 20 m pixels.
# Reflectance scale factor = (DN + BOA_ADD_OFFSET) / 10000. Products processed
# with baseline 04.00 or later (from about January 2022) carry an offset of -1000; older products have 0. Check the scene's
# MTD_MSIL2A.xml file before scaling.

# Bands each index needs.
INDEX_REQUIRED_BANDS = {
    "ndvi": ("nir", "red"),
    "ndwi": ("green", "nir"),
    "mndwi": ("green", "swir1"),
    "evi": ("nir", "red", "blue"),
    "savi": ("nir", "red"),
    "ndbi": ("swir1", "nir"),
    "nbr": ("nir", "swir2"),
}

# Index constants.
SAVI_L = 0.5
EVI_G, EVI_C1, EVI_C2, EVI_L = 2.5, 6.0, 7.5, 1.0

# INDEX_FUNCTIONS maps an index name to its function. It is filled in
# after the calc_ functions are defined (T31) and is used by run_index().
INDEX_FUNCTIONS = {}

# Output settings.
NODATA_VALUE = -9999.0
OUTPUT_DTYPE = "float32"
TARGET_CRS = None            # None = pick the UTM zone of the study area (see get_target_crs)

# Quality check settings. The team confirms these values (see tracker).
VALID_RANGES = {             # expected (min, max) per index
    "ndvi": (-1.0, 1.0),
    "ndwi": (-1.0, 1.0),
    "mndwi": (-1.0, 1.0),
    "evi": (-1.0, 1.0),
    "savi": (-1.5, 1.5),
    "ndbi": (-1.0, 1.0),
    "nbr": (-1.0, 1.0),
}
MAX_NODATA_PERCENT = 20        # to confirm, for example 20
MAX_OUT_OF_RANGE_PERCENT = 1  # to confirm, for example 1

# ----------------------------------------------------------------------
# INPUTS AND SENSORS
# ----------------------------------------------------------------------

def detect_sensor(image_path):
    """Tell Landsat from Sentinel-2.

    Task:    T10 (day 3, due 15 Dec)
    Inputs:  image_path: a raster file or scene folder inside input/landsat or input/sentinel_2.
    Returns: "landsat" or "sentinel2".
    """
    path = Path(image_path)

    # 1. Check the parent folder name first (landsat or sentinel_2).
    for folder in path.parents:
        folder_name = folder.name.lower()

        if folder_name == "landsat":
            return "landsat"

        if folder_name == "sentinel_2":
            return "sentinel2"

    # 2. Check the file or scene name pattern.
    filename = path.name.upper()
    if "LC08" in filename or "LC09" in filename:
        return "landsat"

    if "S2A" in filename or "S2B" in filename:
        return "sentinel2"

    # 3. If still unclear, look at the metadata file next to the image.
    for metadata_file in path.parent.glob("*MTL.txt"):
        metadata = metadata_file.read_text().upper()

        if "LANDSAT_8" in metadata or "LANDSAT_9" in metadata:
            return "landsat"

    for metadata_file in path.parent.glob("*.xml"):
        metadata = metadata_file.read_text().upper()

        if "SENTINEL-2A" in metadata or "SENTINEL-2B" in metadata:
            return "sentinel2"

    # 4. Raise a clear error if the sensor cannot be identified.
    raise ValueError("Unable to identify satellite sensor from image path or metadata")
   

def get_acquisition_year(image_path, sensor):
    """Read the acquisition year of an image.

    Task:    T11 (day 3, due 15 Dec)
    Inputs:  image_path and the sensor from detect_sensor().
    Returns: int, for example 2015.
    """
    # 1. Landsat: read the date from the scene name or the metadata file.
    # 2. Sentinel-2: read the sensing date from the file name or the metadata.
    # 3. Return the year as an integer.
    # 4. Raise a clear error if no date is found.
    image_path = Path(image_path)
    filename = image_path.name

    if sensor == "landsat":
        match = re.search(r"_(\d{8})_", filename)

    elif sensor == "sentinel2":
       match = re.search(r"_(\d{8})T\d{6}", filename) 

    else:
        raise ValueError(f"Unsupported sensor: {sensor}")       
    
    if match:
        date = match.group(1)
        return int(date[:4])


    search_dir = image_path if image_path.is_dir() else image_path.parent

    for metadata_file in search_dir.rglob("*"):
        if metadata_file.suffix.lower() not in (".txt", ".xml"):
            continue

        metadata = metadata_file.read_text(encoding="utf-8", errors="ignore")
        date_match = re.search(
            r"\b(20\d{2})[-/]?(\d{2})[-/]?(\d{2})\b",
            metadata,
        )

        if date_match:
            return int(date_match.group(1))

    raise ValueError(f"Acquisition date not found for: {image_path}")


def find_image_files(sensor_folder):
    """List the images or scenes inside one sensor folder.

    Task:    T12 (day 4, due 16 Dec)
    Inputs:  sensor_folder: INPUT_DIR / LANDSAT_FOLDER or INPUT_DIR / SENTINEL_FOLDER.
    Returns: list of Path objects.
    """
    sensor_folder = Path(sensor_folder)

    # 4. Return an empty list if the folder is missing or holds nothing.
    if not sensor_folder.is_dir():
        return []

    images = []
    seen_scenes = set()

    # 1. Walk the folder (sorted, so the order is the same every time).
    for item in sorted(sensor_folder.iterdir()):
        # 3. Ignore .gitkeep and any hidden file or folder.
        if item.name.startswith("."):
            continue
        # 2. Keep scene folders that contain rasters...
        if item.is_dir():
            if _has_raster_files(item):
                images.append(item)
        # 2. ...and one raster per scene for files that sit directly in the folder.
        elif item.suffix.lower() in SUPPORTED_EXTENSIONS:
            prefix = _scene_prefix(item)
            if prefix not in seen_scenes:
                seen_scenes.add(prefix)
                images.append(item)

    return images


def list_available_years(input_dir):
    """Work out which years can be processed for each sensor.

    Task:    T13 (day 4, due 16 Dec)
    Inputs:  input_dir: the input/ folder.
    Returns: dict like {"landsat": [2015, 2025], "sentinel2": [2015]}.
    """
    # 1. For each sensor folder call find_image_files().
    # 2. For each image call get_acquisition_year().
    # 3. Collect the sorted unique years per sensor.
    # 4. The pipeline uses this to ask the user which year to process.
    input_dir = Path(input_dir)
    available_years = {}

    for sensor in ("landsat", "sentinel2"):
        folder = {"landsat": LANDSAT_FOLDER, "sentinel2": SENTINEL_FOLDER}[sensor]
        sensor_folder = input_dir / folder
        image_files = find_image_files(sensor_folder)
        years = set()

        for image_path in image_files:
            year = get_acquisition_year(image_path, sensor)
            years.add(year)
        available_years[sensor] = sorted(years)
    return available_years        



def get_band_file(scene, sensor, band_name):
    """Find the file for one band of one scene.

    Task:    T14 (day 4, due 16 Dec)
    Inputs:  scene: scene folder or file. band_name: a generic name such as "nir" or "red".
    Returns: Path to the band file.
    """
    scene = Path(scene)

    # 1. Translate the generic band name into the sensor band name with BAND_MAPS.
    if sensor not in BAND_MAPS:
        raise ValueError(
            f"Unknown sensor '{sensor}'. Expected one of: {list(BAND_MAPS)}"
        )
    if band_name not in BAND_MAPS[sensor]:
        raise ValueError(
            f"Unknown band '{band_name}' for {sensor}. "
            f"Expected one of: {list(BAND_MAPS[sensor])}"
        )
    sensor_band = BAND_MAPS[sensor][band_name]
    if sensor_band is None:
        raise ValueError(
            f"BAND_MAPS['{sensor}']['{band_name}'] has not been filled in yet."
        )

    # 2. Search the scene for the file that matches it.
    if scene.is_dir():
        candidates = [p for p in scene.rglob("*") if _is_raster_file(p)]
    elif scene.is_file():
        # Loose band files: only use neighbours from the same scene.
        prefix = _scene_prefix(scene)
        candidates = [
            p for p in scene.parent.iterdir()
            if _is_raster_file(p) and _scene_prefix(p) == prefix
        ]
    else:
        raise FileNotFoundError(f"Scene not found: {scene}")

    # The band code must stand alone in the file name (B04 yes, B041 no).
    pattern = re.compile(
        r"(?<![A-Za-z0-9])" + re.escape(sensor_band) + r"(?![A-Za-z0-9])",
        re.IGNORECASE,
    )
    matches = [p for p in candidates if pattern.search(p.name)]

    # 3. Raise a clear error if the file is missing.
    if not matches:
        raise FileNotFoundError(
            f"No file for band '{band_name}' ({sensor_band}) "
            f"in the {sensor} scene {scene}"
        )

    # If several resolutions exist (R10m, R20m, R60m) use the finest one.
    matches.sort(key=lambda p: (_resolution(p), str(p)))
    return matches[0]

def verify_bands(scene, sensor, index_name):
    """Check the required bands exist before processing starts.

    Task:    T15 (day 4, due 16 Dec)
    Inputs:  scene, sensor and index_name such as "ndvi".
    Returns: (True or False, list of missing bands).
    """
    index_name = index_name.lower()

    # 1. Look up the bands the index needs in INDEX_REQUIRED_BANDS.
    if index_name not in INDEX_REQUIRED_BANDS:
        raise ValueError(
            f"Unknown index '{index_name}'. "
            f"Expected one of: {list(INDEX_REQUIRED_BANDS)}"
        )
    required = INDEX_REQUIRED_BANDS[index_name]

    # 2. Call get_band_file() for each one.
    # 3. Collect the bands that are missing.
    missing = []
    for band_name in required:
        try:
            get_band_file(scene, sensor, band_name)
        except FileNotFoundError:
            missing.append(band_name)

    # 4. Return the result without stopping, so the pipeline can show a friendly message.
    return (len(missing) == 0, missing)

# ----------------------------------------------------------------------
# HELPERS FOR T12 AND T14 (find scenes and their band files)
# ----------------------------------------------------------------------

# File types the tool can read. Landsat files end in .TIF (capitals), so the
# endings are always compared in lower case.
SUPPORTED_EXTENSIONS = (".tif", ".tiff", ".jp2")


def _is_raster_file(path):
    """True for a real, visible raster file (not .gitkeep, not hidden)."""
    return (
        path.is_file()
        and not path.name.startswith(".")
        and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def _has_raster_files(folder):
    """True if a folder holds at least one raster file at any depth."""
    return any(_is_raster_file(p) for p in folder.rglob("*"))


def _scene_prefix(path):
    """The part of a band file name that identifies the scene.

    LC09_..._T1_SR_B4.TIF              -> LC09_..._T1
    T31NEJ_20250111T100301_B04_10m.jp2 -> T31NEJ_20250111T100301
    """
    name = path.stem
    match = re.search(r"_(?:SR|ST|QA)_|_B\d", name)
    return name[:match.start()] if match else name


def _resolution(path):
    """Pixel size in metres from names like ..._B04_10m.jp2 (0 if absent)."""
    match = re.search(r"_(\d+)m(?=\.)", path.name)
    return int(match.group(1)) if match else 0

# ----------------------------------------------------------------------
# RASTER READ AND WRITE
# ----------------------------------------------------------------------

def read_raster(path, sensor=None, s2_offset=-1000):
    """Read a raster band into an array.

    Task:    T16 (day 4, due 16 Dec)
    Inputs:  path: a GeoTIFF or JP2 file.
             sensor: "landsat" or "sentinel2" for raw band files, which are
             converted to surface reflectance. None means no scaling.
             s2_offset: Sentinel-2 only. -1000 for processing baseline 04.00
             or later, 0 for older products.
    Returns: (array as float32 with NaN for nodata, profile dict).
    """
    if sensor not in (None, "landsat", "sentinel2"):
        raise ValueError(f"Unsupported sensor: {sensor}")

    # 1. Open the file with Rasterio.
    # 2. Read band 1 as float32.
    with rasterio.open(path) as src:
        array = src.read(1).astype("float32")
        profile = src.profile
        nodata = src.nodata

    # 3. Replace the nodata value with NaN (before scaling).
    if nodata is not None:
        array[array == nodata] = np.nan

    # 4. Convert raw band values to surface reflectance.
    if sensor is not None:
        array[array == 0] = np.nan  # 0 is the fill value for both sensors
        if sensor == "landsat":
            array = array * 0.0000275 - 0.2
        else:
            array = (array + s2_offset) / 10000
        # Reflectance must be 0 to 1. Cells outside this range
        # (cloud, haze, saturated or bad pixels) become NaN.
        with np.errstate(invalid="ignore"):
            array[(array < 0) | (array > 1)] = np.nan

    # 5. Return the array and the profile (CRS, transform, size).
    return array, profile


def write_raster(array, profile, out_path):
    """Save an array as a GeoTIFF.

    Task:    T17 (day 4, due 16 Dec)
    Inputs:  array, the profile from read_raster(), and the output path.
    Returns: Path of the written file.
    """
    # 1. Update the profile: dtype float32, count 1, nodata NODATA_VALUE, compression.
    # 2. Replace NaN with the nodata value.
    # 3. Write with Rasterio and create the folder if needed.
    # 4. Return the path
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    profile = profile.copy()
    profile.update(
        driver="GTiff",
        dtype="float32",
        count=1,
        nodata=NODATA_VALUE,
        compress="lzw",
    )
    data = np.where(np.isnan(array), NODATA_VALUE, array).astype("float32")
    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(data, 1)
    return out_path


# ----------------------------------------------------------------------
# STUDY AREA, CRS, REPROJECT AND CLIP
# ----------------------------------------------------------------------

def load_study_area(study_area_dir):
    """Load the study area boundary as one dissolved polygon.

    Task:    T19 (day 5, due 17 Dec)
    Inputs: study_area_dir: the input/study_area/ folder.
    Returns: GeoDataFrame with one dissolved polygon.
    """
    study_area_dir = Path(study_area_dir)
    # 1. Find the boundary file (shapefile, GeoPackage or GeoJSON)
    if not study_area_dir.exists():
        raise FileNotFoundError(f"Study area folder not found: {study_area_dir}")
    files = sorted(
        f for f in study_area_dir.iterdir()
        if f.suffix.lower() in (".shp", ".gpkg", ".geojson")
        and not f.name.startswith(".")
    )
    if not files:
        raise FileNotFoundError(
            f"No boundary file (.shp, .gpkg or .geojson) in {study_area_dir}"
        )
    if len(files) > 1:
        raise ValueError(
            f"Keep one boundary file in {study_area_dir}; found "
            f"{[f.name for f in files]}"
        )
    # 2. Read it with GeoPandas
    boundary = gpd.read_file(files[0])
    if boundary.crs is None:
        raise ValueError(f"{files[0].name} has no CRS; set it before running")
    # 4. Raise a clear error if there is no polygon
    boundary = boundary[
        boundary.geometry.notna()
        & ~boundary.geometry.is_empty
        & boundary.geometry.geom_type.isin(["Polygon", "MultiPolygon"])
    ]
    if boundary.empty:
        raise ValueError(f"{files[0].name} contains no polygon")
    # 3. Dissolve to one geometry
    return boundary[["geometry"]].dissolve().reset_index(drop=True)


def get_target_crs(study_area):
    """Choose the projected CRS used for all processing.

    Task:    T20 (day 5, due 17 Dec)
    Inputs: study_area GeoDataFrame.
    Returns: a projected CRS.
    """
    # 1. If TARGET_CRS is set in the key variables, use it
    if TARGET_CRS:
        crs = CRS.from_user_input(TARGET_CRS)
    else:
        # 2. Otherwise pick the UTM zone of the study area centre
        if study_area.crs is None:
            raise ValueError("Study area has no CRS, so no UTM zone can be chosen")
        crs = study_area.estimate_utm_crs()
    # 3. Check it is projected (metres), not degrees
    if not crs.is_projected:
        raise ValueError(f"Target CRS {crs} is not projected; use one in metres")
    return crs


def reproject_raster(src_path, dst_path, target_crs, resampling="bilinear"):
    """Move a raster to the target projected CRS.

    Task:    T21 (day 5, due 17 Dec)
    Inputs:  source and destination paths, target CRS, resampling method
    ("bilinear" for index inputs, "nearest" for masks).
    Returns: dst_path.
    """
    src_path, dst_path = Path(src_path), Path(dst_path)
    if resampling not in ("bilinear", "nearest"):
        raise ValueError("resampling must be 'bilinear' or 'nearest'")
    target = rasterio.crs.CRS.from_user_input(target_crs)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(src_path) as src:
        if src.crs is None:
            raise ValueError(f"{src_path.name} has no CRS, so it cannot be reprojected")
        # 4. Skip the work if already in the target CRS (copy, so dst_path exists)
        if src.crs == target:
            shutil.copy2(src_path, dst_path)
            return dst_path
        # Keep the nodata value, so fill pixels do not blend into the edges
        nodata = src.nodata
        if nodata is None and src.dtypes[0] in ("uint8", "uint16"):
            nodata = 0
        # 1. Compute the new transform and size
        transform, width, height = calculate_default_transform(
            src.crs, target, src.width, src.height, *src.bounds
        )
        profile = src.profile.copy()
        profile.update(crs=target, transform=transform, width=width,
                       height=height, nodata=nodata, tiled=False)
        profile.pop("blockxsize", None)
        profile.pop("blockysize", None)
        # 2. and 3. Resample each band and write to dst_path
        with rasterio.open(dst_path, "w", **profile) as dst:
            for band in range(1, src.count + 1):
                reproject(
                    source=rasterio.band(src, band),
                    destination=rasterio.band(dst, band),
                    src_transform=src.transform, src_crs=src.crs, src_nodata=nodata,
                    dst_transform=transform, dst_crs=target, dst_nodata=nodata,
                    resampling=getattr(Resampling, resampling),
                )
    return dst_path


def clip_raster(src_path, dst_path, study_area):
    """Trim a raster to the study area boundary.

    Task:    T22 (day 5, due 17 Dec)
    Inputs:  source and destination paths, study_area GeoDataFrame.
    Returns: dst_path.
    """
    src_path, dst_path = Path(src_path), Path(dst_path)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(src_path) as src:
        if src.crs is None:
            raise ValueError(f"{src_path.name} has no CRS, so it cannot be clipped")
        # 1. Reproject the study area to the raster CRS
        shapes = study_area.to_crs(src.crs).geometry
        # Integer rasters need a nodata value for the cells outside the boundary
        nodata = src.nodata
        if nodata is None:
            nodata = np.nan if src.dtypes[0].startswith("float") else 0
        # 2. Mask and crop with rasterio.mask
        try:
            data, transform = mask(src, shapes, crop=True, nodata=nodata, filled=True)
        except ValueError as error:
            raise ValueError(
                f"The study area does not overlap {src_path.name}: {error}"
            ) from error
        # 3. Update the transform and size
        profile = src.profile.copy()
        profile.update(height=data.shape[1], width=data.shape[2],
                       transform=transform, nodata=nodata, tiled=False)
        profile.pop("blockxsize", None)
        profile.pop("blockysize", None)
    # 4. Write the result to dst_path
    with rasterio.open(dst_path, "w", **profile) as dst:
        dst.write(data)
    return dst_path

# ----------------------------------------------------------------------
# INDICES
# ----------------------------------------------------------------------

def normalized_difference(a, b):
    """Shared helper: (a - b) / (a + b) for any normalized index.

    Task:    T23 (day 5, due 17 Dec)
    Inputs:  two arrays of the same shape.
    Returns: array with NaN where a + b is zero.
    """
    # 1. Compute (a - b) / (a + b) with NumPy.
    # 2. Return NaN where the denominator is zero.
    # 3. Used by NDVI, NDWI, MNDWI, NDBI and NBR.
    a = np.asarray(a, dtype="float32")
    b = np.asarray(b, dtype="float32")
    total = a + b
    with np.errstate(divide="ignore", invalid="ignore"):
        result = np.where(total == 0, np.nan, (a - b) / total)
    return result.astype("float32")


def calc_ndvi(nir, red):
    """Normalized Difference Vegetation Index.

    Task:    T24 (day 6, due 18 Dec)
    Inputs:  nir and red arrays.
    Returns: index array.
    """
    # 1. Call normalized_difference(nir, red).
    return normalized_difference(nir, red)


def calc_ndwi(green, nir):
    """Normalized Difference Water Index.

    Task:    T25 (day 6, due 18 Dec)
    Inputs:  green and nir arrays.
    Returns: index array.
    """
    # 1. Call normalized_difference(green, nir).
    return normalized_difference(green, nir)


def calc_mndwi(green, swir1):
    """Modified Normalized Difference Water Index.

    Task:    T26 (day 6, due 18 Dec)
    Inputs:  green and swir1 arrays.
    Returns: index array.
    """
    # 1. Call normalized_difference(green, swir1).
    return normalized_difference(green, swir1)


def calc_evi(nir, red, blue):
    """Enhanced Vegetation Index.

    Task:    T27 (day 6, due 18 Dec)
    Inputs:  nir, red and blue arrays.
    Returns: index array.
    """
    # 1. Use the EVI formula with the constants EVI_G, EVI_C1, EVI_C2 and EVI_L from the key variables.
    nir = np.asarray(nir, dtype=float)
    red = np.asarray(red, dtype=float)
    blue = np.asarray(blue, dtype=float)
    numerator = EVI_G * (nir - red)
    denominator = nir + (EVI_C1 * red) - (EVI_C2 * blue) + EVI_L
    # 2. Return NaN where the denominator is zero.
    return np.divide(
        numerator,
        denominator,
        out=np.full(np.broadcast(nir, red, blue).shape, np.nan, dtype=float),
        where=denominator != 0,
    )


def calc_savi(nir, red, L=SAVI_L):
    """Soil Adjusted Vegetation Index.

    Task:    T28 (day 6, due 18 Dec)
    Inputs:  nir and red arrays, soil factor L.
    Returns: index array.
    """
    # 1. Use ((nir - red) / (nir + red + L)) * (1 + L).
    nir = np.asarray(nir, dtype=float)
    red = np.asarray(red, dtype=float)
    numerator = (nir - red) * (1 + L)
    denominator = nir + red + L
    # 2. Return NaN where the denominator is zero.
    return np.divide(
        numerator,
        denominator,
        out=np.full(np.broadcast(nir, red).shape, np.nan, dtype=float),
        where=denominator != 0,
    )


def calc_ndbi(swir1, nir):
    """Normalized Difference Built-up Index.

    Task:    T29 (day 6, due 18 Dec)
    Inputs:  swir1 and nir arrays.
    Returns: index array.
    """
    # 1. Call normalized_difference(swir1, nir).
    return normalized_difference(swir1, nir)


def calc_nbr(nir, swir2):
    """Normalized Burn Ratio.

    Task:    T30 (day 6, due 18 Dec)
    Inputs:  nir and swir2 arrays.
    Returns: index array.
    """
    # 1. Call normalized_difference(nir, swir2).
    return normalized_difference(nir, swir2)


def run_index(index_name, bands):
    """Pick and run the right index function.

    Task:    T31 (day 6, due 18 Dec)
    Inputs:  index_name such as "ndvi", bands: dict of generic band name to array.
    Returns: index array.
    """
    # 1. Look up the function in INDEX_FUNCTIONS.
    # 4. Raise a clear error for an unknown index.
    if not isinstance(index_name, str):
        raise ValueError(
            f"Unknown index {index_name!r}. "
            f"Choose one of: {', '.join(sorted(INDEX_FUNCTIONS))}."
        )
    name = index_name.strip().lower()
    if name not in INDEX_FUNCTIONS:
        raise ValueError(
            f"Unknown index {index_name!r}. "
            f"Choose one of: {', '.join(sorted(INDEX_FUNCTIONS))}."
        )
    # 2. Pull the needed bands from the dict using INDEX_REQUIRED_BANDS.
    required_bands = INDEX_REQUIRED_BANDS[name]
    missing_bands = [band for band in required_bands if band not in bands]
    if missing_bands:
        raise ValueError(
            f"Index {name!r} needs bands {', '.join(required_bands)}; "
            f"missing: {', '.join(missing_bands)}."
        )
    # 3. Call the function and return the array.
    return INDEX_FUNCTIONS[name](*[bands[band] for band in required_bands])


# T31: fill INDEX_FUNCTIONS now that every calc_ function above exists.
# It is declared empty with the key variables because the functions are
# not defined yet at that point in the file.
INDEX_FUNCTIONS.update(
    {
        "ndvi": calc_ndvi,
        "ndwi": calc_ndwi,
        "mndwi": calc_mndwi,
        "evi": calc_evi,
        "savi": calc_savi,
        "ndbi": calc_ndbi,
        "nbr": calc_nbr,
    }
)


# ----------------------------------------------------------------------
# OUTPUT FOLDERS, FILES AND LOGGING
# ----------------------------------------------------------------------

def make_output_folder(output_dir, analysis, sensor, year):
    """Create the output folder for one result.

    Task:    T32 (day 6, due 18 Dec)
    Inputs:  analysis (for example NDVI), sensor, year.
    Returns: Path, named like "NDVI Landsat 2015".
    """
    # 1. Build the name from analysis, sensor and year.
    labels = {"landsat": "Landsat", "sentinel2": "Sentinel-2"}
    name = f"{str(analysis).upper()} {labels.get(sensor, sensor)} {year}"

    # 2. Create the folder under output/. The same input overwrites, a new input creates a new folder.
    folder = Path(output_dir) / name
    folder.mkdir(parents=True, exist_ok=True)

    # 3. Return the path.
    return folder

def save_index_raster(array, profile, folder, analysis, sensor, year):
    """Name and save the final index file.

    Task:    T33 (day 6, due 18 Dec)
    Inputs:  result array, profile, output folder and the run details.
    Returns: Path of the GeoTIFF.
    """
    # 1. Build the file name from analysis, sensor and year.
    file_name = f"{str(analysis).upper()}_{sensor}_{year}.tif"

    # 2. Call write_raster().
    # 3. Return the path.
    return write_raster(array, profile, Path(folder) / file_name)


def setup_logging(log_dir):
    """Start the log file for this run.

    Task:    T34 (day 6, due 18 Dec)
    Inputs:  log_dir: the logs/ folder.
    Returns: a configured logger.
    """
    # 1. Create a timestamped log file in logs/.
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"run_{datetime.now():%Y%m%d_%H%M%S}.log"

    logger = logging.getLogger("remote_sensing_tool")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()          # no duplicate lines if called twice
    logger.propagate = False
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # 2. Send the same messages to the terminal.
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 3. Return the logger.
    logger.info("Log file: %s", log_file)
    return logger

# ----------------------------------------------------------------------
# REPORTS
# ----------------------------------------------------------------------

def build_processing_report(run_info, report_dir):
    """Write the processing report for a run.

    Task:    T35 (day 7, due 19 Dec)
    Inputs:  run_info: dict with inputs, sensor, year, analysis, step statuses and outputs.
    Returns: Path of the report.
    """
    # 1. Turn run_info into a Pandas table.
    rows = []

    def add(section, item, value):
        rows.append({"section": section, "item": item, "value": str(value)})

    add("Run", "Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    add("Run", "Year", run_info.get("year"))
    add("Run", "Analysis", str(run_info.get("analysis", "")).upper())
    add("Run", "Sensors", ", ".join(run_info.get("sensors", [])))

    for result in run_info.get("results", []):
        sensor = result.get("sensor", "unknown")
        add("Inputs", f"{sensor} scene", result.get("scene"))
        add("Inputs", f"{sensor} target CRS", result.get("target_crs"))
        add("Outputs", f"{sensor} work file", result.get("work_path"))

    # 2. Add one row per step with its status.
    # The report is only written after export, so every step before it passed.
    comparison = run_info.get("comparison")
    add("Steps", "2 to 6: detect, verify, reproject, clip, analyse", "done")
    add("Steps", "7: quality checks", "passed")
    if isinstance(comparison, dict):
        match = comparison.get("match_result") or {}
        add("Steps", "7: Landsat vs Sentinel-2 comparison",
            "passed" if match.get("overall_passed", True) else "failed")
        add("Outputs", "comparison report", comparison.get("report_path"))
    else:
        add("Steps", "7: Landsat vs Sentinel-2 comparison", "not run (one sensor)")
    add("Steps", "8: export", "done")

    for path in run_info.get("exported", []) or []:
        add("Outputs", "exported file", path)

    table = pd.DataFrame(rows)

    # 3. Save it in reports/ (CSV, plus a readable text summary).
    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = report_dir / f"processing_report_{stamp}.csv"
    table.to_csv(csv_path, index=False)

    lines = ["PROCESSING REPORT", "=" * 50]
    for section, group in table.groupby("section", sort=False):
        lines.append(f"\n{section}")
        lines += [f"  {row.item}: {row.value}" for row in group.itertuples()]
    csv_path.with_suffix(".txt").write_text("\n".join(lines), encoding="utf-8")

    # 4. Return the path.
    return csv_path


# ----------------------------------------------------------------------
# QUALITY CHECKS
# ----------------------------------------------------------------------
# In VALID_RANGES, replace the two None lines:
#     # EVI is not strictly bounded; -1 to 1 is the usual range for valid land
#     # surfaces. Stray cells outside it are noise, which the percentage absorbs.
#     "evi": (-1.0, 1.0),
#     # SAVI = (NIR - Red) / (NIR + Red + L) * (1 + L); with L = 0.5 it can
#     # reach about -1.5 to 1.5.
#     "savi": (-1.5, 1.5),
#
# And replace the two percentages:
#     # Fail if more than 20% of cells are NaN, inf or nodata (clouds, edges, gaps).
#     MAX_NODATA_PERCENT = 20
#     # Fail if more than 1% of valid cells fall outside the expected index range.
#     MAX_OUT_OF_RANGE_PERCENT = 1

def check_crs_and_extent(raster_path, study_area, target_crs):
    """Check CRS and extent match the study area.

    Task:    T40 (day 8, due 20 Dec)
    Inputs:  result raster path, study area, target CRS.
    Returns: dict with passed (True or False) and a message.
    """
    # 1. Compare the raster CRS to the target CRS.
    # 2. Check the raster extent covers the study area (allow a small tolerance).
    # 3. Return passed and a short message.

    # 1. Compare the raster CRS to the target CRS.
    with rasterio.open(raster_path) as src:
        raster_crs = src.crs
        bounds = src.bounds
        pixel_size = max(abs(src.res[0]), abs(src.res[1]))
    if raster_crs is None:
        return {"passed": False, "message": "Raster has no CRS."}
    target = CRS.from_user_input(target_crs)
    if CRS.from_user_input(raster_crs.to_wkt()) != target:
        return {
            "passed": False,
            "message": f"CRS mismatch: raster is {raster_crs.to_string()}, "
                       f"expected {target.to_string()}.",
        }

    # 2. Check the raster extent covers the study area (tolerance: one pixel).
    area = study_area.to_crs(target)
    minx, miny, maxx, maxy = area.total_bounds
    tol = pixel_size
    covers = (
        bounds.left <= minx + tol
        and bounds.bottom <= miny + tol
        and bounds.right >= maxx - tol
        and bounds.top >= maxy - tol
    )
    if not covers:
        return {"passed": False,
                "message": "Raster extent does not cover the study area."}

    # 3. Return passed and a short message.
    return {"passed": True,
            "message": "CRS matches and the extent covers the study area."}

def check_nodata_and_nan(array, inside=None):
    """Check the share of nodata, NaN and inf cells.

    Task:    T41 (day 8, due 20 Dec)
    Inputs:  result array, and an optional boolean mask that is True inside
             the study area.
    Returns: dict with passed, percent_bad and a message.
    """
    array = np.asarray(array, dtype="float64")
    if inside is not None:
        array = array[inside]

    total = array.size
    if total == 0:
        return {"passed": False, "percent_bad": 100.0, "message": "No cells to check."}

    # 1. Count NaN, inf and nodata cells.
    n_nan = int(np.isnan(array).sum())
    n_inf = int(np.isinf(array).sum())
    n_nodata = int((array == NODATA_VALUE).sum())

    # 2. Compute the percentage of cells inside the study area.
    percent_bad = 100.0 * (n_nan + n_inf + n_nodata) / total

    # 3. Pass if it is below MAX_NODATA_PERCENT.
    passed = percent_bad < MAX_NODATA_PERCENT
    return {
        "passed": passed,
        "percent_bad": round(percent_bad, 2),
        "message": f"{percent_bad:.2f}% bad cells (NaN {n_nan}, inf {n_inf}, "
                   f"nodata {n_nodata}); limit {MAX_NODATA_PERCENT}%.",
    }


def check_value_range(array, index_name):
    """Check index values fall in the expected range.

    Task:    T42 (day 8, due 20 Dec)
    Inputs:  result array and index name.
    Returns: dict with passed, min, max and a message.
    """
    # 1. Look up the valid range in VALID_RANGES.
    # 2. Compute min and max ignoring NaN.
    # 3. Pass if the share of out-of-range cells is below MAX_OUT_OF_RANGE_PERCENT.
    
    # 1. Look up the valid range in VALID_RANGES.
    valid = VALID_RANGES.get(str(index_name).lower())
    if valid is None:
        return {"passed": False, "min": None, "max": None,
                    "message": f"No valid range set for {index_name}."}
    low, high = valid
    
    # 2. Compute min and max ignoring NaN (and inf / nodata).
    array = np.asarray(array, dtype="float64")
    good = array[np.isfinite(array) & (array != NODATA_VALUE)]
    if good.size == 0:
        return {"passed": False, "min": None, "max": None,
                "message": "No valid cells to check."}
    vmin, vmax = float(good.min()), float(good.max())
    
    # 3. Pass if the share of out-of-range cells is below MAX_OUT_OF_RANGE_PERCENT.
    percent_out = 100.0 * ((good < low) | (good > high)).sum() / good.size
    passed = percent_out < MAX_OUT_OF_RANGE_PERCENT
    return {
        "passed": passed,
        "min": vmin,
        "max": vmax,
        "message": f"{index_name}: {percent_out:.2f}% of cells outside "
                   f"[{low}, {high}] (min {vmin:.3f}, max {vmax:.3f}); "
                   f"limit {MAX_OUT_OF_RANGE_PERCENT}%.",
    }


def run_quality_checks(raster_path, index_name, study_area, target_crs):
    """Run all checks and return one pass/fail result.

    Task:    T47 (day 9, due 21 Dec)
    Inputs:  result raster path, index name, study area, target CRS.
    Returns: dict: overall_passed plus the result of every check.
    """
    from rasterio.features import geometry_mask

    # 1. Read the raster and mark the cells inside the study area.
    array, profile = read_raster(raster_path)
    inside = geometry_mask(
        study_area.to_crs(profile["crs"]).geometry,
        out_shape=array.shape,
        transform=profile["transform"],
        invert=True,
    )

    # 2. and 3. Run the checks and collect the results.
    results = {
        "crs_and_extent": check_crs_and_extent(raster_path, study_area, target_crs),
        "nodata_and_nan": check_nodata_and_nan(array, inside),
        "value_range": check_value_range(array, index_name),
    }

    # 4. overall_passed is True only if every check passed.
    results["overall_passed"] = all(r["passed"] for r in results.values())
    return results


def write_check_report(check_results, report_dir):
    """Save the quality check report.

    Task:    T48 (day 9, due 21 Dec)
    Inputs:  output of run_quality_checks() and the reports/ folder.
    Returns: Path of the report.
    """
    # 1. List each check with PASS or FAIL and its message.
    names = {
        "crs_and_extent": "CRS and extent",
        "nodata_and_nan": "Nodata and NaN",
        "value_range": "Value range",
    }
    check_lines = []
    for key, check in check_results.items():
        if key == "overall_passed":
            continue
        status = "PASS" if check.get("passed") else "FAIL"
        check_lines.append(f"[{status}] {names.get(key, key)}: {check.get('message', '')}")

    # 2. Show the overall result at the top.
    overall = "PASS" if check_results.get("overall_passed") else "FAIL"
    lines = [
        "QUALITY CHECK REPORT",
        "=" * 50,
        f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Overall result: {overall}",
        "",
    ] + check_lines

    # 3. Save it in reports/ and return the path.
    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / f"check_report_{datetime.now():%Y%m%d_%H%M%S_%f}.txt"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


# ----------------------------------------------------------------------
# LANDSAT VS SENTINEL-2 COMPARISON
# ----------------------------------------------------------------------

def align_rasters(landsat_path, sentinel_path):
    """Put the Landsat and Sentinel-2 results on the same grid.

    Task:    T49 (day 9, due 21 Dec)
    Inputs:  the two result rasters for the same area, date and analysis.
    Returns: (landsat_array, sentinel_array) with identical shape.
    """
   # Read straight with Rasterio so nodata becomes NaN.
    with rasterio.open(landsat_path) as ls:
        landsat = ls.read(1, masked=True).astype("float32").filled(np.nan)
        ls_crs, ls_transform, ls_bounds = ls.crs, ls.transform, ls.bounds
   
    # 1. Resample the Sentinel-2 result to the Landsat grid "average" uses all the
    #    finer pixels that fall inside each Landsat cell.
    with rasterio.open(sentinel_path) as s2:
        source = s2.read(1, masked=True).astype("float32").filled(np.nan)
        sentinel = np.full(landsat.shape, np.nan, dtype="float32")
        reproject(
            source, sentinel,
            src_transform=s2.transform, src_crs=s2.crs, src_nodata=np.nan,
            dst_transform=ls_transform, dst_crs=ls_crs, dst_nodata=np.nan,
            resampling=Resampling.average,
        )
        s2_bounds = transform_bounds(s2.crs, ls_crs, *s2.bounds)

    # 2. Crop both to their shared extent.
    left, bottom = max(ls_bounds.left, s2_bounds[0]), max(ls_bounds.bottom, s2_bounds[1])
    right, top = min(ls_bounds.right, s2_bounds[2]), min(ls_bounds.top, s2_bounds[3])
    if left >=right or bottom >= top:
        raise ValueError("Landsat and Sentinel-2 results do not overlap")
    window = from_bounds(left, bottom, right, top, transform=ls_transform)
    window = window.round_offsets().round_lengths()
    rows, cols = window.toslices()
    landsat, sentinel = landsat[rows, cols], sentinel[rows, cols]

    # 3. Set cells to NaN in both arrays where either one is NaN.
    invalid = ~np.isfinite(landsat) | ~np.isfinite(sentinel)
    landsat[invalid] = np.nan
    sentinel[invalid] = np.nan
    
    # 4. Return the two arrays.
    return landsat, sentinel


def compare_stats(landsat_array, sentinel_array):
    """Measure how much the two results agree.

    Task:    T50 (day 10, due 22 Dec)
    Inputs:  aligned arrays from align_rasters().
    Returns: dict: mean_difference, mean_abs_difference, rmse, correlation, n_pixels.
    """
    if landsat_array.shape != sentinel_array.shape:
        raise ValueError("Arrays must have the same shape; run align_rasters() first")

    # 1. Ignore NaN cells.
    valid = np.isfinite(landsat_array) & np.isfinite(sentinel_array)
    a = landsat_array[valid].astype("float64")
    b = sentinel_array[valid].astype("float64")
    if a.size == 0:
        raise ValueError("No cells are valid in both results, nothing to compare")

    # 2. Compute mean difference, mean absolute difference and RMSE.
    diff = a - b

    # 3. Compute the Pearson correlation.
    if a.size > 1 and a.std() > 0 and b.std() > 0:
        correlation = float(np.corrcoef(a, b)[0, 1])
    else:
        correlation = float("nan")

    # 4. Return the numbers in a dict.
    return {
        "mean_difference": float(diff.mean()),
        "mean_abs_difference": float(np.abs(diff).mean()),
        "rmse": float(np.sqrt(np.mean(diff ** 2))),
        "correlation": correlation,
        "n_pixels": int(a.size),
    }


def threshold_match(stats, thresholds):
    """Match the comparison numbers against the thresholds.

    Task:    T51 (day 10, due 22 Dec)
    Inputs:  stats from compare_stats() and the THRESHOLDS dict from pipeline.py.
    Returns: dict: True/False/None (skipped) for each metric, overall_passed, skipped.
    """
    result = {}
    skipped = []

    # 1. and 2. (metric name, threshold name, comparison)
    rules = (
        ("mean_abs_difference", "mean_abs_difference", lambda v, lim: v <= lim),
        ("rmse", "rmse", lambda v, lim: v <= lim),
        ("correlation", "correlation_min", lambda v, lim: v >= lim),
    )
    for metric, key, passes in rules:
        limit = thresholds.get(key)

        # 3. Skip any threshold that is still None and say so.
        if limit is None:
            result[metric] = None
            skipped.append(metric)
        else:
            result[metric] = bool(passes(stats[metric], limit))  # NaN fails

    # 4. overall_passed is True only if every checked metric passed.
    checked = [result[m] for m, _, _ in rules if result[m] is not None]
    result["overall_passed"] = bool(checked) and all(checked)
    result["skipped"] = skipped
    return result


def write_comparison_report(stats, match_result, out_dir, thresholds=None):
    """Save the Landsat vs Sentinel-2 comparison report.

    Task:    T55 (day 11, due 23 Dec)
    Inputs:  stats, match result, the folder to save in, and the thresholds used.
    Returns: Path of the report.
    """
    thresholds = thresholds or {}

    # 1. Write the statistics and the thresholds side by side.
    # 2. Show PASS or FAIL for each metric and overall.
    rules = (
        ("mean_abs_difference", "mean_abs_difference", "<="),
        ("rmse", "rmse", "<="),
        ("correlation", "correlation_min", ">="),
    )
    rows = []
    for metric, key, symbol in rules:
        value = stats.get(metric)
        limit = thresholds.get(key)
        outcome = match_result.get(metric)
        limit_text = "not set" if limit is None else f"{symbol} {limit}"
        if outcome is None:
            status = "SKIPPED"
        else:
            status = "PASS" if outcome else "FAIL"
        value_text = "n/a" if value is None else f"{value:.4f}"
        rows.append(f"{metric:<22}{value_text:>10}   {limit_text:<12}{status}")

    overall = "PASS" if match_result.get("overall_passed") else "FAIL"
    lines = [
        "LANDSAT VS SENTINEL-2 COMPARISON REPORT",
        "=" * 55,
        f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Overall result: {overall}",
        "",
        f"{'Metric':<22}{'Value':>10}   {'Limit':<12}Result",
        "-" * 55,
    ] + rows + [
        "",
        f"Mean difference (Landsat - Sentinel-2): {stats.get('mean_difference', float('nan')):.4f}",
        f"Cells compared: {stats.get('n_pixels', 0)}",
    ]
    skipped = match_result.get("skipped") or []
    if skipped:
        lines.append(f"Skipped (no limit set): {', '.join(skipped)}")

    # 3. Save it in the folder and return the path.
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / f"comparison_report_{datetime.now():%Y%m%d_%H%M%S_%f}.txt"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


INDEX_NAMES = {
    "ndvi": "Normalized Difference Vegetation Index",
    "ndwi": "Normalized Difference Water Index",
    "mndwi": "Modified Normalized Difference Water Index",
    "evi": "Enhanced Vegetation Index",
    "savi": "Soil Adjusted Vegetation Index",
    "ndbi": "Normalized Difference Built-up Index",
    "nbr": "Normalized Burn Ratio",
}
INDEX_CMAPS = {
    "ndvi": "RdYlGn", "evi": "RdYlGn", "savi": "RdYlGn", "nbr": "RdYlGn",
    "ndwi": "BrBG", "mndwi": "BrBG", "ndbi": "RdBu_r",
}
SENSOR_LABELS = {"landsat": "Landsat 8/9", "sentinel2": "Sentinel-2"}


def save_clipped_bands(work_dir, folder, sensor, year):
    """Copy the clipped bands into the output folder so they can be reused.

    Inputs:  work_dir (the .work folder of this run), output folder, sensor, year.
    Returns: list of Paths.
    """
    import shutil

    clipped_dir = Path(folder) / "clipped_bands"
    clipped_dir.mkdir(parents=True, exist_ok=True)

    saved = []
    for source in sorted(Path(work_dir).glob("*_clipped.tif")):
        band = source.name.replace("_clipped.tif", "")
        target = clipped_dir / f"{sensor}_{year}_{band}_clipped.tif"
        shutil.copy2(source, target)
        saved.append(target)
    return saved


def save_index_figures(array, profile, folder, analysis, sensor, year,
                       study_area=None, scene_name=None):
    """Save a styled map of the index as a PNG and an SVG.

    Inputs:  index array (NaN = no data), its profile, output folder, run details,
             optional study area GeoDataFrame and scene name.
    Returns: (png_path, svg_path).
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    analysis = str(analysis).lower()
    transform, width, height = profile["transform"], profile["width"], profile["height"]
    left, top = transform.c, transform.f
    right, bottom = left + width * transform.a, top + height * transform.e
    extent = (left, right, bottom, top)

    data = np.ma.masked_invalid(array)
    valid = data.compressed()
    if valid.size:
        vmin, vmax = np.percentile(valid, [2, 98])
        if vmax - vmin < 1e-6:
            vmin, vmax = vmin - 0.01, vmax + 0.01
    else:
        vmin, vmax = -1, 1

    green, pale = "#0F5132", "#EEF7F1"
    fig = plt.figure(figsize=(11, 8.5), facecolor="white")

    # Title banner
    fig.patches.append(Rectangle((0, 0.89), 1, 0.11, transform=fig.transFigure,
                                 facecolor=green, edgecolor="none"))
    fig.text(0.04, 0.945, f"{analysis.upper()}: {INDEX_NAMES.get(analysis, analysis.upper())}",
             color="white", fontsize=19, fontweight="bold", va="center")
    fig.text(0.04, 0.908, f"{SENSOR_LABELS.get(sensor, sensor)}   |   {year}",
             color="#A9DBC0", fontsize=12, va="center")

    # Map
    ax = fig.add_axes([0.08, 0.14, 0.70, 0.71])
    ax.set_facecolor(pale)
    image = ax.imshow(data, cmap=INDEX_CMAPS.get(analysis, "viridis"),
                      vmin=vmin, vmax=vmax, extent=extent, interpolation="nearest")
    if study_area is not None:
        try:
            study_area.to_crs(profile["crs"]).boundary.plot(ax=ax, color=green, linewidth=1.2)
            ax.set_xlim(left, right)
            ax.set_ylim(bottom, top)
        except Exception:
            pass
    ax.set_aspect("equal")
    ax.ticklabel_format(style="plain", useOffset=False)
    ax.tick_params(labelsize=7, colors="#3B5646")
    for label in ax.get_yticklabels():
        label.set_rotation(90)
        label.set_va("center")
    ax.grid(color="white", linewidth=0.6, alpha=0.7)
    for spine in ax.spines.values():
        spine.set_edgecolor(green)
        spine.set_linewidth(1.5)

    # Scale bar (map units are metres)
    # Right-hand panel: north arrow, legend and scale bar (all outside the map box)
    from matplotlib.patches import FancyArrowPatch

    fig.add_artist(FancyArrowPatch((0.885, 0.74), (0.885, 0.83), transform=fig.transFigure,
                                   arrowstyle="-|>", mutation_scale=22, color=green, lw=2))
    fig.text(0.885, 0.855, "N", ha="center", va="center", fontsize=14,
             fontweight="bold", color=green)

    fig.text(0.835, 0.69, "Legend", fontsize=11, fontweight="bold", color=green)
    cax = fig.add_axes([0.82, 0.35, 0.025, 0.30])
    colorbar = fig.colorbar(image, cax=cax, extend="both")
    colorbar.set_label(f"{analysis.upper()} value", fontsize=10, color=green)
    colorbar.ax.tick_params(labelsize=8)
    colorbar.outline.set_edgecolor(green)
    fig.text(0.835, 0.305, "No data is left blank", fontsize=7.5, color="#3B5646")

    # Scale bar (map units are metres). Work out how wide the map really is on the page.
    ax.apply_aspect()
    metres_per_page = (right - left) / ax.get_position().width
    target = (right - left) * 0.15
    power = 10 ** np.floor(np.log10(target))
    length = power * min((1, 2, 5, 10), key=lambda m: abs(m * power - target))
    bar_w, bar_h, bx, by = length / metres_per_page, 0.010, 0.82, 0.19
    fig.text(0.835 - 0.015, 0.235, "Scale", fontsize=11, fontweight="bold", color=green)
    for i, color in enumerate(("black", "white")):
        fig.patches.append(Rectangle((bx + i * bar_w / 2, by), bar_w / 2, bar_h,
                                     transform=fig.transFigure, facecolor=color,
                                     edgecolor="black", lw=0.8))
    unit = f"{length / 1000:g} km" if length >= 1000 else f"{length:g} m"
    fig.text(bx, by - 0.022, "0", fontsize=8, ha="center")
    fig.text(bx + bar_w, by - 0.022, unit, fontsize=8, ha="center")

    # Footer
    crs_text = profile["crs"].to_string() if profile.get("crs") is not None else "unknown"
    scene_text = f"Scene: {scene_name}   |   " if scene_name else ""
    fig.add_artist(plt.Line2D([0.04, 0.96], [0.075, 0.075], color="#A9DBC0", lw=1.5))
    fig.text(0.04, 0.05, f"{scene_text}CRS: {crs_text}", fontsize=8, color="#3B5646")
    fig.text(0.04, 0.028,
             f"Generated {datetime.now():%d %b %Y}",
             fontsize=8, color="#3B5646")

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"{analysis.upper()}_{sensor}_{year}"
    png_path, svg_path = folder / f"{stem}.png", folder / f"{stem}.svg"
    fig.savefig(png_path, dpi=200, facecolor="white")
    fig.savefig(svg_path, facecolor="white")
    plt.close(fig)
    return png_path, svg_path

def _usable(dn, sensor, offset):
    """True where a raw value gives a reflectance from 0 to 1, as read_raster keeps."""
    dn = dn.astype("float64")
    value = dn * 0.0000275 - 0.2 if sensor == "landsat" else (dn + offset) / 10000
    return (dn > 0) & (value >= 0) & (value <= 1)


def _old_s2(scene):
    """True for Sentinel-2 scenes older than processing baseline 04.00.

    Uses the scene name, then MTD_MSIL2A.xml. If neither gives the baseline,
    the newer format is assumed and a warning is shown.
    """
    scene = Path(scene)
    found = re.search(r"_N(\d{4})_", scene.name)
    if found:
        return int(found.group(1)) < 400
    folder = scene if scene.is_dir() else scene.parent
    for xml in folder.rglob("MTD_MSIL2A.xml"):
        found = re.search(r"<PROCESSING_BASELINE>(\d+)\.(\d+)<", xml.read_text(errors="ignore"))
        if found:
            return int(found.group(1)) < 4
    import warnings
    warnings.warn(f"Baseline unknown for {scene.name}; assuming 04.00 or later.")
    return False


def _load_on_grid(path, grid, resampling):
    """Reproject one file onto the common grid (0 means no data)."""
    crs, transform, size = grid
    with rasterio.open(path) as src:
        out = np.zeros(size, src.dtypes[0])
        reproject(rasterio.band(src, 1), out, src_nodata=src.nodata or 0,
                  dst_transform=transform, dst_crs=crs, dst_nodata=0,
                  resampling=resampling)
    return out


def _load_clear_scene(scene, sensor, needed, grid, inside):
    """Bands of one scene, with cloud, shadow and bad pixels removed.

    Sentinel-2 uses the SCL file, Landsat uses the QA_PIXEL file.
    Returns: (array of bands, boolean mask of clear pixels).
    """
    scene = Path(scene)
    if scene.is_dir():
        files = list(scene.rglob("*"))
    else:
        files = [p for p in scene.parent.iterdir()
                 if p.name.startswith(_scene_prefix(scene))]
    code = "_SCL" if sensor == "sentinel2" else "QA_PIXEL"
    masks = [p for p in files if code in p.name.upper()
             and p.suffix.lower() in SUPPORTED_EXTENSIONS]

    clear = inside.copy()
    if not masks:
        print(f"WARNING: no {code.strip('_')} file for {scene.name}; clouds NOT removed.")
    else:
        flags = _load_on_grid(masks[0], grid, Resampling.nearest)
        if sensor == "sentinel2":
            # no data, defective, cloud shadow, clouds, cirrus
            clear &= ~np.isin(flags, [0, 1, 3, 8, 9, 10])
        else:
            # bits: fill, dilated cloud, cirrus, cloud, cloud shadow
            clear &= (flags > 0) & ((flags & 0b11111) == 0)

    bands = np.zeros((len(needed), *inside.shape), "uint16")
    offset = 0 if _old_s2(scene) else -1000
    for i, name in enumerate(needed):
        band = _load_on_grid(get_band_file(scene, sensor, name), grid,
                             Resampling.bilinear)
        if sensor == "sentinel2" and _old_s2(scene):
            band[band > 0] += 1000  # match the newer offset
            offset = -1000
        value = band.astype("float32")
        value = value * 0.0000275 - 0.2 if sensor == "landsat" else (value + offset) / 10000
        clear &= (band > 0) & (value >= 0) & (value <= 1)
        bands[i] = band
    return bands, clear


def get_covering_bands(scenes, sensor, analysis, study_area, target_crs,
                       work_dir, min_coverage=90.0):
    """Prepare cloud-free clipped bands from as few scenes as possible.

    Returns: (dict of clipped band paths, list of scenes used, s2_offset).
    """
    usable = [s for s in scenes if verify_bands(s, sensor, analysis)[0]]
    if not usable:
        raise ValueError(f"No {sensor} scene has all the bands for {analysis.upper()}.")
    return mosaic_scenes(usable, sensor, INDEX_REQUIRED_BANDS[analysis],
                         study_area, target_crs, Path(work_dir), min_coverage)


def mosaic_scenes(scenes, sensor, needed, study_area, target_crs,
                  work_dir, min_coverage=90.0):
    """Cloud-mask, clip, match and mosaic scenes from the same year.

    The scene with the most clear pixels is the reference. If it is enough, it
    is used alone. Otherwise other scenes, closest date first, fill the gaps
    after being adjusted to match the reference where they overlap.

    Returns: (dict of band paths, list of scenes used, s2_offset).
    """
    from rasterio.features import geometry_mask
    from rasterio.transform import from_origin

    def date_of(scene):
        found = re.search(r"_(\d{8})(?=_|T\d{6})", Path(scene).name)
        if not found:
            raise ValueError(f"No date in the scene name: {Path(scene).name}. "
                             "Keep the original folder or file name.")
        return datetime.strptime(found.group(1), "%Y%m%d")

    # One grid for every band and scene, at the finest band resolution.
    resolutions = []
    for name in needed:
        with rasterio.open(get_band_file(scenes[0], sensor, name)) as src:
            resolutions.append(src.res[0])
    res = min(resolutions)
    shapes = study_area.to_crs(target_crs).geometry
    left, bottom, right, top = shapes.total_bounds
    size = int(np.ceil((top - bottom) / res)), int(np.ceil((right - left) / res))
    transform = from_origin(left, top, res, res)
    grid = (target_crs, transform, size)
    inside = geometry_mask(shapes, size, transform, invert=True)

    for scene in scenes:
        date_of(scene)  # fail early on a name without a date

    # Load each scene once and keep it on disk in the work folder.
    scores, cache = {}, {}
    for number, scene in enumerate(scenes):
        bands, clear = _load_clear_scene(scene, sensor, needed, grid, inside)
        cache[scene] = work_dir / f"scene_{number}.npz"
        np.savez(cache[scene], bands=bands, clear=clear)
        scores[scene] = clear.sum()

    reference = max(scores, key=scores.get)
    others = sorted(
        (s for s in scenes if s != reference and scores[s] > 0
         and date_of(s).year == date_of(reference).year),
        key=lambda s: abs((date_of(s) - date_of(reference)).days),
    )

    mosaic = np.zeros((len(needed), *size), "uint16")
    filled = np.zeros(size, bool)
    used, coverage = [], 0.0
    for scene in [reference] + others:
        with np.load(cache[scene]) as saved:
            bands, clear = saved["bands"], saved["clear"]
        new = clear & ~filled
        if not new.any():
            continue
        # Match this scene to the mosaic using the pixels both can see.
        overlap = clear & filled
        matched = overlap.sum() >= 100
        if used and not matched:
            print(f"WARNING: {Path(scene).name} could not be matched; check for seams.")
        for i in range(len(needed)):
            values = bands[i][new].astype("int32")
            if matched:
                values += int(np.median(mosaic[i][overlap].astype("int32")
                                        - bands[i][overlap]))
            mosaic[i][new] = np.clip(values, 1, 65535)
        filled |= new
        used.append(scene)
        coverage = 100 * filled.sum() / inside.sum()
        if coverage >= min_coverage:
            break

    if coverage < min_coverage:
        raise ValueError(f"Clear {sensor} pixels cover only {coverage:.1f}% of the study area "
                         f"({min_coverage}% needed). Add clearer scenes from the same year.")

    paths = {name: work_dir / f"{name}_clipped.tif" for name in needed}
    for i, name in enumerate(needed):
        with rasterio.open(paths[name], "w", driver="GTiff", dtype="uint16", count=1,
                           nodata=0, crs=target_crs, transform=transform,
                           height=size[0], width=size[1]) as dst:
            dst.write(mosaic[i], 1)
    return paths, used, -1000

# ======================================================================
# FUNCTION INDEX: every function that belongs in tools.py
# Pick one, find its Task ID in the tracker, and build it.
# ======================================================================
# Task  Function                   What it does
# T10   detect_sensor              Tell Landsat from Sentinel-2
# T11   get_acquisition_year       Read the acquisition year of an image
# T12   find_image_files           List the images or scenes inside one sensor folder
# T13   list_available_years       Work out which years can be processed for each sensor
# T14   get_band_file              Find the file for one band of one scene
# T15   verify_bands               Check the required bands exist before processing starts
# T16   read_raster                Read a raster band into an array
# T17   write_raster               Save an array as a GeoTIFF
# T19   load_study_area            Load the study area boundary
# T20   get_target_crs             Choose the projected CRS used for all processing
# T21   reproject_raster           Move a raster to the target projected CRS
# T22   clip_raster                Trim a raster to the study area boundary
# T23   normalized_difference      Shared helper: (a - b) / (a + b) for any normalized index
# T24   calc_ndvi                  Normalized Difference Vegetation Index
# T25   calc_ndwi                  Normalized Difference Water Index
# T26   calc_mndwi                 Modified Normalized Difference Water Index
# T27   calc_evi                   Enhanced Vegetation Index
# T28   calc_savi                  Soil Adjusted Vegetation Index
# T29   calc_ndbi                  Normalized Difference Built-up Index
# T30   calc_nbr                   Normalized Burn Ratio
# T31   run_index                  Pick and run the right index function
# T32   make_output_folder         Create the output folder for one result
# T33   save_index_raster          Name and save the final index file
# T34   setup_logging              Start the log file for this run
# T35   build_processing_report    Write the processing report for a run
# T40   check_crs_and_extent       Check CRS and extent match the study area
# T41   check_nodata_and_nan       Check the share of nodata, NaN and inf cells
# T42   check_value_range          Check index values fall in the expected range
# T47   run_quality_checks         Run all checks and return one pass/fail result
# T48   write_check_report         Save the quality check report
# T49   align_rasters              Put the Landsat and Sentinel-2 results on the same grid
# T50   compare_stats              Measure how much the two results agree
# T51   threshold_match            Match the comparison numbers against the thresholds
# T55   write_comparison_report    Save the Landsat vs Sentinel-2 comparison report
