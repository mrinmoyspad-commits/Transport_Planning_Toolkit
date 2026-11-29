# GIS Tools

Scripts and utilities for automating GIS workflows, particularly within QGIS and spatial data processing.

## Tool Index

| Tool | Description | Status |
|---|---|---|
| [**TAZ_Delineation.py**](TAZ_Delineation.py) | Interactive workflow for delineating road-separated population pieces from ward boundaries, building footprints and road layers, with optional exclusions and population allocation. | Available |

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

## TAZ_Delineation

**Filename:** `TAZ_Delineation.py`

**Purpose:** Generate road-separated polygon pieces within ward boundaries and allocate ward population using building-area weighting.

**Typical inputs:** Ward boundaries, building footprints, road network, and optional exclusion areas.

**Output:** `Road_Separated_Pieces` layer in a GeoPackage.

**Usage:** Open QGIS, select or load the required input layers as described in the script, then run the script in the QGIS Python Console.

