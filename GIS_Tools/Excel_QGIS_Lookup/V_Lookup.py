from qgis.core import QgsProject
from qgis.PyQt.QtWidgets import (
    QInputDialog, QMessageBox
)
from qgis.PyQt.QtGui import QGuiApplication
from qgis.PyQt.QtCore import QVariant
import csv
import io

# =========================================================
# 1. ACTIVE LAYER
# =========================================================

layer = iface.activeLayer()

if not layer:
    QMessageBox.warning(None, "Error", "Select a QGIS layer first.")
    raise Exception("No active layer.")

# =========================================================
# 2. READ EXCEL CLIPBOARD
# =========================================================

clipboard_text = QGuiApplication.clipboard().text()

if not clipboard_text.strip():
    QMessageBox.warning(
        None,
        "Clipboard Error",
        "Clipboard is empty.\n\nCopy your Excel table first."
    )
    raise Exception("Clipboard empty.")

# Parse Excel copied data (tab-separated)
excel_data = list(csv.reader(io.StringIO(clipboard_text), delimiter='\t'))

if len(excel_data) < 2:
    QMessageBox.warning(
        None,
        "Error",
        "Clipboard must contain a header row and data."
    )
    raise Exception("Insufficient Excel data.")

# =========================================================
# 3. EXCEL HEADERS AND DATA
# =========================================================

excel_headers = [h.strip() for h in excel_data[0]]

excel_rows = excel_data[1:]

# Remove completely blank rows
excel_rows = [
    row for row in excel_rows
    if any(cell.strip() for cell in row)
]

# Ensure rows are consistent
excel_rows = [
    row + [''] * (len(excel_headers) - len(row))
    if len(row) < len(excel_headers)
    else row[:len(excel_headers)]
    for row in excel_rows
]

# =========================================================
# 4. SELECT EXCEL LOOKUP COLUMN
# =========================================================

excel_key_column, ok = QInputDialog.getItem(
    None,
    "Excel Lookup Column",
    "Select the matching ID column from Excel:",
    excel_headers,
    0,
    False
)

if not ok:
    raise Exception("Excel lookup column selection cancelled.")

excel_key_index = excel_headers.index(excel_key_column)

# =========================================================
# 5. SELECT EXCEL RETURN COLUMN
# =========================================================

excel_return_column, ok = QInputDialog.getItem(
    None,
    "Excel Return Column",
    "Select the Excel column whose values you want:",
    excel_headers,
    0,
    False
)

if not ok:
    raise Exception("Excel return column selection cancelled.")

excel_return_index = excel_headers.index(excel_return_column)

# =========================================================
# 6. CREATE EXCEL LOOKUP DICTIONARY
# =========================================================

lookup_dict = {}

duplicate_keys = []

for row in excel_rows:

    key = row[excel_key_index].strip()

    value = row[excel_return_index].strip()

    if key == "":
        continue

    key = key.casefold()

    if key in lookup_dict:
        duplicate_keys.append(key)

    lookup_dict[key] = value

# =========================================================
# 7. SELECT QGIS MATCHING FIELD
# =========================================================

qgis_fields = [field.name() for field in layer.fields()]

qgis_key_field, ok = QInputDialog.getItem(
    None,
    "QGIS Lookup Field",
    "Select the matching field in QGIS:",
    qgis_fields,
    0,
    False
)

if not ok:
    raise Exception("QGIS lookup field selection cancelled.")

qgis_key_index = layer.fields().indexFromName(qgis_key_field)

# =========================================================
# 8. SELECT QGIS TARGET FIELD
# =========================================================

qgis_target_field, ok = QInputDialog.getItem(
    None,
    "QGIS Target Field",
    "Select the field to update in QGIS:",
    qgis_fields,
    0,
    False
)

if not ok:
    raise Exception("QGIS target field selection cancelled.")

qgis_target_index = layer.fields().indexFromName(qgis_target_field)

# =========================================================
# 9. SELECT FEATURES
# =========================================================

selected_ids = layer.selectedFeatureIds()

if selected_ids:

    features = list(layer.getSelectedFeatures())

    mode = "Selected features"

else:

    features = list(layer.getFeatures())

    mode = "All features"

# =========================================================
# 10. PREVIEW AND CONFIRM
# =========================================================

preview_message = (
    f"Layer: {layer.name()}\n\n"
    f"Excel Lookup Field: {excel_key_column}\n"
    f"QGIS Lookup Field: {qgis_key_field}\n\n"
    f"Excel Return Column: {excel_return_column}\n"
    f"QGIS Target Field: {qgis_target_field}\n\n"
    f"Excel Records: {len(excel_rows)}\n"
    f"QGIS Features: {len(features)}\n"
    f"Mode: {mode}\n\n"
    "Proceed with lookup and update?"
)

reply = QMessageBox.question(
    None,
    "Confirm VLOOKUP",
    preview_message,
    QMessageBox.Yes | QMessageBox.No
)

if reply != QMessageBox.Yes:
    raise Exception("Operation cancelled.")

# =========================================================
# 11. PERFORM LOOKUP
# =========================================================

matched = 0
unmatched = 0
updated = 0

unmatched_keys = []

target_field = layer.fields()[qgis_target_index]

# Start editing if necessary
if not layer.isEditable():
    layer.startEditing()

for feature in features:

    qgis_key = feature[qgis_key_index]

    if qgis_key is None:
        unmatched += 1
        unmatched_keys.append("<NULL>")
        continue

    qgis_key = str(qgis_key).strip().casefold()

    if qgis_key in lookup_dict:

        value = lookup_dict[qgis_key]

        # Empty Excel values are transferred as NULL
        if value == "":
            value = None

        # Convert values based on target field type
        if value is not None:

            field_type = target_field.type()

            try:

                if field_type == QVariant.Int:
                    value = int(float(value))

                elif field_type == QVariant.LongLong:
                    value = int(float(value))

                elif field_type == QVariant.Double:
                    value = float(value)

                elif field_type == QVariant.Bool:
                    value = value.lower() in (
                        'true', '1', 'yes'
                    )

            except Exception:
                pass

        layer.changeAttributeValue(
            feature.id(),
            qgis_target_index,
            value
        )

        matched += 1
        updated += 1

    else:

        unmatched += 1
        unmatched_keys.append(str(feature[qgis_key_index]))

# =========================================================
# 12. RESULTS
# =========================================================

result_message = (
    f"LOOKUP COMPLETE\n\n"
    f"Layer: {layer.name()}\n"
    f"Target Field: {qgis_target_field}\n\n"
    f"Matched: {matched}\n"
    f"Unmatched: {unmatched}\n"
    f"Updated: {updated}\n\n"
    f"Mode: {mode}\n\n"
    "Changes are currently in edit mode.\n"
    "Save the layer edits to permanently save changes."
)

if unmatched_keys:

    result_message += (
        "\n\nUnmatched IDs (first 20):\n"
        + "\n".join(unmatched_keys[:20])
    )

if duplicate_keys:

    result_message += (
        "\n\nWarning: Duplicate Excel lookup IDs found.\n"
        "For duplicate IDs, the LAST Excel occurrence is used."
    )

QMessageBox.information(
    None,
    "Lookup Results",
    result_message
)

print("===================================")
print("QGIS VLOOKUP COMPLETED")
print("Matched:", matched)
print("Unmatched:", unmatched)
print("Updated:", updated)
print("===================================")
