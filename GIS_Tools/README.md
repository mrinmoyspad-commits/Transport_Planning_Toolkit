# GIS Tools

Scripts and utilities for automating GIS workflows, particularly within QGIS and spatial data processing.

## Tool Index

| Tool | Description | Status |
|---|---|---|
| [**TAZ_Delineation.py**](TAZ_Delineation.py) | Interactive workflow for delineating road-separated population pieces from ward boundaries, building footprints and road layers, with optional exclusions and population allocation. | Available |
| [**Population Distribution**](Population_Distribution/README.md) | Creates road-separated pieces and distributes ward population using eligible building footprint area. | Available |
| [**OSM Road Network Extraction**](Road_Network_Extraction/README.md) | Snaps, repairs, splits and removes duplicate road geometries to prepare a cleaner road network. | Available |
| [**Excel–QGIS VLOOKUP**](Excel_QGIS_Lookup/README.md) | Transfers values from a copied Excel table into a QGIS attribute field using selectable matching and target fields. | Available |
| [**Building Footprint Extraction**](Building_Footprint_Extraction/README.md) | Clips Microsoft building footprints to a selected study-area boundary and exports a GeoPackage. | Available |

## Folder Structure

```
GIS_Tools/
├── README.md
├── TAZ_Delineation.py
├── Population_Distribution/
│   ├── README.md
│   └── Population_Distribution.py
├── Road_Network_Extraction/
│   ├── README.md
│   └── OSM_Road_Extraction.py
├── Excel_QGIS_Lookup/
│   ├── README.md
│   └── V_Lookup.py
└── Building_Footprint_Extraction/
    ├── README.md
    └── Building_Footprint_Extraction.py
```

## Workflows

- GIS data preparation and cleaning.
- Road network extraction and topology processing.
- Building footprint extraction and clipping.
- Zoning and population distribution workflows.
- Excel-to-QGIS attribute transfer.
- Spatial analysis and layer manipulation.
- QGIS symbology and map-related automation.

## Running QGIS Scripts

Scripts intended for the QGIS Python Console should be run from within QGIS unless a tool specifies otherwise. Read the README inside each tool folder for its inputs, configurable settings, outputs and usage notes.

## General Requirements

Requirements vary by script. Common dependencies include QGIS and its Python environment; some workflows also use the QGIS Processing framework. Check each tool's documentation before running it.
