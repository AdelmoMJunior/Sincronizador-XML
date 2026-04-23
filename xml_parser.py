# -*- coding: utf-8 -*-
"""
XML parser module for Sincronizador XML.
Parses NFe/NFCe XMLs to extract company data, CFOP, note status.
Cross-references with EVENTO XMLs to detect cancelled notes.
"""

import os
import glob
import xml.etree.ElementTree as ET

# NFe/NFCe namespaces
NS = {"nfe": "http://www.portalfiscal.inf.br/nfe"}


def _get_float(element, tag_name):
    """Extract a float value from a child element, trying both namespace variants."""
    el = element.find("nfe:{}".format(tag_name), NS)
    if el is None:
        el = element.find("{{http://www.portalfiscal.inf.br/nfe}}{}".format(tag_name))
    if el is not None and el.text:
        try:
            return float(el.text)
        except (ValueError, TypeError):
            pass
    return 0.0



def _parse_nfe_xml(filepath):
    """
    Parse a single NFe/NFCe XML file.
    Returns dict with note data or None if parsing fails.
    """
    try:
        tree = ET.parse(filepath)
        root = tree.getroot()

        # Try to find infNFe
        inf = root.find(".//nfe:infNFe", NS)
        if inf is None:
            # Try without namespace (some older XMLs)
            inf = root.find(".//{http://www.portalfiscal.inf.br/nfe}infNFe")
            if inf is None:
                return None

        # Get chave de acesso from Id attribute
        chave = inf.get("Id", "")
        if chave.startswith("NFe"):
            chave = chave[3:]

        # Emitter data
        emit = inf.find("nfe:emit", NS)
        if emit is None:
            emit = inf.find("{http://www.portalfiscal.inf.br/nfe}emit")

        cnpj = ""
        razao_social = ""
        if emit is not None:
            cnpj_el = emit.find("nfe:CNPJ", NS)
            if cnpj_el is None:
                cnpj_el = emit.find("{http://www.portalfiscal.inf.br/nfe}CNPJ")
            if cnpj_el is not None:
                cnpj = cnpj_el.text or ""

            nome_el = emit.find("nfe:xNome", NS)
            if nome_el is None:
                nome_el = emit.find("{http://www.portalfiscal.inf.br/nfe}xNome")
            if nome_el is not None:
                razao_social = nome_el.text or ""

        # Note number
        ide = inf.find("nfe:ide", NS)
        if ide is None:
            ide = inf.find("{http://www.portalfiscal.inf.br/nfe}ide")

        n_nfe = ""
        dh_emi = ""
        if ide is not None:
            nfe_el = ide.find("nfe:nNF", NS)
            if nfe_el is None:
                nfe_el = ide.find("{http://www.portalfiscal.inf.br/nfe}nNF")
            if nfe_el is not None:
                n_nfe = nfe_el.text or ""

            dh_el = ide.find("nfe:dhEmi", NS)
            if dh_el is None:
                dh_el = ide.find("{http://www.portalfiscal.inf.br/nfe}dhEmi")
            if dh_el is not None:
                dh_emi = dh_el.text or ""

        # Items with CFOP and value - a single note can have multiple CFOPs
        # Value per item = vProd - vDesc + vFrete + vSeg + vOutro + vIPI + vICMSST
        items = []
        det_list = inf.findall("nfe:det", NS)
        if not det_list:
            det_list = inf.findall("{http://www.portalfiscal.inf.br/nfe}det")

        for det in det_list:
            prod = det.find("nfe:prod", NS)
            if prod is None:
                prod = det.find("{http://www.portalfiscal.inf.br/nfe}prod")
            if prod is not None:
                cfop_el = prod.find("nfe:CFOP", NS)
                if cfop_el is None:
                    cfop_el = prod.find("{http://www.portalfiscal.inf.br/nfe}CFOP")

                cfop = cfop_el.text if cfop_el is not None else ""

                # Extract all value components from prod
                vprod = _get_float(prod, "vProd")
                vdesc = _get_float(prod, "vDesc")
                vfrete = _get_float(prod, "vFrete")
                vseg = _get_float(prod, "vSeg")
                voutro = _get_float(prod, "vOutro")

                # IPI - inside imposto/IPI/IPITrib/vIPI
                vipi = 0.0
                imposto = det.find("nfe:imposto", NS)
                if imposto is None:
                    imposto = det.find("{http://www.portalfiscal.inf.br/nfe}imposto")
                if imposto is not None:
                    for ipi_tag in ["nfe:IPI/nfe:IPITrib/nfe:vIPI",
                                    "{http://www.portalfiscal.inf.br/nfe}IPI/{http://www.portalfiscal.inf.br/nfe}IPITrib/{http://www.portalfiscal.inf.br/nfe}vIPI"]:
                        ipi_el = imposto.find(ipi_tag, NS)
                        if ipi_el is not None and ipi_el.text:
                            try:
                                vipi = float(ipi_el.text)
                            except (ValueError, TypeError):
                                pass
                            break

                    # ICMS ST - inside imposto/ICMS/*/vICMSST
                    vicmsst = 0.0
                    icms = imposto.find("nfe:ICMS", NS)
                    if icms is None:
                        icms = imposto.find("{http://www.portalfiscal.inf.br/nfe}ICMS")
                    if icms is not None:
                        for child in icms:
                            st_el = child.find("nfe:vICMSST", NS)
                            if st_el is None:
                                st_el = child.find("{http://www.portalfiscal.inf.br/nfe}vICMSST")
                            if st_el is not None and st_el.text:
                                try:
                                    vicmsst = float(st_el.text)
                                except (ValueError, TypeError):
                                    pass
                                break
                else:
                    vicmsst = 0.0

                # Total item value
                valor = vprod - vdesc + vfrete + vseg + voutro + vipi + vicmsst

                items.append({"cfop": cfop, "valor": valor})


        # Total value
        total = inf.find("nfe:total", NS)
        if total is None:
            total = inf.find("{http://www.portalfiscal.inf.br/nfe}total")
        vnf = 0.0
        if total is not None:
            icms_tot = total.find("nfe:ICMSTot", NS)
            if icms_tot is None:
                icms_tot = total.find("{http://www.portalfiscal.inf.br/nfe}ICMSTot")
            if icms_tot is not None:
                vnf_el = icms_tot.find("nfe:vNF", NS)
                if vnf_el is None:
                    vnf_el = icms_tot.find("{http://www.portalfiscal.inf.br/nfe}vNF")
                if vnf_el is not None:
                    try:
                        vnf = float(vnf_el.text)
                    except (ValueError, TypeError):
                        vnf = 0.0

        return {
            "chave": chave,
            "cnpj": cnpj,
            "razao_social": razao_social,
            "numero": n_nfe,
            "dh_emi": dh_emi,
            "valor": vnf,
            "items": items,
            "filepath": filepath,
        }
    except (ET.ParseError, IOError, OSError):
        return None


def _parse_evento_xml(filepath):
    """
    Parse an EVENTO XML to get the cancelled note's chave.
    Returns the chave (chNFe) if it's a cancellation event, else None.
    """
    try:
        tree = ET.parse(filepath)
        root = tree.getroot()

        # Look for evento de cancelamento
        # tpEvento = 110111 is cancellation
        tp_evento = root.find(".//{http://www.portalfiscal.inf.br/nfe}tpEvento")
        if tp_evento is not None and tp_evento.text == "110111":
            ch_nfe = root.find(".//{http://www.portalfiscal.inf.br/nfe}chNFe")
            if ch_nfe is not None:
                return ch_nfe.text
        return None
    except (ET.ParseError, IOError, OSError):
        return None


def get_xml_files(directory):
    """Get all .xml files from a directory."""
    if not os.path.exists(directory):
        return []
    pattern = os.path.join(directory, "*.xml")
    # Case-insensitive matching on Windows
    files = glob.glob(pattern)
    files.extend(glob.glob(os.path.join(directory, "*.XML")))
    # Deduplicate (Windows is case-insensitive)
    seen = set()
    unique = []
    for f in files:
        normalized = os.path.normcase(f)
        if normalized not in seen:
            seen.add(normalized)
            unique.append(f)
    return unique


def build_period_path(amsoft_path, xml_type, period, sub_type=None):
    """
    Build the full path to XML files for a given type and period.

    Directory structure:
      NFCe:         XML/NFCe/AAAAMM
      NFe:          XML/NFe/AAAAMM
      EVENTO/NFCe:  XML/EVENTO/NFCe/AAAAMM
      EVENTO/NFe:   XML/EVENTO/NFe/AAAAMM
      INUT/NFCe:    XML/INUT/NFCe/AAAAMM
      INUT/NFe:     XML/INUT/NFe/AAAAMM

    xml_type: 'NFCe', 'NFe', 'EVENTO', 'INUT'
    sub_type: 'NFCe' or 'NFe' (required for EVENTO and INUT)
    period: 'AAAAMM' format e.g. '202603'
    """
    if sub_type:
        return os.path.join(amsoft_path, xml_type, sub_type, period)
    return os.path.join(amsoft_path, xml_type, period)


def parse_month_data(amsoft_path, period):
    """
    Parse all XMLs for a given AMSOFT path and period.
    Returns a dict with:
    - company: {cnpj, razao_social}
    - notes_nfce: list of parsed NFCe notes
    - notes_nfe: list of parsed NFe notes
    - cancelled_keys: set of chaves cancelled
    - cfop_summary: {cfop: {count, valor}} (only authorized)
    - total_authorized: int
    - total_cancelled: int
    - xml_dirs: dict of label -> dir path (only if dir exists and has XMLs)
    """
    result = {
        "company": {"cnpj": "", "razao_social": ""},
        "notes_nfce": [],
        "notes_nfe": [],
        "cancelled_keys": set(),
        "cfop_summary": {},
        "total_authorized": 0,
        "total_cancelled": 0,
        "valor_total_cancelled": 0.0,
        "total_inutilizadas": 0,
        "xml_dirs": {},
    }

    # 1. Parse EVENTO (NFCe + NFe subfolders) to get cancelled keys
    for sub in ("NFCe", "NFe"):
        evento_dir = build_period_path(amsoft_path, "EVENTO", period, sub_type=sub)
        evento_files = get_xml_files(evento_dir)
        if evento_files:
            result["xml_dirs"]["EVENTO_{}".format(sub)] = evento_dir
        for f in evento_files:
            chave = _parse_evento_xml(f)
            if chave:
                result["cancelled_keys"].add(chave)

    # 2. Parse NFCe
    nfce_dir = build_period_path(amsoft_path, "NFCe", period)
    nfce_files = get_xml_files(nfce_dir)
    if nfce_files:
        result["xml_dirs"]["NFCe"] = nfce_dir
    most_recent_note = None
    for f in nfce_files:
        note = _parse_nfe_xml(f)
        if note:
            result["notes_nfce"].append(note)
            if most_recent_note is None or note["dh_emi"] > most_recent_note["dh_emi"]:
                most_recent_note = note

    # 3. Parse NFe
    nfe_dir = build_period_path(amsoft_path, "NFe", period)
    nfe_files = get_xml_files(nfe_dir)
    if nfe_files:
        result["xml_dirs"]["NFe"] = nfe_dir
    for f in nfe_files:
        note = _parse_nfe_xml(f)
        if note:
            result["notes_nfe"].append(note)
            if most_recent_note is None or note["dh_emi"] > most_recent_note["dh_emi"]:
                most_recent_note = note

    # 4. Check INUT directories (NFCe + NFe subfolders)
    for sub in ("NFCe", "NFe"):
        inut_dir = build_period_path(amsoft_path, "INUT", period, sub_type=sub)
        inut_files = get_xml_files(inut_dir)
        if inut_files:
            result["xml_dirs"]["INUT_{}".format(sub)] = inut_dir
            result["total_inutilizadas"] += len(inut_files)

    # 5. Extract company info from most recent note
    if most_recent_note:
        result["company"]["cnpj"] = most_recent_note["cnpj"]
        result["company"]["razao_social"] = most_recent_note["razao_social"]

    # 6. Build CFOP summary and counts (only from authorized notes)
    all_notes = result["notes_nfce"] + result["notes_nfe"]
    for note in all_notes:
        is_cancelled = note["chave"] in result["cancelled_keys"]
        if is_cancelled:
            result["total_cancelled"] += 1
            result["valor_total_cancelled"] += note["valor"]
        else:
            result["total_authorized"] += 1
            # Summarize by CFOP from items (one note can have multiple CFOPs)
            for item in note["items"]:
                cfop = item["cfop"]
                if cfop:
                    if cfop not in result["cfop_summary"]:
                        result["cfop_summary"][cfop] = {"count": 0, "valor": 0.0}
                    result["cfop_summary"][cfop]["count"] += 1
                    result["cfop_summary"][cfop]["valor"] += item["valor"]

    return result


def format_cnpj(cnpj):
    """Format CNPJ with dots, slash and dash."""
    cnpj = cnpj.strip()
    if len(cnpj) == 14:
        return "{}.{}.{}/{}-{}".format(
            cnpj[:2], cnpj[2:5], cnpj[5:8], cnpj[8:12], cnpj[12:]
        )
    return cnpj
