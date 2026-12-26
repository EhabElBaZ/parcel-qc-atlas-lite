# Parcel QC & Atlas Lite (QGIS Plugin)

Free, lightweight PyQGIS plugin for **QGIS 3.28+ / 3.44 LTR** to audit cadastral/parcel polygon layers and export quick printable HTML/SVG parcel sheets — zero external dependencies.

## Features (Lite — Free, GPL-2.0-or-later)
- **Topology & Geometry Audit:**
  - Invalid / self-intersecting polygons (`isGeosValid`)
  - Sliver polygons below a configurable m² threshold (automatic metric area handling for both geographic and projected CRS)
  - Overlapping polygon pairs (spatial-index accelerated)
  - Duplicate parcel IDs
  - Null / empty attribute values
- **Quick Atlas Preview:** Export up to **5** clean printable HTML/SVG parcel sheets in one click.

## Usage Inside QGIS
1. Install from the official QGIS Plugin Repository (**Plugins → Manage and Install Plugins → Parcel QC & Atlas Lite**), or install from ZIP.
2. Open **`Vector → Parcel QC & Atlas Lite`**.
3. Select your polygon layer, set the minimum sliver area (m²), and run the audit or quick atlas export.

## Need One-Click Auto-Fix & Unlimited Batch Atlas?
Upgrade to **Parcel QC & Atlas Pro**:
- One-click invalid geometry repair (`makeValid`)
- Automatic sliver removal & overlap trimming (preserves the larger parcel)
- Automatic metric `Area_m2` and `Perim_m` field creation & calculation
- Before/After QC Audit CSV report
- Unlimited HTML/SVG parcel atlas sheet export

👉 **[Parcel QC & Atlas Pro on Gumroad](https://ehabelbaz.gumroad.com/l/parcel-qc-atlas-pro)**

## License
GNU General Public License v2.0 or later (`GPL-2.0-or-later`).
