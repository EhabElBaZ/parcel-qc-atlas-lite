# -*- coding: utf-8 -*-
"""Entry point for QGIS Plugin Manager (Lite edition)."""


def classFactory(iface):
    from .plugin import ParcelQcAtlasLitePlugin
    return ParcelQcAtlasLitePlugin(iface)
