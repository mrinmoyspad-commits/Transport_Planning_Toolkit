# OSM Road Network Processing

## Script
[OSM_Road_Extraction.py](OSM_Road_Extraction.py)

## Purpose
Processes a selected QGIS road network layer to improve network topology. The workflow snaps road geometries, repairs invalid geometries, splits roads at intersections, removes duplicate geometries and exports a cleaned GeoPackage layer.

## Requirements
- QGIS with the Processing framework available
- A projected coordinate reference system with map units appropriate for the snapping tolerance

## Inputs
- Select the road network line layer in the QGIS Layers panel before running the script.

## Configurable settings
- `OUTPUT_FOLDER`: destination folder for the output GeoPackage.
- `OUTPUT_FILE`: output file name.
- `OUTPUT_LAYER_NAME`: output layer name.
- `SNAP_TOLERANCE`: snapping tolerance in map units (the supplied script uses 5.0).

## Output
A GeoPackage containing the repaired road network, named `JADA_Road_Network_Topology_Repaired.gpkg` by default.

## Run
Open QGIS, select the input road layer, open the QGIS Python Console, and run the script. Review the configured output path and snapping tolerance before execution.
