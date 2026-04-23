# -*- coding: utf-8 -*-
"""
ZIP compression module for Sincronizador XML.
Creates a single ZIP file with folder structure preserved.
"""

import os
import zipfile
import tempfile


def compress_month_xmls(xml_dirs, period_display):
    """
    Compress all XMLs into a SINGLE ZIP with folder structure.

    xml_dirs: dict of label -> dir_path, e.g.:
        {
            'NFCe': 'C:\\XML\\NFCe\\202603',
            'NFe': 'C:\\XML\\NFe\\202603',
            'EVENTO_NFCe': 'C:\\XML\\EVENTO\\NFCe\\202603',
            'EVENTO_NFe': 'C:\\XML\\EVENTO\\NFe\\202603',
            'INUT_NFCe': 'C:\\XML\\INUT\\NFCe\\202603',
            'INUT_NFe': 'C:\\XML\\INUT\\NFe\\202603',
        }
    period_display: string for naming, e.g. '03_2026'

    Inside the ZIP the structure will be:
        XML/NFCe/file.xml
        XML/NFe/file.xml
        XML/EVENTO/NFCe/file.xml
        XML/EVENTO/NFe/file.xml
        XML/INUT/NFCe/file.xml
        XML/INUT/NFe/file.xml

    Returns list with the single ZIP path, or empty list if no files.
    """
    # Map labels to internal ZIP folder paths
    LABEL_TO_PATH = {
        "NFCe": "XML/NFCe",
        "NFe": "XML/NFe",
        "EVENTO_NFCe": "XML/EVENTO/NFCe",
        "EVENTO_NFe": "XML/EVENTO/NFe",
        "INUT_NFCe": "XML/INUT/NFCe",
        "INUT_NFe": "XML/INUT/NFe",
    }

    # Collect all files to add
    files_to_add = []  # list of (disk_path, archive_path)
    for label, dir_path in xml_dirs.items():
        if not os.path.exists(dir_path):
            continue
        zip_folder = LABEL_TO_PATH.get(label, "XML/{}".format(label))
        for f in os.listdir(dir_path):
            if f.lower().endswith(".xml"):
                disk_path = os.path.join(dir_path, f)
                archive_path = "{}/{}".format(zip_folder, f)
                files_to_add.append((disk_path, archive_path))

    if not files_to_add:
        return []

    temp_dir = tempfile.mkdtemp(prefix="sincxml_")
    zip_name = "XML_{}.zip".format(period_display)
    zip_path = os.path.join(temp_dir, zip_name)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for disk_path, archive_path in files_to_add:
            zf.write(disk_path, archive_path)

    return [zip_path]


def cleanup_zip_files(zip_files):
    """Remove ZIP files and their temp directories after sending."""
    for zf in zip_files:
        try:
            parent = os.path.dirname(zf)
            os.remove(zf)
            if os.path.isdir(parent) and not os.listdir(parent):
                os.rmdir(parent)
        except OSError:
            pass
