# Microsoft Building Footprint Extraction

## Script
[Building_Footprint_Extraction.py](Building_Footprint_Extraction.py)

## Purpose
Reads Microsoft building footprint GeoJSON records from a compressed `.csv.gz` file, clips the building geometries to the selected study-area boundary, retains height and confidence attributes, and exports the result to a GeoPackage.

## Requirements
- QGIS 3.40 or compatible QGIS version with the referenced QGIS APIs
- Microsoft building dataset in the expected compressed GeoJSON-lines format
- A polygon study-area layer loaded in QGIS

## Inputs
- Select the study-area polygon layer as the active layer.
- The script expects the compressed input file to be available at the configured `DATA_FOLDER` and `INPUT_FILE` paths.

## Configurable settings
- `DATA_FOLDER`: folder containing the compressed building dataset.
- `INPUT_FILE`: source compressed file.
- `OUTPUT_FILE`: output GeoPackage path.
- `BATCH_SIZE`: number of features inserted per batch.

## Output
A GeoPackage layer named `Microsoft_Buildings`, containing building geometry and the `building_id`, `height` and `confidence` attributes.

## Run
Set the input and output paths, select the study-area polygon layer in QGIS, and run the script in the QGIS Python Console.

## Note
The script uses the selected boundary's CRS for the exported layer. Check the source dataset and CRS assumptions before using the output for measurement or analysis.
