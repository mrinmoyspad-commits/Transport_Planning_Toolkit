# Automation Tools

A centralized collection of scripts and utilities for automating repetitive workflows across GIS, transport planning, scheduling, presentation development, data processing, and related tasks.

## Tool Categories

| Category | Purpose | Index |
|---|---|---|
| GIS Tools | QGIS automation, spatial analysis, network processing, zoning and GIS workflows | [GIS_Tools](GIS_Tools/README.md) |
| Scheduling Tools | Public transport route scheduling, timetable development and fleet allocation | [Scheduling_Tools](Scheduling_Tools/README.md) |
| PowerPoint Automation | Slide creation, sorting, merging and formatting automation | [PPT_Automation](PPT_Automation/README.md) |
| Data Processing | Excel/CSV cleaning, transformation and validation | [Data_Processing](Data_Processing/README.md) |
| Other Tools | General-purpose and miscellaneous automation | [Other_Tools](Other_Tools/README.md) |

## Repository Structure

```
Automation-Tools/
├── README.md
├── GIS_Tools/
│   ├── README.md
│   └── [GIS scripts]
├── Scheduling_Tools/
│   ├── README.md
│   └── [Scheduling scripts]
├── PPT_Automation/
│   ├── README.md
│   └── [Presentation scripts]
├── Data_Processing/
│   ├── README.md
│   └── [Data-processing scripts]
└── Other_Tools/
    ├── README.md
    └── [Other scripts]
```

## Naming and Documentation Convention

- Use descriptive filenames in **PascalCase** or clear **snake_case**; avoid generic names such as `script1.py`.
- Include a README or usage section for each substantial tool.
- Document QGIS version, dependencies, input layers/files, configurable settings, outputs, and run instructions.
- Keep each script in the category folder that best fits its primary purpose.
- Update the relevant category README when adding a tool.

## Adding a Tool

1. Upload the script to the relevant folder.
2. Add it to that folder's tool index.
3. Include usage notes and dependencies.
4. If the tool is useful across categories, add a link in this main README.

This repository is intended to grow into a reusable toolbox of practical automation scripts.
