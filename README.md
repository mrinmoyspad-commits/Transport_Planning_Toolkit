# Transport Planning Toolkit

A growing collection of practical scripts, utilities and workflows for **transport planning, GIS, public transport scheduling, modelling, data processing and reporting**.

The toolkit focuses on automating repetitive tasks and making common transport-planning workflows easier to reproduce.

---

## Browse the Toolkit

| Category | What you'll find | Documentation |
|---|---|---|
| 🗺️ **GIS Tools** | QGIS automation, spatial analysis, network processing and zoning | [Explore GIS Tools](GIS_Tools/README.md) |
| 🚌 **Scheduling Tools** | Timetable development, fleet allocation, headway and operational scheduling | [Explore Scheduling Tools](Scheduling_Tools/README.md) |
| 🚦 **Transport Planning** | Demand analysis, route/network planning and service-planning workflows | [Explore Transport Planning](Transport_Planning/README.md) |
| 📊 **Modelling Tools** | Transport modelling workflows and model-support utilities, including VISUM | [Explore Modelling Tools](Modelling_Tools/README.md) |
| 📽️ **PowerPoint Automation** | Automated slide creation, sorting, merging and formatting | [Explore PPT Automation](PPT_Automation/README.md) |
| 🧹 **Data Processing** | Data cleaning, conversion, transformation and validation | [Explore Data Processing](Data_Processing/README.md) |
| 🧰 **Other Tools** | Miscellaneous utilities and workflows | [Explore Other Tools](Other_Tools/README.md) |

---

## Featured Tool

### [TAZ Delineation – Road-Separated Population Pieces](GIS_Tools/TAZ_Delineation.py)

A QGIS script designed to create smaller, road-separated spatial units from ward boundaries using building footprints, roads and optional exclusion areas, with population allocation based on building-area weighting.

- **Platform:** QGIS (Python Console)
- **Purpose:** GIS zoning and population allocation
- **Output:** GeoPackage layer of road-separated pieces
- **Documentation:** [GIS Tools README](GIS_Tools/README.md)

---

## Repository Structure

```
Transport_Planning_Toolkit/
├── README.md
├── GIS_Tools/
│   ├── README.md
│   └── TAZ_Delineation.py
├── Scheduling_Tools/
│   └── README.md
├── Transport_Planning/
│   └── README.md
├── Modelling_Tools/
│   └── README.md
├── PPT_Automation/
│   └── README.md
├── Data_Processing/
│   └── README.md
└── Other_Tools/
    └── README.md
```

---

## Using the Tools

Each tool may have its own software requirements and instructions. Before running a script:

1. Open the relevant category README.
2. Check the required software, inputs and configurable parameters.
3. Follow the tool-specific instructions.
4. Run the tool on a copy of your data first and review the outputs.

Scripts that are designed for QGIS should generally be run through the QGIS Python Console unless their documentation states otherwise.

---

## Documentation Convention

Tool documentation should, where applicable, describe:

- **Purpose** – what the tool does.
- **Software and version** – required environment.
- **Inputs** – required datasets or files.
- **Settings** – parameters users can modify.
- **Outputs** – files, layers or results generated.
- **Instructions** – how to run the tool.
- **Limitations** – known constraints or assumptions.

---

## Adding or Improving a Tool

1. Place the tool in the appropriate category folder.
2. Use a descriptive filename.
3. Add or update the category README.
4. Document requirements, inputs, settings, outputs and run instructions.
5. Add a link to this landing page when the tool is particularly useful or noteworthy.

---

## Disclaimer

These tools are shared for practical use, adaptation and learning. Review scripts, assumptions and generated outputs before applying them to project work or decision-making. Results depend on the quality and suitability of the input data.

---

This repository is intended to grow into a reusable, community-accessible toolbox for practical transport-planning workflows.
