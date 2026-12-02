# Population Distribution and Road-Separated Zoning

## Script
[Population_Distribution.py](Population_Distribution.py)

## Purpose
Creates road-separated polygon pieces within ward boundaries and allocates ward population to those pieces using eligible building footprint area as the weighting basis. The workflow supports optional PSP/GIDC exclusions and configurable road buffers.

## Inputs
- Ward polygon layer with ward ID and population fields
- Building footprint polygon layer with a ward ID field
- Road network layer with road classification field
- Optional PSP/GIDC exclusion polygon layer

## Configurable settings
The script provides an interactive QGIS dialog for selecting layers and fields, setting grid size, configuring primary/secondary/tertiary road buffer widths, enabling road separation and exclusions, and choosing the output GeoPackage.

## Output
A GeoPackage layer named `Road_Separated_Pieces`, with piece, grid, ward, building-area and allocated-population attributes.

## Run
Run the script in the QGIS Python Console. Select the required layers and fields in the dialog, review the grid and road-buffer settings, and choose the output path.

## Notes
- The script is intended for QGIS 3.40+.
- Grid size and road-buffer widths are expressed in map units. Use a suitable projected CRS and verify its units before processing.
- Review the population validation output by ward after processing.
