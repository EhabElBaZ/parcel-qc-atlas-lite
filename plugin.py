# -*- coding: utf-8 -*-
"""QGIS 3.44 GUI plugin wrapper — Parcel QC & Atlas Lite."""
from __future__ import annotations

import os
import webbrowser
from pathlib import Path

from qgis.core import QgsVectorLayer, QgsWkbTypes
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import (
    QAction,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from .qc_core import LITE_ATLAS_LIMIT, PRO_STORE_URL, audit_polygon_layer, export_atlas_html


class ParcelQcLiteDialog(QDialog):
    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.setWindowTitle("Parcel QC & Atlas Lite v1.0.2")
        self.resize(520, 420)
        lay = QVBoxLayout(self)

        row = QHBoxLayout()
        row.addWidget(QLabel("Sliver threshold (m²):"))
        self.sliver_spin = QDoubleSpinBox()
        self.sliver_spin.setRange(0.1, 1000.0)
        self.sliver_spin.setValue(2.0)
        row.addWidget(self.sliver_spin)
        lay.addLayout(row)

        self.out_box = QTextEdit()
        self.out_box.setReadOnly(True)
        lay.addWidget(self.out_box)

        btns = QHBoxLayout()
        self.btn_audit = QPushButton("Audit Active Polygon Layer")
        self.btn_atlas = QPushButton(f"Export Quick Atlas (Max {LITE_ATLAS_LIMIT})")
        self.btn_pro = QPushButton("Upgrade to Pro (Auto-Fix + Unlimited)")
        self.btn_audit.clicked.connect(self._on_audit)
        self.btn_atlas.clicked.connect(self._on_atlas)
        self.btn_pro.clicked.connect(lambda: webbrowser.open(PRO_STORE_URL))
        btns.addWidget(self.btn_audit)
        btns.addWidget(self.btn_atlas)
        btns.addWidget(self.btn_pro)
        lay.addLayout(btns)

    def _active_poly_layer(self) -> QgsVectorLayer | None:
        lyr = self.iface.activeLayer()
        if not isinstance(lyr, QgsVectorLayer) or lyr.geometryType() != QgsWkbTypes.GeometryType.PolygonGeometry:
            QMessageBox.warning(self, "Select Polygon Layer", "Please select a polygon vector layer first.")
            return None
        return lyr

    def _on_audit(self):
        lyr = self._active_poly_layer()
        if not lyr:
            return
        rep = audit_polygon_layer(lyr, min_area_m2=self.sliver_spin.value())
        self.out_box.setPlainText(
            f"Layer: {rep['layer_name']} ({rep['crs']})\n"
            f"Total features: {rep['total_features']}\n"
            f"Invalid / self-intersecting: {rep['invalid_count']}\n"
            f"Slivers (< {self.sliver_spin.value()} m²): {rep['sliver_count']}\n"
            f"Overlapping polygon pairs: {rep['overlap_count']}\n"
            f"Null attribute cells: {rep['null_attr_count']}\n"
            f"Duplicate IDs: {rep['duplicate_id_count']}\n\n"
            "Tip: Upgrade to Parcel QC & Atlas Pro for one-click auto-fix,\n"
            "Area/Perimeter recalculation, Excel QC reports, and unlimited Batch Atlas."
        )

    def _on_atlas(self):
        lyr = self._active_poly_layer()
        if not lyr:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Quick Atlas HTML", "parcel_atlas_lite.html", "HTML (*.html)")
        if not path:
            return
        cnt = export_atlas_html(lyr, Path(path), limit=LITE_ATLAS_LIMIT, title=f"Lite Atlas — {lyr.name()}")
        QMessageBox.information(self, "Exported", f"Exported {cnt} parcel sheet(s) to:\n{path}")


class ParcelQcAtlasLitePlugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.plugin_dir = os.path.dirname(os.path.abspath(__file__))

    def initGui(self):
        icon = QIcon(os.path.join(self.plugin_dir, "icon.png"))
        self.action = QAction(icon, "Parcel QC & Atlas Lite", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToVectorMenu("&Parcel QC & Atlas Lite", self.action)

    def unload(self):
        if self.action:
            self.iface.removeToolBarIcon(self.action)
            self.iface.removePluginVectorMenu("&Parcel QC & Atlas Lite", self.action)

    def run(self):
        dlg = ParcelQcLiteDialog(self.iface, self.iface.mainWindow())
        dlg.exec()
