# GIS Tools

Scripts and utilities for automating GIS workflows, particularly within QGIS and spatial data processing.

## Tool Index

| Tool | Description | Status |
|---|---|---|
| **TAZ_Delineation.py** | Interactive workflow for delineating road-separated population pieces from ward boundaries, building footprints and road layers, with optional exclusions and population allocation. | Upload pending |

## Workflows

- GIS data preparation and cleaning.
- Road network extraction and processing.
- Building footprint processing.
- Zoning and population distribution workflows.
- Spatial analysis and layer manipulation.
- QGIS symbology and map-related automation.

## Running QGIS Scripts

Scripts intended for the QGIS Python Console should be run from within QGIS unless a tool specifies otherwise.

## Requirements

Requirements vary by script. Common dependencies include QGIS and its Python environment, and occasionally additional Python libraries.

## Script Documentation Checklist

Each script should ideally document:

- Purpose and method.
- QGIS version and dependencies.
- Required input layers and fields.
- Configurable settings.
- Output files and layers.
- Step-by-step run instructions.
- Known limitations or validation checks.

## TAZ_Delineation

**Filename:** `TAZ_Delineation.py`

**Purpose:** Generate road-separated polygon pieces within ward boundaries and allocate ward population using building-area weighting.

**Typical inputs:** Ward boundaries, building footprints, road network, and optional exclusion areas.

**Output:** `Road_Separated_Pieces` layer in a GeoPackage.

**Note:** The script file itself still needs to be uploaded to this folder. This index entry documents the tool but does not mean the script has been committed.
