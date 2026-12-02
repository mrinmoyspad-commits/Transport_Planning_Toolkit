# Excel-to-QGIS Attribute Lookup

## Script
[V_Lookup.py](V_Lookup.py)

## Purpose
Transfers values from an Excel table into a QGIS layer by matching a key field. The script reads tab-separated table data copied to the system clipboard, lets the user choose the Excel lookup and return columns, and then choose the matching and target fields in QGIS.

## Requirements
- QGIS and its Python environment
- Excel or another spreadsheet application
- Clipboard access

## Inputs
- Copy the Excel table, including its header row, to the clipboard.
- Select the target vector layer in QGIS.

## Workflow
1. Select the Excel key column.
2. Select the Excel return column.
3. Select the matching field in QGIS.
4. Select the QGIS field to update.
5. Confirm whether to update selected features or all features.

Matching is case-insensitive and ignores leading/trailing whitespace. For duplicate Excel keys, the last occurrence is used.

## Important
The script leaves the QGIS layer in edit mode after updating attributes. Save the layer edits in QGIS to make the changes permanent.

## Run
Copy the Excel table, select the QGIS layer, and run the script in the QGIS Python Console.
