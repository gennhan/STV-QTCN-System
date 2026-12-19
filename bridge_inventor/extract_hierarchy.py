# -*- coding: utf-8 -*-
"""Khoang trong #4: Cau noi Read-Only Inventor 2021+ -> Cay phan cap + Dual-Channel
(dossier.json + geometry_1to1.dxf + preview.png).

Chay qua:
  conda run -n cad_py --no-capture-output python -X utf8 bridge_inventor/extract_hierarchy.py --out-dir workspace/<Ma_SP>/01_from_inventor [--filter-prefix 02.02.01]

Quy tac an toan bat buoc:
1. CHI DOC (Read-Only): Khong bao gio Save, Modify hay goi doc.Update2(True) len file nguon.
2. Kich hoat tung sheet can doc (sheet.Activate()) de tranh treo tren file 173 to.
3. TUYET DOI KHONG goi curve.ModelGeometry tren SectionDrawingView.DrawingCurves.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DXF_TRANSLATOR_CLSID = "{C24E3AC4-122E-11D5-8E91-0010B541CD80}"
DEFAULT_INI = Path(__file__).resolve().parent / "inventor_dxf_1to1.ini"

# Inventor DocumentTypeEnum
K_PART_DOC = 12290
K_ASSEMBLY_DOC = 12291
K_DRAWING_DOC = 12292
K_FILE_BROWSE_IO = 13059


def safe_filename(s: str) -> str:
    return re.sub(r'[<>:"/\\|?*\s]+', "_", (s or "UNKNOWN").strip()).strip("_") or "UNKNOWN"


def classify_sheet_type(sheet_name: str, part_number: str = "", has_parts_list: bool = False,
                        ref_doc_type: int | None = None) -> str:
    """Phan loai to ban ve: BL | BK | BVCT | TC | PCB | KM | BS | MUC_LUC."""
    up = f"{sheet_name} {part_number}".upper()
    if any(k in up for k in ("MỤC LỤC", "MUC LUC", "SƠ ĐỒ", "SO DO")):
        return "MUC_LUC"
    if re.search(r"\bPCB\b", up):
        return "PCB"
    if re.search(r"\bKM\b", up):
        return "KM"
    if re.search(r"\bBS\b", up):
        return "BS"
    if re.search(r"\bBK\b|BẢNG KÊ|BANG KE", up):
        return "BK"
    if re.search(r"\bBL\b|BẢN VẼ LẮP|BAN VE LAP", up):
        return "BL"
    if re.search(r"\bTC\b", up):
        return "TC"
    if ref_doc_type == K_ASSEMBLY_DOC:
        return "BK" if (has_parts_list and "BK" in up) else "BL"
    if has_parts_list and ref_doc_type is None:
        return "BK"
    return "BVCT"


def classify_bom_item(part_number: str, description: str = "") -> str:
    """Phan loai dong trong Bang ke (BK): BL (cum con) | TC (mua san) | BVCT (tu che)."""
    pn = (part_number or "").strip().upper()
    desc = (description or "").strip().upper()
    if not pn or pn.endswith(".TC") or pn == "TC" or any(k in desc for k in ("BU LÔNG", "BULONG", "VÍT", "ĐAI ỐC", "LONG ĐỀN", "VÒNG BI", "LÒ XO")):
        if pn.endswith(".00") or pn.endswith(".BL"):
            return "BL"
        if "TC" in pn or any(k in desc for k in ("BU LÔNG", "BULONG", "VÍT", "ĐAI ỐC", "LONG ĐỀN", "VÒNG BI", "DIN ", "ISO ")):
            return "TC"
    if pn.endswith(".00") or pn.endswith(".BL") or "CỤM" in desc:
        return "BL"
    return "BVCT"


def _read_iprops(model_doc) -> dict[str, Any]:
    """Doc iProperties an toan tu .ipt / .iam (Read-Only)."""
    info: dict[str, Any] = {"part_number": "", "title": "", "description": "", "material": "", "mass_kg": None, "bbox_mm": None}
    if model_doc is None:
        return info
    try:
        psets = model_doc.PropertySets
        dt = psets.Item("Design Tracking Properties")
        for prop_name, key in (("Part Number", "part_number"), ("Description", "description"), ("Material", "material")):
            try:
                info[key] = str(dt.Item(prop_name).Value or "").strip()
            except Exception:
                pass
        try:
            sm = psets.Item("Inventor Summary Information")
            info["title"] = str(sm.Item("Title").Value or "").strip()
        except Exception:
            pass
    except Exception:
        pass
    try:
        comp = model_doc.ComponentDefinition
        try:
            info["mass_kg"] = round(float(comp.MassProperties.Mass), 5)
        except Exception:
            pass
        try:
            rb = comp.RangeBox
            dx = abs(float(rb.MaxPoint.X) - float(rb.MinPoint.X)) * 10.0  # cm -> mm
            dy = abs(float(rb.MaxPoint.Y) - float(rb.MinPoint.Y)) * 10.0
            dz = abs(float(rb.MaxPoint.Z) - float(rb.MinPoint.Z)) * 10.0
            info["bbox_mm"] = [round(dx, 2), round(dy, 2), round(dz, 2)]
        except Exception:
            pass
    except Exception:
        pass
    return info


def _extract_sheet_annotations(sheet) -> dict[str, Any]:
    """Doc DrawingDimensions, HoleThreadNotes, SurfaceTextureSymbols, FeatureControlFrames, GeneralNotes, PartsLists, Views (Read-Only)."""
    dims, hole_notes, roughness, gdt, notes, parts_lists, views = [], [], [], [], [], [], []
    # Views metadata (NO curve.ModelGeometry!)
    try:
        for i in range(1, sheet.DrawingViews.Count + 1):
            v = sheet.DrawingViews.Item(i)
            views.append({
                "name": str(getattr(v, "Name", "") or ""),
                "scale": round(float(getattr(v, "Scale", 1.0)), 4),
                "scale_string": str(getattr(v, "ScaleString", "") or ""),
                "width_mm": round(float(getattr(v, "Width", 0.0)) * 10.0, 2),
                "height_mm": round(float(getattr(v, "Height", 0.0)) * 10.0, 2),
                "center_mm": [round(float(v.Center.X) * 10.0, 2), round(float(v.Center.Y) * 10.0, 2)] if hasattr(v, "Center") else None,
            })
    except Exception:
        pass

    # Dimensions
    try:
        for i in range(1, sheet.DrawingDimensions.Count + 1):
            d = sheet.DrawingDimensions.Item(i)
            plain = fmt = ""
            try:
                plain = str(d.Text.Text or "").strip()
                fmt = str(d.Text.FormattedText or "").strip()
            except Exception:
                pass
            try:
                val_mm = round(float(d.ModelValue) * 10.0, 3)  # Inventor internal unit = cm
            except Exception:
                val_mm = None
            tol_up = tol_lo = None
            hole_tol = shaft_tol = ""
            try:
                tol = d.Tolerance
                if tol and int(tol.ToleranceType) != 31233:
                    tol_up = round(float(tol.Upper) * 10.0, 4)
                    tol_lo = round(float(tol.Lower) * 10.0, 4)
                    hole_tol = str(getattr(tol, "HoleTolerance", "") or "").strip()
                    shaft_tol = str(getattr(tol, "ShaftTolerance", "") or "").strip()
            except Exception:
                pass
            dims.append({
                "text": re.sub(r"^n(?=\d)", "Ø", plain),
                "formatted_text": fmt,
                "model_value_mm": val_mm,
                "tol_upper_mm": tol_up,
                "tol_lower_mm": tol_lo,
                "hole_tolerance": hole_tol,
                "shaft_tolerance": shaft_tol,
            })
    except Exception:
        pass

    # Hole & Thread Notes
    try:
        for i in range(1, sheet.DrawingNotes.HoleThreadNotes.Count + 1):
            hn = sheet.DrawingNotes.HoleThreadNotes.Item(i)
            t = str(getattr(hn, "Text", "") or "").strip()
            if t:
                hole_notes.append(t)
    except Exception:
        pass

    # Surface Texture (Roughness)
    try:
        for i in range(1, sheet.SurfaceTextureSymbols.Count + 1):
            s = sheet.SurfaceTextureSymbols.Item(i)
            try:
                val = str(getattr(s, "MaximumRoughness", "") or getattr(s, "MinimumRoughness", "") or "").strip()
                if val:
                    roughness.append(val)
            except Exception:
                pass
    except Exception:
        pass

    # GD&T FeatureControlFrames
    try:
        for i in range(1, sheet.FeatureControlFrames.Count + 1):
            f = sheet.FeatureControlFrames.Item(i)
            rows_txt = []
            try:
                for r in range(1, f.FeatureControlFrameRows.Count + 1):
                    rr = f.FeatureControlFrameRows.Item(r)
                    rows_txt.append(f"{getattr(rr, 'GeometricCharacteristic', '')}:{getattr(rr, 'Tolerance', '')}|{getattr(rr, 'DatumOne', '')}")
            except Exception:
                pass
            gdt.append("; ".join(rows_txt) if rows_txt else str(getattr(f, "Notes", "") or f"FCF#{i}"))
    except Exception:
        pass

    # General Notes (YCKT)
    try:
        for i in range(1, sheet.DrawingNotes.GeneralNotes.Count + 1):
            n = sheet.DrawingNotes.GeneralNotes.Item(i)
            t = str(n.Text or "").strip()
            if t:
                notes.append(t)
    except Exception:
        pass

    # PartsLists (BK / BL)
    try:
        for i in range(1, sheet.PartsLists.Count + 1):
            pl = sheet.PartsLists.Item(i)
            cols = [str(pl.PartsListColumns.Item(c).Title or "").strip() for c in range(1, pl.PartsListColumns.Count + 1)]
            rows = []
            for r in range(1, pl.PartsListRows.Count + 1):
                row_obj = pl.PartsListRows.Item(r)
                vals = [str(row_obj.Item(c).Value or "").strip() for c in range(1, row_obj.Count + 1)]
                rows.append(dict(zip(cols, vals)))
            parts_lists.append({"columns": cols, "rows": rows})
    except Exception:
        pass

    # Title block date (e.g. "12/2026") and organization header (e.g. "HỌC VIỆN KỸ THUẬT QUÂN SỰ") from Inventor KTM title block
    tb_date = ""
    tb_org: list[str] = []
    org_kw = ("HỌC VIỆN", "TRUNG TÂM", "NHÀ MÁY", "CÔNG TY", "TỔNG CÔNG TY", "VIỆN ", "XÍ NGHIỆP", "PHÒNG ", "TỔNG CỤC")
    try:
        tb = sheet.TitleBlock
        if tb:
            for ti in range(1, tb.Definition.Sketch.TextBoxes.Count + 1):
                tbox = tb.Definition.Sketch.TextBoxes.Item(ti)
                res_txt = str(tb.GetResultText(tbox) or "").strip()
                if not tb_date and (re.match(r"^\d{1,2}/\d{2,4}$", res_txt) or re.match(r"^\d{1,2}/\d{1,2}/\d{2,4}$", res_txt)):
                    tb_date = res_txt
                up_txt = res_txt.upper()
                if len(res_txt) >= 6 and any(k in up_txt for k in org_kw) and res_txt not in tb_org:
                    tb_org.append(res_txt)
    except Exception:
        pass

    return {
        "views": views,
        "dimensions": dims,
        "hole_thread_notes": hole_notes,
        "roughness": [r for r in roughness if r],
        "gdt": gdt,
        "general_notes": notes,
        "parts_lists": parts_lists,
        "title_block_date": tb_date,
        "title_block_org": tb_org,
    }


def _set_nvm_option(options, key: str, value) -> None:
    """Safely set or overwrite a key on an Inventor NameValueMap (pywin32 late-bound COM)."""
    import pythoncom

    key_str = str(key)
    existing: set[str] = set()
    try:
        cnt = int(getattr(options, "Count", 0) or 0)
        for i in range(1, cnt + 1):
            existing.add(str(options.Name(i)))
    except Exception:
        pass

    oleobj = getattr(options, "_oleobj_", None)
    if key_str in existing and oleobj is not None:
        dispid = oleobj.GetIDsOfNames("Value")
        oleobj.Invoke(dispid, 0, pythoncom.DISPATCH_PROPERTYPUT, 0, key_str, value)
        return
    try:
        options.Add(key_str, value)
    except Exception:
        if oleobj is not None:
            dispid = oleobj.GetIDsOfNames("Value")
            oleobj.Invoke(dispid, 0, pythoncom.DISPATCH_PROPERTYPUT, 0, key_str, value)
        else:
            raise


def _export_active_sheet_dxf(app, doc, out_dxf: Path, ini_path: Path) -> tuple[bool, str]:
    """Xuat sheet dang Activate ra DXF Model Space 1:1 qua DXF Translator Add-in (Read-Only)."""
    try:
        dxf_addin = app.ApplicationAddIns.ItemById(DXF_TRANSLATOR_CLSID)
        ctx = app.TransientObjects.CreateTranslationContext()
        ctx.Type = K_FILE_BROWSE_IO
        opts = app.TransientObjects.CreateNameValueMap()
        med = app.TransientObjects.CreateDataMedium()
        out_dxf.parent.mkdir(parents=True, exist_ok=True)
        med.FileName = str(out_dxf.resolve())
        if dxf_addin.HasSaveCopyAsOptions(doc, ctx, opts):
            _set_nvm_option(opts, "Export_Acad_IniFile", str(ini_path.resolve()))
        dxf_addin.SaveCopyAs(doc, ctx, opts, med)
        ok = out_dxf.is_file() and out_dxf.stat().st_size > 0
        return ok, "" if ok else "SaveCopyAs completed without creating file"
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


def _export_active_sheet_png(app, out_png: Path, width: int = 2400, height: int = 1700) -> bool:
    try:
        out_png.parent.mkdir(parents=True, exist_ok=True)
        view = app.ActiveView
        view.Fit(True)
        view.SaveAsBitmap(str(out_png.resolve()), width, height)
        return out_png.is_file() and out_png.stat().st_size > 0
    except Exception:
        return False


def extract_from_live_inventor(out_dir: Path, filter_prefix: str = "", sheet_indices: list[int] | None = None,
                               ini_path: Path = DEFAULT_INI, export_dxf: bool = True, export_png: bool = True) -> dict[str, Any]:
    """Doc ActiveDocument (.idw) dang mo trong Inventor 2021+ o che do Read-Only."""
    import win32com.client

    app = win32com.client.GetActiveObject("Inventor.Application")
    doc = app.ActiveDocument
    if int(doc.DocumentType) != K_DRAWING_DOC:
        raise RuntimeError("ActiveDocument trong Inventor khong phai ban ve .idw!")

    prev_silent = bool(app.SilentOperation)
    orig_sheet = doc.ActiveSheet
    app.SilentOperation = True
    out_dir.mkdir(parents=True, exist_ok=True)
    parts_dir = out_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)

    manifest_sheets = []
    try:
        total_sheets = int(doc.Sheets.Count)
        target_idxs = sheet_indices if sheet_indices else list(range(1, total_sheets + 1))

        for idx in target_idxs:
            if idx < 1 or idx > total_sheets:
                continue
            sh = doc.Sheets.Item(idx)
            sh_name = str(sh.Name or f"Sheet:{idx}")
            if filter_prefix and filter_prefix.lower() not in sh_name.lower():
                continue

            # Activate ONLY matched sheet (never Update2 entire 173-sheet drawing!)
            sh.Activate()

            # Read primary referenced model document safely (WITHOUT touching SectionDrawingView.DrawingCurves!)
            ref_doc = None
            ref_doc_type = None
            ref_path = ""
            try:
                if sh.DrawingViews.Count > 0:
                    v1 = sh.DrawingViews.Item(1)
                    ref_doc = v1.ReferencedDocumentDescriptor.ReferencedDocument
                    ref_doc_type = int(ref_doc.DocumentType)
                    ref_path = str(ref_doc.FullFileName or "")
            except Exception:
                pass

            iprops = _read_iprops(ref_doc)
            annots = _extract_sheet_annotations(sh)
            stype = classify_sheet_type(sh_name, iprops["part_number"], bool(annots["parts_lists"]), ref_doc_type)

            code = iprops["part_number"] or sh_name.split(":")[0].strip()
            slug = safe_filename(f"{idx:03d}_{code}")
            p_dir = parts_dir / slug
            p_dir.mkdir(parents=True, exist_ok=True)

            dxf_ok = False
            dxf_err = ""
            png_ok = False
            dxf_file = p_dir / "geometry_1to1.dxf"
            png_file = p_dir / "preview.png"
            if export_dxf and stype in ("BVCT", "BL"):
                dxf_ok, dxf_err = _export_active_sheet_dxf(app, doc, dxf_file, ini_path)
            if export_png:
                png_ok = _export_active_sheet_png(app, png_file)

            dossier = {
                "schema": "stv.dossier/1.0",
                "sheet_index": idx,
                "sheet_name": sh_name,
                "sheet_type": stype,
                "code": code,
                "name": iprops["description"] or iprops["title"] or sh_name,
                "material": iprops["material"],
                "mass_kg": iprops["mass_kg"],
                "bbox_mm": iprops["bbox_mm"],
                "referenced_model": ref_path,
                "dxf_1to1": str(dxf_file) if dxf_ok else "",
                "dxf_export_error": dxf_err,
                "preview_png": str(png_file) if png_ok else "",
                **annots,
            }
            dossier_file = p_dir / "dossier.json"
            dossier_file.write_text(json.dumps(dossier, ensure_ascii=False, indent=2), encoding="utf-8")

            manifest_sheets.append({
                "sheet_index": idx,
                "sheet_name": sh_name,
                "sheet_type": stype,
                "code": code,
                "name": dossier["name"],
                "material": dossier["material"],
                "bbox_mm": dossier["bbox_mm"],
                "dossier": str(dossier_file),
                "dxf_1to1": dossier["dxf_1to1"],
                "preview_png": dossier["preview_png"],
            })
    finally:
        try:
            orig_sheet.Activate()
        except Exception:
            pass
        app.SilentOperation = prev_silent

    manifest = {
        "schema": "stv.hierarchy_manifest/1.0",
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_idw": str(doc.FullFileName),
        "total_idw_sheets": int(doc.Sheets.Count),
        "extracted_count": len(manifest_sheets),
        "filter_prefix": filter_prefix,
        "sheets": manifest_sheets,
    }
    m_path = out_dir / "hierarchy_manifest.json"
    m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def generate_mock_pilot(out_dir: Path) -> dict[str, Any]:
    """Sinh du lieu mo phong Cum Pilot 02.02.01 (khong mo Inventor) de kiem thu offline pipeline."""
    import ezdxf

    out_dir.mkdir(parents=True, exist_ok=True)
    parts_dir = out_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)

    # Create clean 1:1 DXF for Truc chinh Ø12 x 42 mm (stepped shaft)
    shaft_dir = parts_dir / "01_Truc_chinh"
    shaft_dir.mkdir(parents=True, exist_ok=True)
    dxf_shaft = shaft_dir / "geometry_1to1.dxf"
    doc = ezdxf.new("R2018")
    msp = doc.modelspace()
    # Axis line
    msp.add_line((-3, 0), (45, 0), dxfattribs={"layer": "Duong tam"})
    # Stepped shaft profile: left Ø12 (x=0..16), right Ø8 (x=16..42)
    pts = [(0, -6), (16, -6), (16, -4), (42, -4), (42, 4), (16, 4), (16, 6), (0, 6)]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "Net dam"})
    msp.add_line((16, -4), (16, 4), dxfattribs={"layer": "Net dam"})
    doc.saveas(str(dxf_shaft))

    shaft_dossier = {
        "schema": "stv.dossier/1.0",
        "sheet_index": 57,
        "sheet_name": "19.TB-MP-HLCTĐK.02.02.01.01 - Trục chính",
        "sheet_type": "BVCT",
        "code": "19.TB-MP-HLCTĐK.02.02.01.01",
        "parent_assembly_code": "19.TB-MP-HLCTĐK.02.02.01.00",
        "name": "Trục chính",
        "material": "Thép C45 TCVN 1766-75",
        "mass_kg": 0.032,
        "bbox_mm": [12.0, 12.0, 42.0],
        "dxf_1to1": str(dxf_shaft),
        "dimensions": [
            {"text": "Ø12h7", "model_value_mm": 12.0, "tol_upper_mm": 0.0, "tol_lower_mm": -0.018},
            {"text": "Ø8", "model_value_mm": 8.0, "tol_upper_mm": 0.0, "tol_lower_mm": -0.05},
            {"text": "42", "model_value_mm": 42.0, "tol_upper_mm": 0.1, "tol_lower_mm": -0.1},
        ],
        "roughness": ["Ra1,6"],
        "gdt": [],
        "general_notes": ["Cạnh sắc vát 0,5×45°", "Nhiệt luyện đạt 35-40 HRC"],
    }
    (shaft_dir / "dossier.json").write_text(json.dumps(shaft_dossier, ensure_ascii=False, indent=2), encoding="utf-8")

    # Create clean 1:1 DXF for De nhom 26x45x4 (2 slots pitch 34)
    plate_dir = parts_dir / "02_De_nhom"
    plate_dir.mkdir(parents=True, exist_ok=True)
    dxf_plate = plate_dir / "geometry_1to1.dxf"
    doc2 = ezdxf.new("R2018")
    msp2 = doc2.modelspace()
    msp2.add_lwpolyline([(0, 0), (45, 0), (45, 26), (0, 26)], close=True, dxfattribs={"layer": "Net dam"})
    msp2.add_circle((5.5, 13), 2.75, dxfattribs={"layer": "Net dam"})
    msp2.add_circle((39.5, 13), 2.75, dxfattribs={"layer": "Net dam"})
    msp2.add_line((-2, 13), (47, 13), dxfattribs={"layer": "Duong tam"})
    doc2.saveas(str(dxf_plate))

    plate_dossier = {
        "schema": "stv.dossier/1.0",
        "sheet_index": 58,
        "sheet_name": "19.TB-MP-HLCTĐK.02.02.01.02 - Đế nhôm",
        "sheet_type": "BVCT",
        "code": "19.TB-MP-HLCTĐK.02.02.01.02",
        "parent_assembly_code": "19.TB-MP-HLCTĐK.02.02.01.00",
        "name": "Đế nhôm",
        "material": "Nhôm 6061 TCVN 5910-1995",
        "mass_kg": 0.012,
        "bbox_mm": [4.0, 26.0, 45.0],
        "dxf_1to1": str(dxf_plate),
        "dimensions": [
            {"text": "45", "model_value_mm": 45.0},
            {"text": "26", "model_value_mm": 26.0},
            {"text": "34±0,1", "model_value_mm": 34.0},
            {"text": "2×Ø5,5", "model_value_mm": 5.5},
        ],
        "roughness": ["Ra3,2"],
        "gdt": [],
        "general_notes": ["Anode đen mờ"],
    }
    (plate_dir / "dossier.json").write_text(json.dumps(plate_dossier, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "schema": "stv.hierarchy_manifest/1.0",
        "mock": True,
        "extracted_count": 2,
        "sheets": [
            {"sheet_index": 57, "sheet_type": "BVCT", "code": shaft_dossier["code"], "name": "Trục chính", "dossier": str(shaft_dir / "dossier.json"), "dxf_1to1": str(dxf_shaft)},
            {"sheet_index": 58, "sheet_type": "BVCT", "code": plate_dossier["code"], "name": "Đế nhôm", "dossier": str(plate_dir / "dossier.json"), "dxf_1to1": str(dxf_plate)},
        ],
    }
    (out_dir / "hierarchy_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main():
    ap = argparse.ArgumentParser(description="Bridge Inventor Read-Only Extractor")
    ap.add_argument("--out-dir", required=True, help="Thu muc dich (vd workspace/02.02.01/01_from_inventor)")
    ap.add_argument("--filter-prefix", default="", help="Loc theo ten/ky hieu sheet (vd 02.02.01)")
    ap.add_argument("--sheets", default="", help="Danh sach so thu tu sheet cach nhau bang dau phay (vd 55,56,57)")
    ap.add_argument("--ini", default=str(DEFAULT_INI), help="Duong dan file inventor_dxf_1to1.ini")
    ap.add_argument("--no-dxf", action="store_true")
    ap.add_argument("--no-png", action="store_true")
    ap.add_argument("--mock-pilot", action="store_true", help="Sinh du lieu gia lap Pilot 02.02.01 de test offline")
    a = ap.parse_args()

    out_dir = Path(a.out_dir)
    if a.mock_pilot:
        m = generate_mock_pilot(out_dir)
        print(f"STATUS: OK (MOCK) | extracted={m['extracted_count']} | manifest={out_dir / 'hierarchy_manifest.json'}")
        return

    idxs = [int(x.strip()) for x in a.sheets.split(",") if x.strip()] if a.sheets else None
    m = extract_from_live_inventor(
        out_dir,
        filter_prefix=a.filter_prefix,
        sheet_indices=idxs,
        ini_path=Path(a.ini),
        export_dxf=not a.no_dxf,
        export_png=not a.no_png,
    )
    print(f"STATUS: OK | source={m['source_idw']} | extracted={m['extracted_count']}/{m['total_idw_sheets']}")
    print(f"MANIFEST: {out_dir / 'hierarchy_manifest.json'}")


if __name__ == "__main__":
    main()
