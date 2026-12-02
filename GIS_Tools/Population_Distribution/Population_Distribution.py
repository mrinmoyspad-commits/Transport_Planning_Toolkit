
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

                geom = geom.makeValid()

        except:

            try:

                geom = geom.makeValid()

            except:
                pass

        if geom is None:
            return None

        if geom.isEmpty():
            return None

        return geom


    def safe_intersection(
        g1,
        g2
    ):

        if g1 is None or g2 is None:
            return None

        try:

            result = g1.intersection(
                g2
            )

        except:

            try:

                g1 = make_valid_geom(
                    g1
                )

                g2 = make_valid_geom(
                    g2
                )

                result = g1.intersection(
                    g2
                )

            except:
                return None

        return make_valid_geom(
            result
        )


    def safe_difference(
        g1,
        g2
    ):

        if g1 is None:
            return None

        if g2 is None:

            return make_valid_geom(
                g1
            )

        try:

            result = g1.difference(
                g2
            )

        except:

            try:

                g1 = make_valid_geom(
                    g1
                )

                g2 = make_valid_geom(
                    g2
                )

                result = g1.difference(
                    g2
                )

            except:
                return None

        return make_valid_geom(
            result
        )


    def transform_geom(
        geom,
        transform
    ):

        result = QgsGeometry(
            geom
        )

        if transform is not None:

            try:

                result.transform(
                    transform
                )

            except:
                return None

        return make_valid_geom(
            result
        )


    def polygon_parts(
        geom
    ):

        geom = make_valid_geom(
            geom
        )

        if geom is None:
            return []

        result = []

        try:

            if geom.isMultipart():

                polygons = geom.asMultiPolygon()

                for polygon in polygons:

                    if polygon:

                        part = QgsGeometry.fromPolygonXY(
                            polygon
                        )

                        if not part.isEmpty():

                            result.append(
                                part
                            )

            else:

                if geom.type() == (
                    QgsWkbTypes.PolygonGeometry
                ):

                    result.append(
                        QgsGeometry(
                            geom
                        )
                    )

        except:

            try:

                polygons = geom.asMultiPolygon()

                for polygon in polygons:

                    if polygon:

                        part = QgsGeometry.fromPolygonXY(
                            polygon
                        )

                        result.append(
                            part
                        )

            except:
                pass

        return result


    # ========================================================
    # CRS TRANSFORMS
    # ========================================================

    TARGET_CRS = ward_layer.crs()


    def get_transform(
        layer
    ):

        if layer.crs() == TARGET_CRS:

            return None

        return QgsCoordinateTransform(
            layer.crs(),
            TARGET_CRS,
            project
        )


    building_transform = get_transform(
        building_layer
    )

    road_transform = get_transform(
        road_layer
    )

    exclusion_transform = (

        get_transform(
            exclusion_layer
        )

        if exclusion_layer is not None

        else None
    )


    # ========================================================
    # LOAD WARDS
    # ========================================================

    print(
        "Loading wards..."
    )

    wards = {}

    ward_features = {}

    ward_index = QgsSpatialIndex()


    for feature in ward_layer.getFeatures():

        ward_id = str(
            feature[WARD_ID_FIELD]
        ).strip()


        try:

            population = float(
                feature[POP_FIELD]
            )

        except:

            population = 0.0


        geom = make_valid_geom(
            QgsGeometry(
                feature.geometry()
            )
        )


        if geom is None:
            continue


        wards[
            ward_id
        ] = {

            "geometry":
            geom,

            "population":
            population
        }


        ward_index.addFeature(
            feature
        )

        ward_features[
            feature.id()
        ] = feature


    # ========================================================
    # LOAD BUILDINGS BY WARD
    # ========================================================

    print(
        "Loading buildings..."
    )

    buildings_by_ward = defaultdict(
        list
    )


    for feature in building_layer.getFeatures():

        ward_id = str(
            feature[BUILDING_WARD_FIELD]
        ).strip()


        if ward_id not in wards:
            continue


        geom = transform_geom(

            feature.geometry(),

            building_transform
        )


        if geom is None:
            continue


        buildings_by_ward[
            ward_id
        ].append(
            geom
        )


    # ========================================================
    # PSP/GIDC EXCLUSION UNION
    # ========================================================

    exclusion_union = None


    if (
        exclusion_layer is not None
        and APPLY_EXCLUSION
    ):

        print(
            "Loading PSP/GIDC exclusion areas..."
        )

        exclusion_geometries = []


        for feature in exclusion_layer.getFeatures():

            geom = transform_geom(

                feature.geometry(),

                exclusion_transform
            )


            if geom is not None:

                exclusion_geometries.append(
                    geom
                )


        if exclusion_geometries:

            exclusion_union = (
                QgsGeometry.unaryUnion(
                    exclusion_geometries
                )
            )

            exclusion_union = make_valid_geom(
                exclusion_union
            )


    # ========================================================
    # ROAD BUFFERS
    # ========================================================

    road_union = None


    if APPLY_ROADS:

        print(
            "Creating road buffers..."
        )

        road_buffers = []


        for feature in road_layer.getFeatures():

            road_type = str(
                feature[ROAD_FIELD]
            ).lower().strip()


            if road_type not in (
                ROAD_BUFFER_WIDTHS
            ):
                continue


            width = (
                ROAD_BUFFER_WIDTHS[
                    road_type
                ]
            )


            if width <= 0:
                continue


            geom = transform_geom(

                feature.geometry(),

                road_transform
            )


            if geom is None:
                continue


            try:

                buffer_geom = geom.buffer(
                    width,
                    8
                )

                buffer_geom = make_valid_geom(
                    buffer_geom
                )


                if buffer_geom is not None:

                    road_buffers.append(
                        buffer_geom
                    )

            except:
                continue


        if road_buffers:

            road_union = (
                QgsGeometry.unaryUnion(
                    road_buffers
                )
            )

            road_union = make_valid_geom(
                road_union
            )


    # ========================================================
    # GRID GENERATION
    # ========================================================

    print(
        "Generating grid..."
    )

    extent = ward_layer.extent()

    xmin = extent.xMinimum()

    ymin = extent.yMinimum()

    xmax = extent.xMaximum()

    ymax = extent.yMaximum()


    grid_features = []

    grid_id = 0

    x = xmin


    while x < xmax:

        y = ymin


        while y < ymax:

            rect = QgsRectangle(

                x,

                y,

                x + GRID_SIZE,

                y + GRID_SIZE
            )


            geom = QgsGeometry.fromRect(
                rect
            )


            grid_features.append(
                (
                    grid_id,
                    geom
                )
            )


            grid_id += 1

            y += GRID_SIZE


        x += GRID_SIZE


    # ========================================================
    # GRID-WARD INTERSECTION
    # ========================================================

    print(
        "Intersecting grid and wards..."
    )

    grid_ward_pieces = []

    gw_id = 0


    for grid_id, grid_geom in grid_features:

        candidates = ward_index.intersects(
            grid_geom.boundingBox()
        )


        for ward_fid in candidates:

            ward_feature = ward_features[
                ward_fid
            ]


            ward_id = str(
                ward_feature[
                    WARD_ID_FIELD
                ]
            ).strip()


            ward_geom = make_valid_geom(
                QgsGeometry(
                    ward_feature.geometry()
                )
            )


            if ward_geom is None:
                continue


            intersection = safe_intersection(

                grid_geom,

                ward_geom
            )


            if intersection is None:
                continue


            for part in polygon_parts(
                intersection
            ):


                if part.area() <= 0:
                    continue


                grid_ward_pieces.append({

                    "GW_ID":
                    gw_id,

                    "GRID_ID":
                    grid_id,

                    "WARD_ID":
                    ward_id,

                    "geometry":
                    part
                })


                gw_id += 1


    # ========================================================
    # ROAD SEPARATION
    # ========================================================

    print(
        "Applying road separation..."
    )

    road_separated_pieces = []

    piece_id = 0


    for piece in grid_ward_pieces:

        geom = piece[
            "geometry"
        ]


        if road_union is not None:

            geom = safe_difference(

                geom,

                road_union
            )


        if geom is None:
            continue


        for subpiece in polygon_parts(
            geom
        ):


            if subpiece.area() <= 0:
                continue


            road_separated_pieces.append({

                "PIECE_ID":
                piece_id,

                "GW_ID":
                piece["GW_ID"],

                "GRID_ID":
                piece["GRID_ID"],

                "WARD_ID":
                piece["WARD_ID"],

                "geometry":
                subpiece
            })


            piece_id += 1


    # ========================================================
    # ELIGIBLE BUILDING AREA
    # ========================================================

    print(
        "Calculating eligible building areas..."
    )

    building_area_by_piece = {}


    for piece in road_separated_pieces:

        ward_id = piece[
            "WARD_ID"
        ]

        piece_geom = piece[
            "geometry"
        ]

        total_eligible_area = 0.0


        for building_geom in (
            buildings_by_ward.get(
                ward_id,
                []
            )
        ):


            if not building_geom.boundingBox().intersects(
                piece_geom.boundingBox()
            ):
                continue


            building_piece = safe_intersection(

                building_geom,

                piece_geom
            )


            if building_piece is None:
                continue


            if exclusion_union is not None:

                eligible_geom = safe_difference(

                    building_piece,

                    exclusion_union
                )

            else:

                eligible_geom = (
                    building_piece
                )


            if eligible_geom is None:
                continue


            total_eligible_area += (
                eligible_geom.area()
            )


        building_area_by_piece[
            piece["PIECE_ID"]
        ] = total_eligible_area


    # ========================================================
    # TOTAL ELIGIBLE AREA BY WARD
    # ========================================================

    total_building_area_by_ward = (
        defaultdict(float)
    )


    for piece in road_separated_pieces:

        ward_id = piece[
            "WARD_ID"
        ]


        total_building_area_by_ward[
            ward_id
        ] += building_area_by_piece[
            piece["PIECE_ID"]
        ]


    # ========================================================
    # POPULATION ALLOCATION
    # ========================================================

    print(
        "Allocating population..."
    )


    for piece in road_separated_pieces:

        ward_id = piece[
            "WARD_ID"
        ]

        piece_id = piece[
            "PIECE_ID"
        ]


        ward_population = wards[
            ward_id
        ][
            "population"
        ]


        eligible_area = (
            building_area_by_piece[
                piece_id
            ]
        )


        ward_area = (
            total_building_area_by_ward[
                ward_id
            ]
        )


        if ward_area > 0:

            population = (

                ward_population

                *

                eligible_area

                /

                ward_area

            )

        else:

            population = 0.0


        piece[
            "BUILD_AREA"
        ] = eligible_area


        piece[
            "POPULATION"
        ] = population


    # ========================================================
    # VALIDATION
    # ========================================================

    print("")
    print(
        "===================================="
    )

    print(
        "POPULATION VALIDATION"
    )

    print(
        "===================================="
    )


    for ward_id in wards:

        original = wards[
            ward_id
        ][
            "population"
        ]


        allocated = sum(

            piece[
                "POPULATION"
            ]

            for piece in road_separated_pieces

            if piece[
                "WARD_ID"
            ] == ward_id
        )


        eligible_area = (
            total_building_area_by_ward[
                ward_id
            ]
        )


        print(

            "Ward:", ward_id,

            "| Original:", round(
                original,
                2
            ),

            "| Allocated:", round(
                allocated,
                2
            ),

            "| Eligible area:", round(
                eligible_area,
                2
            )

        )


    # ========================================================
    # CREATE OUTPUT MEMORY LAYER
    # ========================================================

    print(
        "Creating output layer..."
    )


    output_layer = QgsVectorLayer(

        "Polygon",

        "Road_Separated_Pieces",

        "memory"
    )


    output_layer.setCrs(
        TARGET_CRS
    )


    provider = (
        output_layer.dataProvider()
    )


    provider.addAttributes([

        QgsField(
            "PIECE_ID",
            QVariant.Int
        ),

        QgsField(
            "GW_ID",
            QVariant.Int
        ),

        QgsField(
            "GRID_ID",
            QVariant.Int
        ),

        QgsField(
            "WARD_ID",
            QVariant.String
        ),

        QgsField(
            "BUILD_AREA",
            QVariant.Double
        ),

        QgsField(
            "POPULATION",
            QVariant.Double
        )

    ])


    output_layer.updateFields()


    output_features = []


    for piece in road_separated_pieces:

        feature = QgsFeature(
            output_layer.fields()
        )


        feature.setGeometry(
            piece[
                "geometry"
            ]
        )


        feature.setAttributes([

            piece[
                "PIECE_ID"
            ],

            piece[
                "GW_ID"
            ],

            piece[
                "GRID_ID"
            ],

            piece[
                "WARD_ID"
            ],

            piece[
                "BUILD_AREA"
            ],

            piece[
                "POPULATION"
            ]

        ])


        output_features.append(
            feature
        )


    provider.addFeatures(
        output_features
    )


    output_layer.updateExtents()


    # ========================================================
    # EXPORT ONLY ROAD-SEPARATED PIECES
    # ========================================================

    print(
        "Exporting..."
    )


    output_folder = os.path.dirname(
        OUTPUT_FILE
    )


    if output_folder and not os.path.exists(
        output_folder
    ):

        os.makedirs(
            output_folder
        )


    # Remove any previously loaded output layer
    # referencing the same GeoPackage.

    for existing_layer in list(
        project.mapLayers().values()
    ):

        try:

            source = existing_layer.source()

            if OUTPUT_FILE.lower() in source.lower():

                project.removeMapLayer(
                    existing_layer.id()
                )

        except:
            pass


    if os.path.exists(
        OUTPUT_FILE
    ):

        try:

            os.remove(
                OUTPUT_FILE
            )

        except:

            raise Exception(
                "Unable to overwrite output GeoPackage. "
                "Close it in other applications."
            )


    options = QgsVectorFileWriter.SaveVectorOptions()

    options.driverName = "GPKG"

    options.layerName = (
        "Road_Separated_Pieces"
    )


    result = (
        QgsVectorFileWriter.writeAsVectorFormatV3(

            output_layer,

            OUTPUT_FILE,

            project.transformContext(),

            options
        )
    )


    if result[0] != (
        QgsVectorFileWriter.NoError
    ):

        raise Exception(
            "Export failed: {}".format(
                result
            )
        )


    # ========================================================
    # LOAD OUTPUT
    # ========================================================

    final_layer = QgsVectorLayer(

        OUTPUT_FILE
        + "|layername=Road_Separated_Pieces",

        "Road_Separated_Pieces",

        "ogr"
    )


    if final_layer.isValid():

        project.addMapLayer(
            final_layer
        )

    else:

        raise Exception(
            "Output created but failed to load."
        )


    # ========================================================
    # COMPLETION
    # ========================================================

    print("")
    print(
        "===================================="
    )

    print(
        "PROCESS COMPLETED"
    )

    print(
        "===================================="
    )

    print(
        "Output:",
        OUTPUT_FILE
    )

    print(
        "Total pieces:",
        len(
            road_separated_pieces
        )
    )

    print(
        "Only Road_Separated_Pieces exported."
    )

    print(
        "===================================="
    )


    QMessageBox.information(

        dialog,

        "Completed",

        "Road_Separated_Pieces created successfully.\n\n"
        "Total pieces: {}\n\n"
        "Output:\n{}".format(

            len(
                road_separated_pieces
            ),

            OUTPUT_FILE
        )
    )