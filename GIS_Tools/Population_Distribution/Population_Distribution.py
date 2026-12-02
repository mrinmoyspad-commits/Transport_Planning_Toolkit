
# ============================================================
# INTERACTIVE ROAD-SEPARATED POPULATION PIECES
# QGIS 3.40+
#
# LAYER SELECTION:
#   Drag directly from the QGIS Layers panel
#   OR use Browse Layers
#
# OUTPUT:
#   ONLY Road_Separated_Pieces
#
# NO AUTOMATIC ZONE AGGREGATION
# NO INTERMEDIATE FILE EXPORT
#
# ============================================================

import os
import re
import traceback
from collections import defaultdict

from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsFeature,
    QgsGeometry,
    QgsField,
    QgsSpatialIndex,
    QgsVectorFileWriter,
    QgsCoordinateTransform,
    QgsRectangle,
    QgsWkbTypes
)

from qgis.PyQt.QtCore import QVariant, Qt, pyqtSignal
from qgis.PyQt.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QComboBox,
    QLineEdit,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QDoubleSpinBox,
    QCheckBox,
    QInputDialog
)


project = QgsProject.instance()


# ============================================================
# DRAG-AND-DROP LAYER BOX
# ============================================================

class LayerDropBox(QLabel):

    layerDropped = pyqtSignal(object)

    def __init__(
        self,
        title,
        polygon_only=False,
        optional=False
    ):

        super().__init__()

        self.title = title
        self.polygon_only = polygon_only
        self.optional = optional
        self.layer = None

        self.setAcceptDrops(True)
        self.setMinimumHeight(75)
        self.setAlignment(Qt.AlignCenter)

        self.setStyleSheet(
            """
            QLabel {
                border: 2px dashed #888888;
                border-radius: 8px;
                padding: 12px;
                background-color: rgba(128,128,128,20);
            }
            """
        )

        self.set_layer(None)


    # --------------------------------------------------------
    # DISPLAY
    # --------------------------------------------------------

    def set_layer(self, layer):

        self.layer = layer

        if layer is None:

            if self.optional:

                self.setText(
                    self.title
                    + "\nDrop layer here or choose None"
                )

            else:

                self.setText(
                    self.title
                    + "\nDrag layer here"
                )

        else:

            self.setText(
                self.title
                + "\n"
                + layer.name()
            )


    # --------------------------------------------------------
    # VALIDATE LAYER
    # --------------------------------------------------------

    def valid_layer(self, layer):

        if layer is None:
            return False

        if not isinstance(layer, QgsVectorLayer):
            return False

        if not layer.isValid():
            return False

        if self.polygon_only:

            if layer.geometryType() != QgsWkbTypes.PolygonGeometry:
                return False

        return True


    # --------------------------------------------------------
    # DRAG ENTER
    # --------------------------------------------------------

    def dragEnterEvent(self, event):

        event.acceptProposedAction()


    # --------------------------------------------------------
    # EXTRACT LAYER FROM QGIS MIME DATA
    # --------------------------------------------------------

    def extract_layer(self, mime):

        layers = list(QgsProject.instance().mapLayers().values())
        payloads = []
        raw_payloads = []

        # QGIS Layers-panel drag MIME is normally:
        # application/x-vnd.qgis.qgis.uri
        # Its payload is a QDataStream QString (UTF-16), not UTF-8.
        try:
            for fmt in mime.formats():
                try:
                    raw = bytes(mime.data(fmt))
                    raw_payloads.append(raw)
                    # Try the common encodings used by QGIS/Qt MIME data.
                    for encoding in ("utf-16-le", "utf-16-be", "utf-8"):
                        try:
                            decoded = raw.decode(encoding, errors="ignore")
                            if decoded and decoded not in payloads:
                                payloads.append(decoded)
                        except Exception:
                            pass
                except Exception:
                    pass
        except Exception:
            pass

        # Text and URL MIME fallbacks.
        try:
            if mime.hasText():
                payloads.append(str(mime.text()))
        except Exception:
            pass

        try:
            for url in mime.urls():
                payloads.append(url.toString())
                payloads.append(url.toLocalFile())
        except Exception:
            pass

        combined = "\n".join(payloads)

        # First: match the unique QGIS layer ID if present in any payload.
        for layer in layers:
            if layer.id() in combined and self.valid_layer(layer):
                return layer

        # Second: match layer name. The QGIS URI payload commonly contains
        # the layer name immediately after the provider/type tokens.
        for layer in layers:
            try:
                name = layer.name()
                if name and name in combined and self.valid_layer(layer):
                    return layer
            except Exception:
                pass

        # Third: match the actual source URI/path, allowing escaped slashes
        # and minor differences in URI formatting.
        normalized_combined = combined.replace("\\", "/")
        for layer in layers:
            try:
                source = layer.source()
                if source and self.valid_layer(layer):
                    normalized_source = source.replace("\\", "/")
                    if source in combined or normalized_source in normalized_combined:
                        return layer
                    # QGIS drag payload may escape drive-colon slashes.
                    escaped_source = source.replace("/", "\\/")
                    if escaped_source in combined:
                        return layer
            except Exception:
                pass

        # Fourth: decode the QGIS URI payload as UTF-16 QString and
        # inspect its tokens for a name/source match. The QString stream
        # begins with a byte-length prefix, which is ignored here.
        for raw in raw_payloads:
            for encoding in ("utf-16-le", "utf-16-be"):
                try:
                    decoded = raw.decode(encoding, errors="ignore")
                    decoded = decoded.replace("\x00", "")
                    for layer in layers:
                        if not self.valid_layer(layer):
                            continue
                        try:
                            if layer.name() in decoded or layer.source() in decoded:
                                return layer
                        except Exception:
                            pass
                except Exception:
                    pass

        # Last fallback: URL/source comparison.
        try:
            for url in mime.urls():
                path = url.toString()
                local_path = url.toLocalFile()
                for layer in layers:
                    try:
                        source = layer.source()
                        if self.valid_layer(layer) and source and (
                            source in path or path in source or
                            (local_path and local_path in source)
                        ):
                            return layer
                    except Exception:
                        pass
        except Exception:
            pass

        return None


    # --------------------------------------------------------
    # DROP EVENT
    # --------------------------------------------------------

    def dropEvent(self, event):

        layer = self.extract_layer(
            event.mimeData()
        )

        if layer is not None:

            self.set_layer(
                layer
            )

            self.layerDropped.emit(
                layer
            )

            event.acceptProposedAction()

        else:

            self.setText(
                self.title
                + "\nLayer not recognized - use Browse"
            )

            event.ignore()


# ============================================================
# INTERACTIVE DIALOG
# ============================================================

class ZoningDialog(QDialog):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Road-Separated Pieces"
        )

        self.setMinimumWidth(
            680
        )

        layout = QVBoxLayout(
            self
        )


        # ====================================================
        # DROP BOXES
        # ====================================================

        self.ward_box = LayerDropBox(
            "WARD LAYER",
            polygon_only=True
        )

        self.building_box = LayerDropBox(
            "BUILDING FOOTPRINT LAYER",
            polygon_only=True
        )

        self.road_box = LayerDropBox(
            "ROAD NETWORK LAYER"
        )

        self.exclusion_box = LayerDropBox(
            "PSP/GIDC EXCLUSION LAYER",
            polygon_only=True,
            optional=True
        )


        # ====================================================
        # DROP BOX SIGNALS
        # ====================================================

        self.ward_box.layerDropped.connect(
            self.refresh_fields
        )

        self.building_box.layerDropped.connect(
            self.refresh_fields
        )

        self.road_box.layerDropped.connect(
            self.refresh_fields
        )

        self.exclusion_box.layerDropped.connect(
            self.refresh_fields
        )


        # ====================================================
        # LAYER ROWS
        # ====================================================

        layout.addLayout(
            self.make_layer_row(
                self.ward_box
            )
        )

        layout.addLayout(
            self.make_layer_row(
                self.building_box
            )
        )

        layout.addLayout(
            self.make_layer_row(
                self.road_box
            )
        )

        layout.addLayout(
            self.make_layer_row(
                self.exclusion_box,
                optional=True
            )
        )


        # ====================================================
        # FIELDS
        # ====================================================

        form = QFormLayout()

        self.ward_id_combo = QComboBox()

        self.population_combo = QComboBox()

        self.building_ward_combo = QComboBox()

        self.road_class_combo = QComboBox()


        form.addRow(
            "Ward ID Field:",
            self.ward_id_combo
        )

        form.addRow(
            "Population Field:",
            self.population_combo
        )

        form.addRow(
            "Building Ward ID Field:",
            self.building_ward_combo
        )

        form.addRow(
            "Road Classification Field:",
            self.road_class_combo
        )


        # ====================================================
        # GRID SIZE
        # ====================================================

        self.grid_spin = QDoubleSpinBox()

        self.grid_spin.setRange(
            10,
            10000
        )

        self.grid_spin.setValue(
            250
        )

        self.grid_spin.setDecimals(
            2
        )

        form.addRow(
            "Grid Size:",
            self.grid_spin
        )


        # ====================================================
        # ROAD BUFFERS
        # ====================================================

        self.primary_spin = QDoubleSpinBox()

        self.secondary_spin = QDoubleSpinBox()

        self.tertiary_spin = QDoubleSpinBox()


        for spin in [

            self.primary_spin,

            self.secondary_spin,

            self.tertiary_spin

        ]:

            spin.setRange(
                0,
                1000
            )

            spin.setDecimals(
                4
            )


        self.primary_spin.setValue(
            0.001
        )

        self.secondary_spin.setValue(
            0.001
        )

        self.tertiary_spin.setValue(
            0.001
        )


        form.addRow(
            "Primary Buffer:",
            self.primary_spin
        )

        form.addRow(
            "Secondary Buffer:",
            self.secondary_spin
        )

        form.addRow(
            "Tertiary Buffer:",
            self.tertiary_spin
        )


        # ====================================================
        # OPTIONS
        # ====================================================

        self.road_checkbox = QCheckBox(
            "Apply road separation"
        )

        self.road_checkbox.setChecked(
            True
        )

        form.addRow(
            "",
            self.road_checkbox
        )


        self.exclusion_checkbox = QCheckBox(
            "Exclude PSP/GIDC building area from population weighting"
        )

        self.exclusion_checkbox.setChecked(
            True
        )

        form.addRow(
            "",
            self.exclusion_checkbox
        )


        # ====================================================
        # OUTPUT
        # ====================================================

        self.output_edit = QLineEdit()

        self.output_edit.setText(
            r"D:\D_Mrinmoy\Gujarat\3.Junagadh"
            r"\GIS\SHP\Zoning"
            r"\Road_Separated_Pieces.gpkg"
        )


        browse_output = QPushButton(
            "Browse Output"
        )

        browse_output.clicked.connect(
            self.browse_output
        )


        output_row = QHBoxLayout()

        output_row.addWidget(
            self.output_edit
        )

        output_row.addWidget(
            browse_output
        )


        form.addRow(
            "Output:",
            output_row
        )


        layout.addLayout(
            form
        )


        # ====================================================
        # BUTTONS
        # ====================================================

        buttons = QHBoxLayout()

        run_button = QPushButton(
            "Run"
        )

        cancel_button = QPushButton(
            "Cancel"
        )


        run_button.clicked.connect(
            self.accept
        )

        cancel_button.clicked.connect(
            self.reject
        )


        buttons.addWidget(
            run_button
        )

        buttons.addWidget(
            cancel_button
        )


        layout.addLayout(
            buttons
        )


    # ========================================================
    # LAYER ROW
    # ========================================================

    def make_layer_row(
        self,
        drop_box,
        optional=False
    ):

        row = QHBoxLayout()

        row.addWidget(
            drop_box
        )

        button = QPushButton(
            "Browse Layers"
        )

        button.clicked.connect(
            lambda: self.browse_layer(
                drop_box,
                optional
            )
        )

        row.addWidget(
            button
        )

        return row


    # ========================================================
    # BROWSE LAYERS
    # ========================================================

    def browse_layer(
        self,
        drop_box,
        optional=False
    ):

        layers = []

        for layer in project.mapLayers().values():

            if not isinstance(
                layer,
                QgsVectorLayer
            ):
                continue

            if not layer.isValid():
                continue

            if drop_box.polygon_only:

                if layer.geometryType() != (
                    QgsWkbTypes.PolygonGeometry
                ):
                    continue

            layers.append(
                layer
            )


        names = [
            layer.name()
            for layer in layers
        ]


        if optional:

            names.insert(
                0,
                "None"
            )


        selected, ok = QInputDialog.getItem(

            self,

            "Select Layer",

            "Choose a layer:",

            names,

            0,

            False
        )


        if not ok:
            return


        if optional and selected == "None":

            drop_box.set_layer(
                None
            )

            self.refresh_fields()

            return


        for layer in layers:

            if layer.name() == selected:

                drop_box.set_layer(
                    layer
                )

                self.refresh_fields()

                break


    # ========================================================
    # BROWSE OUTPUT
    # ========================================================

    def browse_output(self):

        path, _ = QFileDialog.getSaveFileName(

            self,

            "Save Road-Separated Pieces",

            self.output_edit.text(),

            "GeoPackage (*.gpkg)"
        )


        if path:

            if not path.lower().endswith(
                ".gpkg"
            ):

                path += ".gpkg"

            self.output_edit.setText(
                path
            )


    # ========================================================
    # FIELD REFRESH
    # ========================================================

    def populate_fields(
        self,
        combo,
        layer
    ):

        combo.clear()

        if layer is None:
            return

        for field in layer.fields():

            combo.addItem(
                field.name()
            )


    def refresh_fields(
        self,
        *args
    ):

        self.populate_fields(
            self.ward_id_combo,
            self.ward_box.layer
        )

        self.populate_fields(
            self.population_combo,
            self.ward_box.layer
        )

        self.populate_fields(
            self.building_ward_combo,
            self.building_box.layer
        )

        self.populate_fields(
            self.road_class_combo,
            self.road_box.layer
        )


# ============================================================
# SHOW DIALOG
# ============================================================

dialog = ZoningDialog()


if dialog.exec_() != QDialog.Accepted:

    print(
        "Process cancelled."
    )

else:

    # ========================================================
    # INPUTS
    # ========================================================

    ward_layer = dialog.ward_box.layer

    building_layer = dialog.building_box.layer

    road_layer = dialog.road_box.layer

    exclusion_layer = dialog.exclusion_box.layer


    if (
        ward_layer is None
        or building_layer is None
        or road_layer is None
    ):

        raise Exception(
            "Please select Ward, Building and Road layers."
        )


    WARD_ID_FIELD = (
        dialog.ward_id_combo.currentText()
    )

    POP_FIELD = (
        dialog.population_combo.currentText()
    )

    BUILDING_WARD_FIELD = (
        dialog.building_ward_combo.currentText()
    )

    ROAD_FIELD = (
        dialog.road_class_combo.currentText()
    )


    GRID_SIZE = (
        dialog.grid_spin.value()
    )


    ROAD_BUFFER_WIDTHS = {

        "primary":
        dialog.primary_spin.value(),

        "secondary":
        dialog.secondary_spin.value(),

        "tertiary":
        dialog.tertiary_spin.value()
    }


    APPLY_ROADS = (
        dialog.road_checkbox.isChecked()
    )

    APPLY_EXCLUSION = (
        dialog.exclusion_checkbox.isChecked()
    )


    OUTPUT_FILE = (
        dialog.output_edit.text()
    )


    # ========================================================
    # FIELD VALIDATION
    # ========================================================

    def check_field(
        layer,
        field_name
    ):

        if field_name not in (
            layer.fields().names()
        ):

            raise Exception(
                "Field '{}' not found in layer '{}'".format(
                    field_name,
                    layer.name()
                )
            )


    check_field(
        ward_layer,
        WARD_ID_FIELD
    )

    check_field(
        ward_layer,
        POP_FIELD
    )

    check_field(
        building_layer,
        BUILDING_WARD_FIELD
    )

    check_field(
        road_layer,
        ROAD_FIELD
    )


    # ========================================================
    # GEOMETRY HELPERS
    # ========================================================

    def make_valid_geom(
        geom
    ):

        if geom is None:
            return None

        if geom.isEmpty():
            return None

        try:

            if not geom.isGeosValid():
