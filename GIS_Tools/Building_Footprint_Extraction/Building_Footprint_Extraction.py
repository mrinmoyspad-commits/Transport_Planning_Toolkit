import os
import gzip
import json

from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsFeature,
    QgsGeometry,
    QgsField,
    QgsVectorFileWriter,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsWkbTypes,
    QgsJsonUtils,
    QgsFields
)

from qgis.PyQt.QtCore import QVariant

# =====================================================
# 1. SETTINGS
# =====================================================

DATA_FOLDER = r"D:\D_Mrinmoy\Gujarat\Others\Microsoft_Building Data"

INPUT_FILE = os.path.join(
    DATA_FOLDER,
    "Microsoft_Buildings_123122233.csv.gz"
)

# NEW OUTPUT FILE
OUTPUT_FILE = os.path.join(
    DATA_FOLDER,
    "Microsoft_Buildings_Clipped_V2.gpkg"
)

BATCH_SIZE = 1000

# =====================================================
# 2. CHECK INPUT FILE
# =====================================================

if not os.path.exists(INPUT_FILE):
    raise Exception("Microsoft compressed CSV not found: " + INPUT_FILE)

print("Input file found.")

# =====================================================
# 3. GET STUDY AREA
# =====================================================

boundary_layer = iface.activeLayer()

if boundary_layer is None:
    raise Exception("Please select your study area boundary.")

if boundary_layer.geometryType() != QgsWkbTypes.PolygonGeometry:
    raise Exception("Selected layer must be a polygon layer.")

if boundary_layer.featureCount() == 0:
    raise Exception("Study area layer contains no features.")

print("\nStudy area:", boundary_layer.name())
print("Boundary features:", boundary_layer.featureCount())
print("Boundary CRS:", boundary_layer.crs().authid())

# =====================================================
# 4. PREPARE STUDY AREA GEOMETRY
# =====================================================

wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")

to_wgs84 = QgsCoordinateTransform(
    boundary_layer.crs(),
    wgs84,
    QgsProject.instance()
)

to_output = QgsCoordinateTransform(
    wgs84,
    boundary_layer.crs(),
    QgsProject.instance()
)

boundary_geometries = []

for feature in boundary_layer.getFeatures():

    geom = QgsGeometry(feature.geometry())

    if geom.isEmpty():
        continue

    if not geom.isGeosValid():
        geom = geom.makeValid()

    geom.transform(to_wgs84)

    boundary_geometries.append(geom)

if not boundary_geometries:
    raise Exception("No valid boundary geometries found.")

study_area = QgsGeometry.unaryUnion(boundary_geometries)

if study_area.isEmpty():
    raise Exception("Study area geometry is empty.")

print("Study boundary prepared successfully.")

# =====================================================
# 5. CREATE OUTPUT MEMORY LAYER
# =====================================================

output_layer = QgsVectorLayer(
    "MultiPolygon?crs=EPSG:4326",
    "Microsoft Buildings",
    "memory"
)

provider = output_layer.dataProvider()

provider.addAttributes([
    QgsField("building_id", QVariant.Int),
    QgsField("height", QVariant.Double),
    QgsField("confidence", QVariant.Double)
])

output_layer.updateFields()

# =====================================================
# 6. PROCESS MICROSOFT GEOJSONL DATA
# =====================================================

total = 0
parsed = 0
intersecting = 0
saved = 0

parse_errors = 0
geometry_errors = 0

batch = []

fields = QgsFields()

print("\nStarting Microsoft building extraction...")

with gzip.open(INPUT_FILE, "rt", encoding="utf-8") as file:

    for line in file:

        if not line.strip():
            continue

        total += 1

        try:

            record = json.loads(line)

            # GeoJSON conversion compatible with QGIS 3.40
            features = QgsJsonUtils.stringToFeatureList(
                json.dumps(record),
                fields
            )

            if not features:
                parse_errors += 1
                continue

            geom = features[0].geometry()

            if geom.isNull() or geom.isEmpty():
                geometry_errors += 1
                continue

            if not geom.isGeosValid():
                geom = geom.makeValid()

            if geom.isEmpty():
                geometry_errors += 1
                continue

            parsed += 1

            # Check spatial intersection
            if not geom.intersects(study_area):
                continue

            intersecting += 1

            # Clip to study area
            clipped = geom.intersection(study_area)

            if clipped.isEmpty():
                continue

            if clipped.type() != QgsWkbTypes.PolygonGeometry:
                geometry_errors += 1
                continue

            # Ensure MultiPolygon output
            clipped.convertToMultiType()

            # Transform to study area CRS
            clipped.transform(to_output)

            properties = record.get("properties", {})

            height = properties.get("height")
            confidence = properties.get("confidence")

            output_feature = QgsFeature(output_layer.fields())

            output_feature.setGeometry(clipped)

            output_feature.setAttributes([
                total,
                height,
                confidence
            ])

            batch.append(output_feature)
            saved += 1

            # Insert in batches
            if len(batch) >= BATCH_SIZE:

                result = provider.addFeatures(batch)

                if not result[0]:
                    raise Exception(
                        "Memory layer batch insertion failed."
                    )

                batch = []

        except Exception as e:

            if isinstance(e, json.JSONDecodeError):
                parse_errors += 1
            else:
                geometry_errors += 1

            if parse_errors + geometry_errors <= 10:
                print("Record error:", total, str(e))

        # Progress reporting
        if total % 10000 == 0:

            print(
                "Processed:", total,
                "| Parsed:", parsed,
                "| Intersecting:", intersecting,
                "| Saved:", saved
            )

# Insert remaining features
if batch:

    result = provider.addFeatures(batch)

    if not result[0]:
        raise Exception("Final batch insertion failed.")

output_layer.updateExtents()

# =====================================================
# 7. EXPORT TO NEW GEOPACKAGE
# =====================================================

if os.path.exists(OUTPUT_FILE):
    raise Exception(
        "The new output file already exists. "
        "Change the V2 filename before running again."
    )

options = QgsVectorFileWriter.SaveVectorOptions()

options.driverName = "GPKG"
options.fileEncoding = "UTF-8"
options.layerName = "Microsoft_Buildings"

options.actionOnExistingFile = (
    QgsVectorFileWriter.CreateOrOverwriteFile
)

result = QgsVectorFileWriter.writeAsVectorFormatV3(
    output_layer,
    OUTPUT_FILE,
    QgsProject.instance().transformContext(),
    options
)

if result[0] != QgsVectorFileWriter.NoError:
    raise Exception(
        "GeoPackage export failed: " + str(result)
    )

# =====================================================
# 8. VERIFY OUTPUT
# =====================================================

final_layer = QgsVectorLayer(
    OUTPUT_FILE + "|layername=Microsoft_Buildings",
    "Microsoft Building Footprints V2",
    "ogr"
)

if not final_layer.isValid():
    raise Exception("Output GeoPackage is invalid.")

if final_layer.featureCount() != saved:
    raise Exception(
        "Feature count mismatch. Expected: "
        + str(saved)
        + ", Found: "
        + str(final_layer.featureCount())
    )

QgsProject.instance().addMapLayer(final_layer)

# =====================================================
# 9. FINAL REPORT
# =====================================================

print("\n========================================")
print("MICROSOFT BUILDING EXTRACTION COMPLETED")
print("========================================")

print("Total records:", total)
print("Successfully parsed:", parsed)
print("Intersecting boundary:", intersecting)
print("Saved buildings:", saved)

print("Parsing errors:", parse_errors)
print("Geometry errors:", geometry_errors)

print("Final GeoPackage features:", final_layer.featureCount())

print("\nOutput file:")
print(OUTPUT_FILE)

print("Output CRS:", final_layer.crs().authid())

print("========================================")
