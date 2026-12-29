# -*- coding: utf-8 -*-
"""
Clean-room PyQGIS polygon QC audit & HTML/SVG atlas exporter (Lite edition).
Compatible with QGIS 3.28+ / 3.44 LTR.
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from qgis.core import (
    NULL,
    QgsDistanceArea,
    QgsProject,
    QgsSpatialIndex,
    QgsVectorLayer,
)

LITE_ATLAS_LIMIT = 5
PRO_STORE_URL = "https://thequantomist.gumroad.com/l/parcel-qc-atlas-pro"


def _metric_area(geom, layer_crs, da: QgsDistanceArea) -> float:
    if layer_crs.isGeographic():
        return abs(da.measureArea(geom))
    return abs(geom.area())


def audit_polygon_layer(layer: QgsVectorLayer, min_area_m2: float = 2.0, id_field: str = "") -> dict[str, Any]:
    """Audit polygon layer for invalid geometries, slivers, overlaps, null fields, and duplicate IDs."""
    da = QgsDistanceArea()
    da.setSourceCrs(layer.crs(), QgsProject.instance().transformContext())
    if layer.crs().isGeographic():
        da.setEllipsoid("WGS84")

    feats = list(layer.getFeatures())
    index = QgsSpatialIndex()
    geom_by_id: dict[int, Any] = {}
    invalid_ids: list[int] = []
    sliver_ids: list[int] = []
    null_attr_count = 0
    seen_ids: set[str] = set()
    dup_ids: list[str] = []

    field_names = [f.name() for f in layer.fields()]
    check_id = id_field if id_field in field_names else (field_names[0] if field_names else "")

    for f in feats:
        fid = f.id()
        g = f.geometry()
        if g is None or g.isEmpty():
            invalid_ids.append(fid)
            continue
        if not g.isGeosValid():
            invalid_ids.append(fid)
        else:
            area = _metric_area(g, layer.crs(), da)
            if 0.0 <= area < min_area_m2:
                sliver_ids.append(fid)
        for fn in field_names:
            val = f[fn]
            if val is None or val == NULL or str(val).strip() == "":
                null_attr_count += 1
        if check_id:
            sv = str(f[check_id]).strip()
            if sv:
                if sv in seen_ids:
                    dup_ids.append(sv)
                else:
                    seen_ids.add(sv)
        geom_by_id[fid] = g
        index.addFeature(f)

    overlap_pairs: list[tuple[int, int]] = []
    fids = sorted(geom_by_id.keys())
    for fid in fids:
        g1 = geom_by_id[fid]
        if not g1.isGeosValid():
            continue
        for cand in index.intersects(g1.boundingBox()):
            if cand <= fid or cand not in geom_by_id:
                continue
            g2 = geom_by_id[cand]
            if not g2.isGeosValid():
                continue
            if g1.overlaps(g2):
                inter = g1.intersection(g2)
                if not inter.isEmpty() and _metric_area(inter, layer.crs(), da) > 0.05:
                    overlap_pairs.append((fid, cand))

    return {
        "layer_name": layer.name(),
        "total_features": len(feats),
        "crs": layer.crs().authid() or "Unknown",
        "invalid_count": len(invalid_ids),
        "invalid_ids": invalid_ids,
        "sliver_count": len(sliver_ids),
        "sliver_ids": sliver_ids,
        "overlap_count": len(overlap_pairs),
        "overlap_pairs": overlap_pairs,
        "null_attr_count": null_attr_count,
        "duplicate_id_count": len(dup_ids),
        "duplicate_ids": dup_ids,
    }


def _svg_for_geom(geom, label: str, area_m2: float, size: int = 320) -> str:
    poly = geom.asMultiPolygon()[0][0] if geom.isMultipart() else geom.asPolygon()[0]
    pts = [(p.x(), p.y()) for p in poly[:-1]] if len(poly) > 3 else [(p.x(), p.y()) for p in poly]
    xs = [x for x, _ in pts]
    ys = [y for _, y in pts]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    span = max(maxx - minx, maxy - miny, 1e-6)
    pad = 36.0
    sc = (size - 2 * pad) / span

    def _p(x, y):
        return (
            pad + (x - minx + (span - (maxx - minx)) / 2.0) * sc,
            size - (pad + (y - miny + (span - (maxy - miny)) / 2.0) * sc),
        )

    pix = [_p(x, y) for x, y in pts]
    pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pix)
    cx = sum(x for x, _ in pix) / len(pix)
    cy = sum(y for _, y in pix) / len(pix)
    return (
        f'<svg viewBox="0 0 {size} {size}" width="{size}" height="{size}">'
        f'<rect width="{size}" height="{size}" fill="#F8FAFC" stroke="#CBD5E1"/>'
        f'<polygon points="{pstr}" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="2.2"/>'
        f'<text x="{cx:.1f}" y="{cy - 4:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#1E3A8A">{html.escape(label)}</text>'
        f'<text x="{cx:.1f}" y="{cy + 13:.1f}" text-anchor="middle" font-size="10.5" fill="#1E40AF">{area_m2:,.2f} m2</text>'
        f'</svg>'
    )


def export_atlas_html(
    layer: QgsVectorLayer,
    out_html: Path,
    limit: int | None = LITE_ATLAS_LIMIT,
    title: str = "Parcel QC & Atlas Report",
) -> int:
    """Export clean printable HTML/SVG parcel sheets (Lite caps at 5 sheets)."""
    da = QgsDistanceArea()
    da.setSourceCrs(layer.crs(), QgsProject.instance().transformContext())
    if layer.crs().isGeographic():
        da.setEllipsoid("WGS84")
    fnames = [f.name() for f in layer.fields()]
    sheets: list[str] = []
    exported = 0
    for f in layer.getFeatures():
        if limit is not None and exported >= limit:
            break
        g = f.geometry()
        if g is None or g.isEmpty() or not g.isGeosValid():
            continue
        area = _metric_area(g, layer.crs(), da)
        lbl = str(f[fnames[0]]) if fnames and f[fnames[0]] is not None else f"Feature #{f.id()}"
        rows = "".join(f"<tr><th>{html.escape(fn)}</th><td>{html.escape(str(f[fn] or '-'))}</td></tr>" for fn in fnames[:8])
        sheets.append(
            f'<section class="sheet"><h2>{html.escape(title)} — {html.escape(lbl)}</h2>'
            f'<div class="grid">{_svg_for_geom(g, lbl, area)}<table>{rows}<tr><th>Area (m2)</th><td>{area:,.2f}</td></tr></table></div></section>'
        )
        exported += 1
    doc = (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>'
        + html.escape(title)
        + '</title><style>body{font-family:"Segoe UI",Arial,sans-serif;background:#E2E8F0;padding:14px;}'
        '.sheet{background:#FFF;border:1px solid #94A3B8;border-radius:8px;padding:16px;margin:0 auto 14px;max-width:760px;page-break-after:always;}'
        '.grid{display:grid;grid-template-columns:330px 1fr;gap:14px;align-items:start;}'
        'table{width:100%;border-collapse:collapse;font-size:12px;}th,td{border:1px solid #CBD5E1;padding:6px 8px;text-align:left;}th{background:#F1F5F9;}</style></head><body>'
        + "".join(sheets)
        + '</body></html>'
    )
    out_html.write_text(doc, encoding="utf-8")
    return exported
