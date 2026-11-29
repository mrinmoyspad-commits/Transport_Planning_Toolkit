
# ============================================================
# INTERACTIVE ROAD-SEPARATED POPULATION PIECES
# QGIS 3.40+
#
# OUTPUT:
# ONLY Road_Separated_Pieces
#
# INPUT LAYERS SELECTED MANUALLY THROUGH DIALOG
#
# ============================================================

import os
import math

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

from qgis.PyQt.QtCore import QVariant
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
    QCheckBox
)


# ============================================================
# INTERACTIVE DIALOG
# ============================================================

project = QgsProject.instance()


class ZoningDialog(QDialog):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Road-Separated Pieces - Input Settings"
        )

        self.setMinimumWidth(550)

        layout = QVBoxLayout(self)

        form = QFormLayout()

        # ----------------------------------------------------
        # LAYER COMBOS
        # ----------------------------------------------------

        self.ward_combo = QComboBox()
        self.building_combo = QComboBox()
        self.road_combo = QComboBox()
        self.exclusion_combo = QComboBox()

        self.add_layers(
            self.ward_combo,
            polygon_only=True
        )

        self.add_layers(
            self.building_combo,
            polygon_only=True
        )

        self.add_layers(
            self.road_combo
        )

        self.add_layers(
            self.exclusion_combo,
            polygon_only=True,
            include_none=True
        )

        form.addRow(
            "Ward Layer:",
            self.ward_combo
        )

        form.addRow(
            "Building Footprint Layer:",
            self.building_combo
        )

        form.addRow(
            "Road Layer:",
            self.road_combo
        )

        form.addRow(
            "PSP/GIDC Exclusion Layer:",
            self.exclusion_combo
        )

        # ----------------------------------------------------
        # FIELD COMBOS
        # ----------------------------------------------------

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

        # ----------------------------------------------------
        # GRID SIZE
        # ----------------------------------------------------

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

        self.grid_spin.setSuffix(
            " map units"
        )

        form.addRow(
            "Grid Size:",
            self.grid_spin
        )

        # ----------------------------------------------------
        # ROAD BUFFERS
        # ----------------------------------------------------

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

        # ----------------------------------------------------
        # OPTIONS
        # ----------------------------------------------------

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

        # ----------------------------------------------------
        # OUTPUT
        # ----------------------------------------------------

        self.output_edit = QLineEdit()

        self.output_edit.setText(
            r"D:\D_Mrinmoy\Gujarat\3.Junagadh"
            r"\GIS\SHP\Zoning"
            r"\Road_Separated_Pieces.gpkg"
        )

        browse_button = QPushButton(
            "Browse"
        )

        browse_button.clicked.connect(
            self.browse_output
        )

        output_layout = QHBoxLayout()

        output_layout.addWidget(
            self.output_edit
        )

        output_layout.addWidget(
            browse_button
        )

        form.addRow(
            "Output GeoPackage:",
            output_layout
        )

        layout.addLayout(
            form
        )

        # ----------------------------------------------------
        # BUTTONS
        # ----------------------------------------------------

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

        # ----------------------------------------------------
        # SIGNALS
        # ----------------------------------------------------

        self.ward_combo.currentIndexChanged.connect(
            self.refresh_ward_fields
        )

        self.building_combo.currentIndexChanged.connect(
            self.refresh_building_fields
        )

        self.road_combo.currentIndexChanged.connect(
            self.refresh_road_fields
        )

        self.refresh_ward_fields()
        self.refresh_building_fields()
        self.refresh_road_fields()

    # ========================================================
    # LAYER POPULATION
    # ========================================================

    def add_layers(
        self,
        combo,
        polygon_only=False,
        include_none=False
    ):

        if include_none:

            combo.addItem(
                "None",
                None
            )

        layers = list(
            project.mapLayers().values()
        )

        for layer in layers:

            if not isinstance(
                layer,
                QgsVectorLayer
            ):
                continue

            if not layer.isValid():
                continue

            if polygon_only:

                if layer.geometryType() != (
                    QgsWkbTypes.PolygonGeometry
                ):
                    continue

            combo.addItem(
                layer.name(),
                layer.id()
            )

    # ========================================================
    # GET SELECTED LAYER
    # ========================================================

    def selected_layer(
        self,
        combo
    ):

        layer_id = combo.currentData()

        if layer_id is None:
            return None

        return project.mapLayer(
            layer_id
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

    def refresh_ward_fields(self):

        layer = self.selected_layer(
            self.ward_combo
        )

        self.populate_fields(
            self.ward_id_combo,
            layer
        )

        self.populate_fields(
            self.population_combo,
            layer
        )

    def refresh_building_fields(self):

        layer = self.selected_layer(
            self.building_combo
        )

        self.populate_fields(
            self.building_ward_combo,
            layer
        )

    def refresh_road_fields(self):

        layer = self.selected_layer(
            self.road_combo
        )

        self.populate_fields(
            self.road_class_combo,
            layer
        )

    # ========================================================
    # OUTPUT BROWSE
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
    # GET SELECTED INPUTS
    # ========================================================

    ward_layer = dialog.selected_layer(
        dialog.ward_combo
    )

    building_layer = dialog.selected_layer(
        dialog.building_combo
    )

    road_layer = dialog.selected_layer(
        dialog.road_combo
    )

    exclusion_layer = dialog.selected_layer(
        dialog.exclusion_combo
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
    # VALIDATION
    # ========================================================

    if (
        ward_layer is None
        or building_layer is None
        or road_layer is None
    ):

        raise Exception(
            "Please select Ward, Building and Road layers."
        )

    if not OUTPUT_FILE:

        raise Exception(
            "Please specify an output file."
        )

    if not OUTPUT_FILE.lower().endswith(
        ".gpkg"
    ):

        OUTPUT_FILE += ".gpkg"


    # ========================================================
    # GEOMETRY FUNCTIONS
    # ========================================================

    def make_valid_geom(geom):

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
    # CRS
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
        get_transform(exclusion_layer)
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

        wards[ward_id] = {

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

    from collections import defaultdict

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
    # LOAD EXCLUSION GEOMETRIES
    # ========================================================

    exclusion_union = None

    if (
        exclusion_layer is not None
        and APPLY_EXCLUSION
    ):

        print(
            "Loading PSP/GIDC exclusion geometries..."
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
    # ROAD BUFFER CREATION
    # ========================================================

    road_union = None

    if APPLY_ROADS:

        print(
            "Creating road buffers..."
        )

        road_buffers = []

        for feature in road_layer.getFeatures():
