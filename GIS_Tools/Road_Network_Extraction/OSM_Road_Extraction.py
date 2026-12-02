import os
import traceback

from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsFeature,
    QgsFields,
    QgsWkbTypes,
    QgsVectorFileWriter
)

import processing


# =========================================================
# 1. SETTINGS
# =========================================================

# Use the currently selected road network layer
input_layer = iface.activeLayer()

# Output folder
OUTPUT_FOLDER = r"D:\D_Mrinmoy\Gujarat\Others\Network Script"

# Output file
OUTPUT_FILE = os.path.join(
    OUTPUT_FOLDER,
    "JADA_Road_Network_Topology_Repaired.gpkg"
)

# Output layer name
OUTPUT_LAYER_NAME = "JADA_Road_Network_Repaired"

# Snapping tolerance in map units (metres for EPSG:32642)
SNAP_TOLERANCE = 5.0

# =========================================================
# 2. VALIDATE INPUT
# =========================================================

if input_layer is None:
    raise Exception("Please select your road network layer first.")

if not isinstance(input_layer, QgsVectorLayer):
    raise Exception("The selected layer is not a vector layer.")

if input_layer.geometryType() != QgsWkbTypes.LineGeometry:
    raise Exception("The selected layer must be a line layer.")

if input_layer.featureCount() == 0:
    raise Exception("The selected road layer contains no features.")

print("Input layer:", input_layer.name())
print("Feature count:", input_layer.featureCount())
print("CRS:", input_layer.crs().authid())


# =========================================================
# 3. REMOVE PREVIOUS OUTPUT IF LOADED
# =========================================================

project = QgsProject.instance()

for lyr in list(project.mapLayers().values()):
    if lyr.name() == OUTPUT_LAYER_NAME:
        project.removeMapLayer(lyr.id())

if os.path.exists(OUTPUT_FILE):
    try:
        os.remove(OUTPUT_FILE)
        print("Previous output file removed.")
    except Exception as e:
        raise Exception(
            "Cannot overwrite the previous output file. "
            "Close any application using it or change OUTPUT_FILE.\n"
            + str(e)
        )


# =========================================================
# 4. SNAP ROAD GEOMETRIES
# =========================================================

print("\nStep 1: Snapping road geometries...")

snap_result = processing.run(
    "native:snapgeometries",
    {
        "INPUT": input_layer,
        "REFERENCE_LAYER": input_layer,
        "TOLERANCE": SNAP_TOLERANCE,
        "BEHAVIOR": 5,
        "OUTPUT": "memory:"
    }
)

snapped_layer = snap_result["OUTPUT"]

print("Snapping completed.")
print("Features:", snapped_layer.featureCount())


# =========================================================
# 5. REPAIR INVALID GEOMETRIES
# =========================================================

print("\nStep 2: Repairing geometries...")

fix_result_1 = processing.run(
    "native:fixgeometries",
    {
        "INPUT": snapped_layer,
        "METHOD": 1,
        "OUTPUT": "memory:"
    }
)

fixed_layer_1 = fix_result_1["OUTPUT"]

print("First geometry repair completed.")
print("Features:", fixed_layer_1.featureCount())


# =========================================================
# 6. SPLIT ROADS AT INTERSECTIONS
# =========================================================

print("\nStep 3: Splitting roads at intersections...")

split_result = processing.run(
    "native:splitwithlines",
    {
        "INPUT": fixed_layer_1,
        "LINES": fixed_layer_1,
        "OUTPUT": "memory:"
    }
)

split_layer = split_result["OUTPUT"]

print("Road splitting completed.")
print("Features:", split_layer.featureCount())


# =========================================================
# 7. REPAIR GEOMETRIES AFTER SPLITTING
# =========================================================

print("\nStep 4: Repairing geometries after splitting...")

fix_result_2 = processing.run(
    "native:fixgeometries",
    {
        "INPUT": split_layer,
        "METHOD": 1,
        "OUTPUT": "memory:"
    }
)

fixed_layer_2 = fix_result_2["OUTPUT"]

print("Second geometry repair completed.")
print("Features:", fixed_layer_2.featureCount())


# =========================================================
# 8. REMOVE DUPLICATE GEOMETRIES
# =========================================================

print("\nStep 5: Removing duplicate geometries...")

duplicate_result = processing.run(
    "native:deleteduplicategeometries",
    {
        "INPUT": fixed_layer_2,
        "OUTPUT": "memory:"
    }
)

clean_layer = duplicate_result["OUTPUT"]

print("Duplicate geometry removal completed.")
print("Final processing feature count:", clean_layer.featureCount())


# =========================================================
# 9. CREATE A FRESH MEMORY LAYER
#    IMPORTANT: DO NOT COPY THE ORIGINAL FID FIELD
# =========================================================

print("\nStep 6: Preparing a fresh output layer...")

crs_authid = clean_layer.crs().authid()

# Create a compatible multi-line geometry type
output_wkb_type = QgsWkbTypes.multiType(clean_layer.wkbType())
geometry_name = QgsWkbTypes.displayString(output_wkb_type)

memory_uri = geometry_name + "?crs=" + crs_authid

output_layer = QgsVectorLayer(
    memory_uri,
    OUTPUT_LAYER_NAME,
    "memory"
)

if not output_layer.isValid():
    raise Exception(
        "Could not create the fresh memory output layer. "
        "Geometry type: " + geometry_name
    )

provider = output_layer.dataProvider()

# Copy fields except fid
source_fields = clean_layer.fields()
fields_to_copy = []

for field in source_fields:
    if field.name().lower() != "fid":
        fields_to_copy.append(field)

provider.addAttributes(fields_to_copy)
output_layer.updateFields()

# Map source field indexes to output field indexes
source_indexes = []

for field in fields_to_copy:
    source_indexes.append(
        source_fields.indexFromName(field.name())
    )

# Copy features without their original feature IDs
new_features = []

for source_feature in clean_layer.getFeatures():

    new_feature = QgsFeature(output_layer.fields())

    geom = source_feature.geometry()

    if geom is None or geom.isEmpty():
        continue

    new_feature.setGeometry(geom)

    attributes = []

    for source_index in source_indexes:
        attributes.append(source_feature.attributes()[source_index])

    new_feature.setAttributes(attributes)

    new_features.append(new_feature)

# Add features to the fresh memory layer
success, added_features = provider.addFeatures(new_features)

if not success:
    raise Exception("Could not add features to the fresh memory layer.")

output_layer.updateExtents()

print("Fresh output layer created.")
print("Features copied:", output_layer.featureCount())
print("Fields:", [f.name() for f in output_layer.fields()])


# =========================================================
# 10. EXPORT TO GEOPACKAGE
# =========================================================

print("\nStep 7: Exporting final road network...")

options = QgsVectorFileWriter.SaveVectorOptions()

options.driverName = "GPKG"
options.layerName = OUTPUT_LAYER_NAME
options.actionOnExistingFile = (
    QgsVectorFileWriter.CreateOrOverwriteFile
)

result = QgsVectorFileWriter.writeAsVectorFormatV3(
    output_layer,
    OUTPUT_FILE,
    project.transformContext(),
    options
)

error_code = result[0]

if error_code != QgsVectorFileWriter.NoError:
    error_message = result[3] if len(result) > 3 else str(result)

    raise Exception(
        "GeoPackage export failed.\n" + str(error_message)
    )

print("GeoPackage export successful.")
print("Output:", OUTPUT_FILE)


# =========================================================
# 11. LOAD FINAL LAYER INTO QGIS
# =========================================================

final_layer = QgsVectorLayer(
    OUTPUT_FILE + "|layername=" + OUTPUT_LAYER_NAME,
    OUTPUT_LAYER_NAME,
    "ogr"
)

if not final_layer.isValid():
    raise Exception(
        "The GeoPackage was created, but QGIS could not load it."
    )

project.addMapLayer(final_layer)

print("\n==============================================")
print("TOPOLOGY REPAIR COMPLETED")
print("==============================================")
print("Input features:", input_layer.featureCount())
print("Output features:", final_layer.featureCount())
print("Output CRS:", final_layer.crs().authid())
print("Output file:", OUTPUT_FILE)
print("==============================================")
