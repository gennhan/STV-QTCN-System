# -*- coding: utf-8 -*-
"""Bo bien dich khung bieu mau QTCN co quan (khung_qtcn.json + fixture_blocks.json)
sang dac ta chuan stv.dwg/1.0 cua skill autocad-stv.

Ho tro:
- Sinh tung to rieng: BIA, QDC, PTT, PNC, PLR, FIXTURE_LIB
- Bien dich tron bo ho so qtcn_plan/1.0 (da phan trang qua capp_engine.paginator)
  thanh 1 spec da-to (multi-sheet tuong thich STVPlot V2.5) hoac tung to + file lo.txt.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

KHUNG_JSON = ROOT / "templates_cad" / "dwt_generated" / "khung_qtcn.json"
FIXTURE_JSON = ROOT / "templates_cad" / "blocks_fixture" / "fixture_blocks.json"
BASE_TEMPLATE_DXF = ROOT / "templates_cad" / "dwt_generated" / "STV_QTCN_Base.dxf"


def compute_pnc_zones(steps: list[str] | None, khung: dict | None = None) -> tuple[list[float], list[float]]:
    """Tinh dong vung sketch_zone va steps_zone theo do dai NOI DUNG CONG VIEC
    de toi da hoa ty le hinh ve 2D (phu kin vung ve) ma khong cham chan trang."""
    import math
    lp = (khung or {}).get("forms", {}).get("PNC", {}).get("left_panel", {})
    base_sk = list(lp.get("sketch_zone", [22.0, 74.0, 154.5, 166.0]))
    base_st = list(lp.get("steps_zone", [22.0, 32.0, 154.5, 72.0]))
    st_list = [str(s) for s in (steps or []) if str(s).strip()]
    if not st_list:
        return [base_sk[0], 38.0, base_sk[2], 165.5], base_st

    # Conservative line estimate for MTEXT width=132.5mm, height=2.75mm (~64 chars/line, ~5.2mm/line)
    n_lines = 1 + sum(max(1, math.ceil((len(s) + 2) / 64.0)) for s in st_list)
    needed_h = n_lines * 5.2 + 5.0
    steps_top = round(min(76.0, max(52.0, 32.0 + needed_h)), 1)
    sketch_y0 = round(steps_top + 2.5, 1)
    return [base_sk[0], sketch_y0, base_sk[2], 163.0], [base_st[0], base_st[1], base_st[2], steps_top]


def _fit_wf(text: str, height: float, max_width: float, default_wf: float = 0.88, min_wf: float = 0.52) -> float:
    """Tu dong co width_factor de chu tuyet doi khong tran o."""
    s = str(text or "")
    if not s or max_width <= 0:
        return default_wf
    # Real Arial glyph width: uppercase/digits/codes are ~0.76*h, mixed Vietnamese ~0.68*h
    upper_cnt = sum(1 for c in s if c.isupper() or c.isdigit() or c in "-._/")
    char_k = 0.77 if (upper_cnt / max(1, len(s))) >= 0.6 else 0.70
    est = len(s) * height * char_k * default_wf
    if est <= max_width:
        return default_wf
    return round(max(min_wf, default_wf * (max_width / est)), 3)


def load_configs():
    khung = json.loads(KHUNG_JSON.read_text(encoding="utf-8"))
    fixtures = json.loads(FIXTURE_JSON.read_text(encoding="utf-8"))
    return khung, fixtures


def _line(x1, y1, x2, y2, layer="Net manh", **kw):
    d = {"type": "line", "layer": layer, "start": [round(x1, 3), round(y1, 3)], "end": [round(x2, 3), round(y2, 3)]}
    d.update(kw)
    return d


def _rect(x0, y0, x1, y1, layer="Khung ten", **kw):
    d = {"type": "rectangle", "layer": layer, "p1": [round(x0, 3), round(y0, 3)], "p2": [round(x1, 3), round(y1, 3)]}
    d.update(kw)
    return d


def _text(x, y, text, height=2.5, align="trai_giua", layer="Chu", width_factor=0.92, **kw):
    d = {
        "type": "text",
        "layer": layer,
        "point": [round(x, 3), round(y, 3)],
        "text": str(text),
        "height": float(height),
        "align": align,
        "width_factor": float(width_factor),
    }
    d.update(kw)
    return d


def _mtext(x, y, width, text, height=2.5, layer="Chu", **kw):
    d = {
        "type": "mtext",
        "layer": layer,
        "point": [round(x, 3), round(y, 3)],
        "width": float(width),
        "text": str(text),
        "height": float(height),
    }
    d.update(kw)
    return d


def _offset_entity(e: dict, ox: float, oy: float) -> dict:
    """Dich toa do entity theo (ox, oy) khi ghep nhieu to tren cung Model Space."""
    if abs(ox) < 1e-9 and abs(oy) < 1e-9:
        return dict(e)
    d = dict(e)
    for k in ("start", "end", "center", "point", "p1", "p2", "dimline", "chord", "text_point"):
        if k in d and isinstance(d[k], (list, tuple)) and len(d[k]) >= 2:
            d[k] = [round(float(d[k][0]) + ox, 3), round(float(d[k][1]) + oy, 3)]
    if "points" in d and isinstance(d["points"], list):
        d["points"] = [[round(float(p[0]) + ox, 3), round(float(p[1]) + oy, 3)] for p in d["points"]]
    if "boundary" in d and isinstance(d["boundary"], list):
        d["boundary"] = [[[round(float(p[0]) + ox, 3), round(float(p[1]) + oy, 3)] for p in loop] for loop in d["boundary"]]
    return d


def _base_spec(khung, title, required_layers=None):
    sh = khung["sheet"]
    req = required_layers or ["Khung ten", "Net manh", "Chu"]
    return {
        "schema": "stv.dwg/1.0",
        "metadata": {
            "title": title,
            "units": "mm",
            "profile": "thiet-ke",
            "kho_giay": sh["paper"],
            "nhom_net": sh["line_group"],
            "nguon": "Bien dich tu templates_cad/dwt_generated/khung_qtcn.json (hoc tu Mau QTCN 1.dwg)",
        },
        "layers": list(sh["extra_layers"]),
        "blocks": {},
        "entities": [],
        "validation": {"required_layers": req},
    }


def _add_outer_frame(spec, khung, ox=0.0, oy=0.0):
    """Them block khung ngoai A4 ngang 297x210 (tuong thich STVPlot V2.5) + khung trong 272x200."""
    sh = khung["sheet"]
    w, h = sh["width"], sh["height"]
    x0, y0, x1, y1 = sh["inner_box"]
    bname = "STV_KHUNG_QTCN_A4N"
    if bname not in spec["blocks"]:
        spec["blocks"][bname] = {
            "base": [0.0, 0.0],
            "entities": [
                _rect(0.0, 0.0, w, h, layer="Net manh"),
                _rect(x0, y0, x1, y1, layer="Khung ten"),
            ],
        }
    spec["entities"].append({"type": "insert", "layer": "Khung ten", "name": bname, "point": [round(ox, 3), round(oy, 3)]})


def _add_header_and_footer(spec, khung, data, ox=0.0, oy=0.0):
    """Ve Header (Khung QT chung) + Footer (Khung ten QT) theo toa do chinh xac cua co quan."""
    ents = spec["entities"]
    hdr = khung["header"]
    ftr = khung["footer"]
    defs = khung["agency_defaults"]

    hx = hdr["x_lines"]
    hy0, hym, hy1 = hdr["y_lines"]
    ents.append(_line(ox + hx[0], oy + hy0, ox + hx[-1], oy + hy0, layer="Khung ten"))
    ents.append(_line(ox + hx[0], oy + hym, ox + hx[1], oy + hym, layer="Net manh"))
    ents.append(_line(ox + hx[2], oy + hym, ox + hx[-1], oy + hym, layer="Net manh"))
    for x in hx[1:-1]:
        ents.append(_line(ox + x, oy + hy0, ox + x, oy + hy1, layer="Net manh"))

    don_vi = data.get("don_vi", defs["don_vi"])
    bo_phan = data.get("bo_phan", defs["bo_phan"])
    dv_s = f"Đơn vị: {don_vi}"
    bp_s = f"Bộ phận: {bo_phan}"
    ents.append(_text(ox + 21.5, oy + 200.75, dv_s, height=2.8, align="trai_giua", width_factor=_fit_wf(dv_s, 2.8, 47.0, 0.94, min_wf=0.55)))
    ents.append(_text(ox + 21.5, oy + 192.25, bp_s, height=2.8, align="trai_giua", width_factor=_fit_wf(bp_s, 2.8, 47.0, 0.95, min_wf=0.55)))
    ents.append(_text(ox + 154.0, oy + 194.6, "Ký hiệu chi tiết:", height=2.3, align="trai_giua", width_factor=0.92))
    ents.append(_text(ox + 223.6, oy + 203.1, "Vật liệu:", height=2.3, align="trai_giua", width_factor=0.92))
    ents.append(_text(ox + 223.6, oy + 194.6, "Ký hiệu SP:", height=2.3, align="trai_giua", width_factor=0.92))

    tieu_de = str(data.get("tieu_de", "TIẾN TRÌNH CÔNG NGHỆ"))
    lines_td = tieu_de.split("\n")
    if len(lines_td) == 1:
        h0 = 2.8 if len(lines_td[0]) > 34 else 3.6
        wf0 = _fit_wf(lines_td[0], h0, 78.0, 0.95, min_wf=0.45)
        ents.append(_text(ox + 111.5, oy + 196.5, lines_td[0], height=h0, align="giua", width_factor=wf0))
    else:
        h1 = 2.7 if len(lines_td[0]) > 34 else 3.2
        h2 = 2.4 if len(lines_td[1]) > 34 else 3.0
        wf1 = _fit_wf(lines_td[0], h1, 78.0, 0.94, min_wf=0.45)
        wf2 = _fit_wf(lines_td[1], h2, 78.0, 0.94, min_wf=0.45)
        ents.append(_text(ox + 111.5, oy + 200.4, lines_td[0], height=h1, align="giua", width_factor=wf1))
        ents.append(_text(ox + 111.5, oy + 192.6, lines_td[1], height=h2, align="giua", width_factor=wf2))

    ten_ct = str(data.get("ten_chi_tiet", ""))
    ten_prefix = str(data.get("ten_label_prefix") or "Tên cụm, nhóm, chi tiết: ")
    ten_lbl = f"{ten_prefix}{ten_ct}"
    if len(ten_lbl) > 42:
        ents.append(_text(ox + 154.0, oy + 203.1, ten_prefix.strip(), height=2.2, align="trai_giua", width_factor=0.90))
        h_ct = 2.2 if len(ten_ct) > 34 else 2.5
        ents.append(_text(ox + 154.0, oy + 198.8, ten_ct, height=h_ct, align="trai_giua", width_factor=_fit_wf(ten_ct, h_ct, 66.5, 0.90, min_wf=0.42)))
    else:
        ents.append(_text(ox + 154.0, oy + 200.75, ten_lbl, height=2.6, align="trai_giua", width_factor=_fit_wf(ten_lbl, 2.6, 66.5, 0.90, min_wf=0.45)))
    if data.get("ky_hieu_chi_tiet"):
        kh_ct = str(data["ky_hieu_chi_tiet"])
        ents.append(_text(ox + 154.0, oy + 190.4, kh_ct, height=2.6, align="trai_giua", width_factor=_fit_wf(kh_ct, 2.6, 66.5, 0.92, min_wf=0.45)))
    if data.get("vat_lieu"):
        vl = str(data["vat_lieu"])
        h_vl = 2.2 if len(vl) >= 28 else 2.5
        ents.append(_text(ox + 223.6, oy + 198.9, vl, height=h_vl, align="trai_giua", width_factor=_fit_wf(vl, h_vl, 45.8, 0.90, min_wf=0.42)))
    if data.get("ky_hieu_sp"):
        kh_sp = str(data["ky_hieu_sp"])
        ents.append(_text(ox + 223.6, oy + 190.4, kh_sp, height=2.5, align="trai_giua", width_factor=_fit_wf(kh_sp, 2.5, 47.5, 0.90, min_wf=0.42)))

    so_to = data.get("so_to", "")
    to_so = data.get("to_so", "")
    st_s, ts_s = f"Số tờ: {so_to}", f"Tờ số: {to_so}"
    ents.append(_text(ox + 274.0, oy + 200.75, st_s, height=2.6, align="trai_giua", width_factor=_fit_wf(st_s, 2.6, 17.0, 0.92, min_wf=0.55)))
    ents.append(_text(ox + 274.0, oy + 192.25, ts_s, height=2.6, align="trai_giua", width_factor=_fit_wf(ts_s, 2.6, 17.0, 0.92, min_wf=0.55)))

    fx = ftr["x_lines"]
    fy = ftr["y_lines"]
    ents.append(_line(ox + fx[0], oy + fy[-1], ox + fx[-1], oy + fy[-1], layer="Khung ten"))
    for y in fy[1:-1]:
        ents.append(_line(ox + fx[0], oy + y, ox + fx[-1], oy + y, layer="Net manh"))
    for x in fx[1:-1]:
        lay = "Khung ten" if abs(x - 169.0) < 0.1 else "Net manh"
        ents.append(_line(ox + x, oy + fy[0], ox + x, oy + fy[-1], layer=lay))

    for bh in ftr["bottom_headers"]:
        ents.append(_text(ox + bh["x"], oy + bh["y"], bh["text"], height=2.6, align="giua", width_factor=0.92))

    signers = dict(defs["nguoi_ky_mac_dinh"])
    signers.update(data.get("nguoi_ky") or {})
    date_raw = data.get("ngay_ky") or defs.get("ngay_ky_mac_dinh", "")
    acols = ftr["approval_cols"]
    for row in ftr["approval_rows"]:
        yc = oy + row["y_center"]
        ents.append(_text(ox + acols["role_x"], yc, row["label"], height=2.7, align="trai_giua", width_factor=0.95))
        val = signers.get(row["role_key"], "")
        if val:
            ents.append(_text(ox + acols["name_x"], yc, val, height=2.7, align="trai_giua", width_factor=_fit_wf(val, 2.7, 43.0, 0.95, min_wf=0.60)))
        dval = date_raw.get(row["role_key"], "") if isinstance(date_raw, dict) else str(date_raw or "")
        if dval:
            dwf = _fit_wf(dval, 2.4, 11.8, default_wf=0.90, min_wf=0.52)
            ents.append(_text(ox + acols["date_x"], yc, dval, height=2.4, align="giua", width_factor=dwf))


def append_bia_sheet(spec, khung, data, ox=0.0, oy=0.0):
    """Trang bia: dung style chu thang dung 'To bia QT' (khong in nghieng)."""
    defs = khung["agency_defaults"]
    f = khung["forms"]["BIA"]["fields"]
    _add_outer_frame(spec, khung, ox, oy)
    ents = spec["entities"]
    upright = {"text_style": "To bia QT"}

    dv1 = str(data.get("don_vi_line_1") or defs["don_vi_bia_dong_1"])
    dv2 = str(data.get("don_vi_line_2") or defs["don_vi_bia_dong_2"])
    h_dv1 = f["don_vi_line_1"]["height"]
    h_dv2 = f["don_vi_line_2"]["height"]
    wf_dv1 = _fit_wf(dv1, h_dv1, 240.0, default_wf=1.0, min_wf=0.65)
    wf_dv2 = _fit_wf(dv2, h_dv2, 240.0, default_wf=1.0, min_wf=0.65)
    ents.append(_text(ox + f["don_vi_line_1"]["center"][0], oy + f["don_vi_line_1"]["center"][1], dv1, height=h_dv1, align="giua", width_factor=wf_dv1, **upright))
    ents.append(_text(ox + f["don_vi_line_2"]["center"][0], oy + f["don_vi_line_2"]["center"][1], dv2, height=h_dv2, align="giua", width_factor=wf_dv2, **upright))
    # Dynamic divider line proportional to header unit text width (min 48mm, max 88mm)
    div_half = min(44.0, max(24.0, max(len(dv1) * h_dv1 * wf_dv1, len(dv2) * h_dv2 * wf_dv2) * 0.28))
    div_y = f["divider_line"]["start"][1]
    div_cx = f["don_vi_line_1"]["center"][0]
    ents.append(_line(ox + div_cx - div_half, oy + div_y, ox + div_cx + div_half, oy + div_y, layer="Net dam"))

    td_bia = str(data.get("tieu_de_chinh", "QUY TRÌNH CÔNG NGHỆ SẢN XUẤT CHI TIẾT"))
    h_td = f["tieu_de_chinh"]["height"]
    ents.append(_text(ox + f["tieu_de_chinh"]["center"][0], oy + f["tieu_de_chinh"]["center"][1], td_bia, height=h_td, align="giua", width_factor=_fit_wf(td_bia, h_td, 244.0, default_wf=1.0, min_wf=0.62), **upright))
    ten_dt_bia = str(data.get("ten_doi_tuong", "TÊN CHI TIẾT: ..."))
    h_bia_dt = f["ten_doi_tuong"]["height"]
    wf_bia_dt = _fit_wf(ten_dt_bia, h_bia_dt, 244.0, default_wf=1.0, min_wf=0.58)
    ents.append(_text(ox + f["ten_doi_tuong"]["center"][0], oy + f["ten_doi_tuong"]["center"][1], ten_dt_bia, height=h_bia_dt, align="giua", width_factor=wf_bia_dt, **upright))
    kh_bia = f"Ký hiệu: {data.get('ky_hieu', '')}"
    h_kh = f["ky_hieu"]["height"]
    ents.append(_text(ox + f["ky_hieu"]["center"][0], oy + f["ky_hieu"]["center"][1], kh_bia, height=h_kh, align="giua", width_factor=_fit_wf(kh_bia, h_kh, 244.0, default_wf=1.0, min_wf=0.65), **upright))
    ents.append(_text(ox + f["so_to"]["center"][0], oy + f["so_to"]["center"][1], f"Số tờ: {data.get('so_to', '')}", height=f["so_to"]["height"], align="giua", width_factor=1.0, **upright))
    ents.append(_text(ox + f["nam"]["center"][0], oy + f["nam"]["center"][1], f"Năm {data.get('nam', '2026')}", height=f["nam"]["height"], align="giua", width_factor=1.0, **upright))


def compose_bvcn_for_plan(plan: dict, dxf_path: Path | None, dossier_dims: list | None = None, khung: dict | None = None) -> dict:
    """Tu dong dung hinh ve 2D toan kho cho to BAN VE CONG NGHE (BVCN - To so: 01).
    Dung full-width drawing_zone cho chi tiet don, va drawing_zone_with_bom khi cum/tong lap co bang ke.
    """
    if dxf_path is None or not Path(dxf_path).is_file():
        return {"sketch_entities": [], "scale": 1.0}
    from sketch_composer.composer import compose_operation_sketch

    kcfg = khung or load_configs()[0]
    bv = kcfg["forms"]["BVCN"]
    doc_type = plan.get("document_type", "manufacture_part")
    is_asm = doc_type in ("assembly", "manufacture_subassembly")
    has_bom = bool(plan.get("part_info", {}).get("bom_items")) or (
        is_asm and any(op.get("materials_list") for op in plan.get("operations", []))
    )
    zone = list(bv["drawing_zone_with_bom"] if has_bom else bv["drawing_zone"])
    sk = compose_operation_sketch(
        Path(dxf_path),
        machined_selectors=[],
        fixture_placements=[],
        op_dimensions=[],
        sketch_zone=zone,
        pad_xy=(14.0, 12.0),
        auto_overall_dims=True,
        compact_views=True,
        base_layer="Net dam",
        auto_centerlines=True,
        auto_feature_dims=not is_asm,
        max_feature_dims=0 if is_asm else 4,
        dossier_dims=dossier_dims or [],
    )
    plan["_composed_bvcn_entities"] = sk["sketch_entities"]
    return sk


def append_bvcn_sheet(spec, khung, data, ox=0.0, oy=0.0):
    """Trang Ban ve Cong nghe (To so: 01, ngay sau Trang Bia theo 27/27 quyen Mau QTCN 1.dwg)."""
    bv = khung["forms"]["BVCN"]
    _add_outer_frame(spec, khung, ox, oy)
    hdr_data = dict(data)
    hdr_data.setdefault("tieu_de", bv.get("default_header_title", "BẢN VẼ CÔNG NGHỆ\n(HOẶC BẢN VẼ TỔNG LẮP, BẢN VẼ SỬA CHỮA)"))
    _add_header_and_footer(spec, khung, hdr_data, ox, oy)

    ents = spec["entities"]
    for se in data.get("bvcn_entities", []):
        ents.append(_offset_entity(se, ox, oy))

    # Optional compact BOM / Parts List table (right side, for assemblies/subassemblies)
    bom_items = list(data.get("bom_items") or [])
    if bom_items:
        bz = bv.get("bom_zone", [202.0, 34.0, 289.0, 146.0])
        cols = [
            ("pos", "VT", bz[0], bz[0] + 8.0, "giua"),
            ("ten", "Tên gọi", bz[0] + 8.0, bz[0] + 40.0, "trai_giua"),
            ("ky_hieu", "Ký hiệu", bz[0] + 40.0, bz[2] - 11.0, "trai_giua"),
            ("so_luong", "S.lg", bz[2] - 11.0, bz[2], "giua"),
        ]
        max_rows = min(len(bom_items), 16)
        row_h = 6.0
        hdr_h = 6.5
        y_bot = bz[1]
        y_top = y_bot + hdr_h + max_rows * row_h
        if y_top > 184.0:
            row_h = max(4.8, (184.0 - y_bot - hdr_h) / max(1, max_rows))
            y_top = y_bot + hdr_h + max_rows * row_h
        # Outer box & header separator
        ents.append(_rect(ox + bz[0], oy + y_bot, ox + bz[2], oy + y_top, layer="Khung ten"))
        y_hdr_bot = y_top - hdr_h
        ents.append(_line(ox + bz[0], oy + y_hdr_bot, ox + bz[2], oy + y_hdr_bot, layer="Khung ten"))
        for _, title_c, cx0, cx1, _ in cols:
            if cx0 > bz[0] + 0.1:
                ents.append(_line(ox + cx0, oy + y_bot, ox + cx0, oy + y_top, layer="Net manh"))
            ents.append(_text(ox + (cx0 + cx1) / 2.0, oy + (y_top + y_hdr_bot) / 2.0, title_c, height=2.5, align="giua", width_factor=0.92))
        for r_idx, item in enumerate(bom_items[:max_rows]):
            yr_top = y_hdr_bot - r_idx * row_h
            yr_bot = yr_top - row_h
            if r_idx < max_rows - 1:
                ents.append(_line(ox + bz[0], oy + yr_bot, ox + bz[2], oy + yr_bot, layer="Net manh"))
            yc = oy + (yr_top + yr_bot) / 2.0
            for key_c, _, cx0, cx1, al_c in cols:
                val = str(item.get(key_c, "") or "").strip()
                if not val:
                    continue
                cw = cx1 - cx0
                xp = ox + ((cx0 + cx1) / 2.0 if al_c == "giua" else cx0 + 1.0)
                h_c = 1.95 if len(val) >= 22 else (2.2 if len(val) >= 14 else 2.4)
                wf_c = _fit_wf(val, h_c, cw - 1.8, default_wf=0.88, min_wf=0.35)
                ents.append(_text(xp, yc, val, height=h_c, align=al_c, width_factor=wf_c))

    # General technical notes at bottom of BVCN (split Inventor CR/LF & numbered clauses cleanly into MTEXT lines)
    import re as _re
    doc_type = data.get("document_type", "manufacture_part")
    raw_notes = [str(n).strip() for n in (data.get("bvcn_notes") or []) if str(n).strip()]
    notes: list[str] = []
    for rn in raw_notes:
        for part_ln in _re.split(r"\r\n|\r|\n", rn):
            part_ln = part_ln.strip()
            if not part_ln:
                continue
            # Also split Inventor single-line concatenated clauses like 'YÊU CẦU KỸ THUẬT:1. ...2. ...'
            sub_lns = _re.split(r"(?<=[:;.])\s*(?=\d+\.\s)", part_ln)
            for sl in sub_lns:
                sl = sl.strip()
                if sl:
                    notes.append(sl)
    if not notes:
        notes = list(bv["default_assembly_notes"] if doc_type in ("assembly", "manufacture_subassembly") else bv["default_part_notes"])
    nz = bv["notes_zone_with_bom"] if bom_items else bv["notes_zone"]
    h_note = 2.45 if len(notes) >= 4 else 2.65
    ents.append(_mtext(ox + nz[0], oy + min(53.0, nz[3] + 1.5), nz[2] - nz[0], "\\P".join(notes[:6]), height=h_note))


def append_qdc_sheet(spec, khung, data, ox=0.0, oy=0.0):
    """Trang Quy dinh chung ve ky thuat va an toan (dung ban goc co quan: co tieu de phu + ten chi tiet/cum)."""
    defs = khung["agency_defaults"]
    qdc = khung["forms"]["QDC"]
    _add_outer_frame(spec, khung, ox, oy)
    hdr_data = dict(data)
    hdr_data.setdefault("tieu_de", "QUY TRÌNH CÔNG NGHỆ")
    _add_header_and_footer(spec, khung, hdr_data, ox, oy)

    # Sub-header bar y: 180..188
    st = qdc.get("section_title", {"y0": 180.0, "text": "QUY ĐỊNH CHUNG VỀ KỸ THUẬT VÀ AN TOÀN", "center": [156.0, 184.0], "height": 2.8})
    spec["entities"].append(_line(ox + 20.0, oy + st["y0"], ox + 292.0, oy + st["y0"], layer="Net manh"))
    spec["entities"].append(_text(ox + st["center"][0], oy + st["center"][1], st["text"], height=st["height"], align="giua", width_factor=0.92))

    doc_type = data.get("document_type", "manufacture_part")
    nhiem_vu = "lắp ráp, chế tạo" if doc_type in ("assembly", "manufacture_subassembly") else "chế tạo chi tiết"
    ten_dt = data.get("ten_chi_tiet", "")
    raw_tech = data.get("quy_dinh_ky_thuat", defs.get("quy_dinh_chung_ky_thuat", []))
    tech_rules = [str(r).format(nhiem_vu=nhiem_vu, ten_doi_tuong=ten_dt) for r in raw_tech]
    safe_rules = data.get("quy_dinh_an_toan", defs["yeu_cau_an_toan_mac_dinh"])

    tb = qdc["text_box"]
    lines = ["I. QUY ĐỊNH CHUNG VỀ KỸ THUẬT"] + tech_rules + ["", "II. QUY ĐỊNH CHUNG VỀ AN TOÀN"] + list(safe_rules)
    spec["entities"].append(_mtext(ox + tb[0], oy + tb[3], tb[2] - tb[0], "\\P".join(lines), height=3.3))


def _draw_arrow(ents, x1, y1, x2, y2, head_len=3.0, head_w=1.0, layer="Net manh"):
    import math
    ents.append(_line(x1, y1, x2, y2, layer=layer))
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    if L < 1e-3:
        return
    ux, uy = dx / L, dy / L
    px, py = -uy, ux
    bx, by = x2 - ux * head_len, y2 - uy * head_len
    p_l = [round(bx + px * head_w, 3), round(by + py * head_w, 3)]
    p_r = [round(bx - px * head_w, 3), round(by - py * head_w, 3)]
    ents.append({"type": "polyline", "layer": layer, "points": [[round(x2, 3), round(y2, 3)], p_l, p_r], "closed": True})
    ents.append({"type": "hatch", "layer": layer, "pattern": "SOLID", "boundary": [[[round(x2, 3), round(y2, 3)], p_l, p_r]]})


def _wrap_box_label(text: str, max_chars: int = 22) -> list[str]:
    words = str(text or "").split()
    lines, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:3]


def append_sdqt_sheet(spec, khung, data, ox=0.0, oy=0.0):
    """Trang So do Qua trinh Cong nghe (luu do zic-zac cac nguyen cong khop 100% bang PTT)."""
    import math
    sd = khung["forms"]["SDQT"]
    _add_outer_frame(spec, khung, ox, oy)
    hdr_data = dict(data)
    hdr_data.setdefault("tieu_de", "SƠ ĐỒ QUÁ TRÌNH CÔNG NGHỆ")
    _add_header_and_footer(spec, khung, hdr_data, ox, oy)

    ents = spec["entities"]
    op_names = list(data.get("op_names", []))
    if not op_names:
        return

    n = len(op_names)
    cols = 4 if n > 9 else 3
    rows = math.ceil(n / cols)
    bw = 50.0 if cols == 4 else (64.0 if n <= 6 else float(sd.get("box_width", 62.0)))
    bh = 18.0 if rows >= 4 else (24.0 if n <= 6 else float(sd.get("box_height", 22.0)))
    gx = 12.0 if cols == 4 else float(sd.get("gap_x", 16.0))
    gy = 12.0 if rows >= 4 else float(sd.get("gap_y", 15.0))

    total_w = cols * bw + (cols - 1) * gx
    total_h = rows * bh + (rows - 1) * gy
    dz = sd["diagram_zone"]
    cx_zone = (dz[0] + dz[2]) / 2.0
    cy_zone = (dz[1] + dz[3]) / 2.0
    x_start = cx_zone - total_w / 2.0
    y_top = cy_zone + total_h / 2.0

    # Compute snake-order box centers & bboxes
    boxes = []
    for idx, label in enumerate(op_names):
        r = idx // cols
        c_in_row = idx % cols
        c = c_in_row if (r % 2 == 0) else (cols - 1 - c_in_row)
        x0 = x_start + c * (bw + gx)
        y1 = y_top - r * (bh + gy)
        x1 = x0 + bw
        y0 = y1 - bh
        boxes.append((x0, y0, x1, y1, r, c, label))
        ents.append(_rect(ox + x0, oy + y0, ox + x1, oy + y1, layer="Net dam"))

        wlines = _wrap_box_label(label, max_chars=18 if cols == 4 else 22)
        xc = ox + (x0 + x1) / 2.0
        yc = oy + (y0 + y1) / 2.0
        h_sd = 2.8 if cols == 4 else 3.2
        lh = 4.6 if cols == 4 else 5.2
        y_first = yc + (len(wlines) - 1) * lh / 2.0
        for li, ln in enumerate(wlines):
            wf = _fit_wf(ln, h_sd, bw - 4.0, 0.95, min_wf=0.55)
            ents.append(_text(xc, y_first - li * lh, ln, height=h_sd, align="giua", width_factor=wf))

    # Connect consecutive boxes with arrows
    for i in range(len(boxes) - 1):
        a = boxes[i]
        b = boxes[i + 1]
        if a[4] == b[4]:  # same row
            ym = oy + (a[1] + a[3]) / 2.0
            if b[5] > a[5]:  # left -> right
                _draw_arrow(ents, ox + a[2], ym, ox + b[0], ym)
            else:  # right -> left
                _draw_arrow(ents, ox + a[0], ym, ox + b[2], ym)
        else:  # row turn -> arrow straight down
            xm = ox + (a[0] + a[2]) / 2.0
            _draw_arrow(ents, xm, oy + a[1], xm, oy + b[3])


def append_ptt_sheet(spec, khung, data, ox=0.0, oy=0.0):
    ptt = khung["forms"]["PTT"]
    _add_outer_frame(spec, khung, ox, oy)
    hdr_data = dict(data)
    hdr_data.setdefault("tieu_de", "TIẾN TRÌNH CÔNG NGHỆ")
    _add_header_and_footer(spec, khung, hdr_data, ox, oy)

    ents = spec["entities"]
    y_top = ptt["header_y_top"]
    y_mid = ptt["header_y_mid"]
    y_bot = ptt["header_y_bot"]
    cols = ptt["columns"]

    ents.append(_line(ox + 20.0, oy + y_bot, ox + 292.0, oy + y_bot, layer="Khung ten"))
    ents.append(_line(ox + 138.81, oy + y_mid, ox + 249.0, oy + y_mid, layer="Net manh"))

    for col in cols[:-1]:
        x = col["x1"]
        if col["key"] == "thiet_bi_ten":
            ents.append(_line(ox + x, oy + 30.0, ox + x, oy + y_mid, layer="Net manh"))
        else:
            ents.append(_line(ox + x, oy + 30.0, ox + x, oy + y_top, layer="Net manh"))

    ents.append(_text(ox + (138.81 + 249.0) / 2, oy + (y_top + y_mid) / 2, "Thiết bị, trang bị công nghệ", height=2.9, align="giua", width_factor=0.95))
    for col in cols:
        xc = ox + (col["x0"] + col["x1"]) / 2
        if col["header_span"] == 2:
            yc = oy + (y_top + y_bot) / 2
            if col["key"] == "stt":
                ents.append(_text(xc, yc + 2.2, "Số", height=2.6, align="giua", width_factor=0.90))
                ents.append(_text(xc, yc - 2.2, "TT", height=2.6, align="giua", width_factor=0.90))
            elif col["key"] == "bac_tho":
                ents.append(_text(xc, yc + 2.2, "Bậc", height=2.6, align="giua", width_factor=0.90))
                ents.append(_text(xc, yc - 2.2, "thợ", height=2.6, align="giua", width_factor=0.90))
            elif col["key"] == "dinh_muc":
                ents.append(_text(xc, yc + 2.2, "Định", height=2.6, align="giua", width_factor=0.90))
                ents.append(_text(xc, yc - 2.2, "mức", height=2.6, align="giua", width_factor=0.90))
            elif col["key"] == "noi_thuc_hien":
                ents.append(_text(xc, yc + 2.2, "Nơi thực", height=2.4, align="giua", width_factor=0.86))
                ents.append(_text(xc, yc - 2.2, "hiện", height=2.4, align="giua", width_factor=0.86))
            else:
                ents.append(_text(xc, yc, col["title"], height=3.0, align="giua", width_factor=0.95))
        else:
            yc = oy + (y_mid + y_bot) / 2
            ents.append(_text(xc, yc, col["title"], height=2.8, align="giua", width_factor=0.95))

    row_ys = ptt["row_y_lines"]
    for y in row_ys[1:-1]:
        ents.append(_line(ox + 20.0, oy + y, ox + 292.0, oy + y, layer="Net manh"))

    rows = data.get("rows", [])[: ptt["max_rows_per_page"]]
    for idx, r in enumerate(rows):
        yc = oy + (row_ys[idx] + row_ys[idx + 1]) / 2.0
        for col in cols:
            val = r.get(col["key"], "")
            if val in (None, ""):
                continue
            al = col["align"]
            xp = ox + ((col["x0"] + col["x1"]) / 2.0 if al == "giua" else col["x0"] + 1.5)
            sval = str(val)
            h_ptt = float(ptt["data_text_height"])
            col_w = col["x1"] - col["x0"]
            wf_ptt = _fit_wf(sval, h_ptt, col_w - 2.0, default_wf=0.92, min_wf=0.52)
            ents.append(_text(xp, yc, sval, height=h_ptt, align=al, width_factor=wf_ptt))


def append_pnc_sheet(spec, khung, fixtures, data, is_plr=False, ox=0.0, oy=0.0):
    pnc = khung["forms"]["PNC"]
    defs = khung["agency_defaults"]

    used_blocks = {ins["name"] for ins in data.get("sketch_inserts", [])}
    for bname in sorted(used_blocks):
        if bname in fixtures["blocks"] and bname not in spec["blocks"]:
            blk = fixtures["blocks"][bname]
            spec["blocks"][bname] = {"base": blk["base"], "entities": blk["entities"]}

    _add_outer_frame(spec, khung, ox, oy)
    _add_header_and_footer(spec, khung, data, ox, oy)
    ents = spec["entities"]

    sx = pnc["split_x"]
    lp = pnc["left_panel"]
    rp = pnc["right_panel"]

    ents.append(_line(ox + sx, oy + 30.0, ox + sx, oy + 188.0, layer="Khung ten"))

    ps = lp["params_strip"]
    ents.append(_line(ox + 20.0, oy + ps["y0"], ox + sx, oy + ps["y0"], layer="Net manh"))
    for idx, cell in enumerate(ps["cells"]):
        if idx > 0:
            ents.append(_line(ox + cell["x0"], oy + ps["y0"], ox + cell["x0"], oy + ps["y1"], layer="Net manh"))
        val = data.get(cell["key"], "")
        if cell["key"] == "bac_tho" and not val:
            val = defs["bac_tho_mac_dinh"]
        elif cell["key"] == "cn_kiem" and not val:
            val = defs["cn_kiem_mac_dinh"]
        elif cell["key"] == "kcs_kiem" and not val:
            val = defs["kcs_kiem_mac_dinh"]
        yc = oy + (ps["y0"] + ps["y1"]) / 2.0
        p_txt = f"{cell['prefix']}{val}"
        cw = cell["x1"] - cell["x0"] - 1.5
        ents.append(_text(ox + cell["x0"] + 1.0, yc, p_txt, height=2.5, align="trai_giua", width_factor=_fit_wf(p_txt, 2.5, cw, 0.90, min_wf=0.52)))

    st_l = lp["section_title"]
    ents.append(_line(ox + 20.0, oy + st_l["y0"], ox + sx, oy + st_l["y0"], layer="Net manh"))
    ents.append(_text(ox + st_l["center"][0], oy + st_l["center"][1], st_l["text"], height=st_l["height"], align="giua", width_factor=0.95))

    ents.append(_text(ox + lp["sketch_title_pos"][0], oy + lp["sketch_title_pos"][1], "HÌNH VẼ", height=3.0, align="giua", width_factor=0.95))
    for se in data.get("sketch_entities", []):
        ents.append(_offset_entity(se, ox, oy))
    for ins in data.get("sketch_inserts", []):
        ins_e = _offset_entity(ins, ox, oy)
        ins_e.setdefault("layer", "Ky hieu ga dat")
        ents.append(ins_e)

    steps = data.get("steps", [])
    if steps:
        _, sz = compute_pnc_zones(steps, khung)
        lines_txt = ["NỘI DUNG CÔNG VIỆC"] + [f"+ {s}" for s in steps]
        ents.append(_mtext(ox + sz[0], oy + sz[3], sz[2] - sz[0], "\\P".join(lines_txt), height=2.75))

    st_r = rp["section_title"]
    ents.append(_line(ox + sx, oy + st_r["y0"], ox + 292.0, oy + st_r["y0"], layer="Net manh"))
    ents.append(_text(ox + st_r["center"][0], oy + st_r["center"][1], st_r["text"], height=st_r["height"], align="giua", width_factor=0.95))

    tz = rp["tech_req_zone"]
    tech_reqs = data.get("tech_requirements")
    if tech_reqs is None:
        tech_reqs = khung["forms"]["PLR"]["default_tech_requirements"] if is_plr else []
    tech_lines = ["I. YÊU CẦU KỸ THUẬT:"] + list(tech_reqs)
    ents.append(_mtext(ox + tz[0], oy + tz[3], tz[2] - tz[0], "\\P".join(tech_lines), height=2.8))

    sfz = rp["safety_req_zone"]
    safety_reqs = data.get("safety_requirements") or defs["yeu_cau_an_toan_mac_dinh"]
    safety_lines = ["II. YÊU CẦU AN TOÀN:"] + list(safety_reqs)
    ents.append(_mtext(ox + sfz[0], oy + sfz[3], sfz[2] - sfz[0], "\\P".join(safety_lines), height=2.6))

    rt = rp["resources_table"]
    ry = rt["y_lines"]
    ents.append(_line(ox + sx, oy + 90.0, ox + 292.0, oy + 90.0, layer="Khung ten"))
    for y in ry[1:-1]:
        ents.append(_line(ox + sx, oy + y, ox + 292.0, oy + y, layer="Net manh"))

    mg = rt["material_group"]
    eg = rt["equipment_group"]
    ents.append(_line(ox + mg["x1"], oy + 30.0, ox + mg["x1"], oy + 90.0, layer="Khung ten"))

    for grp in (mg, eg):
        ents.append(_text(ox + (grp["x0"] + grp["x1"]) / 2.0, oy + 87.0, grp["title"], height=2.65, align="giua", width_factor=0.92))
        for idx, col in enumerate(grp["columns"]):
            if idx > 0:
                ents.append(_line(ox + col["x0"], oy + 30.0, ox + col["x0"], oy + 84.0, layer="Net manh"))
            ents.append(_text(ox + (col["x0"] + col["x1"]) / 2.0, oy + 81.0, col["title"], height=2.6, align="giua", width_factor=0.92))

    for grp, rows_data in ((mg, data.get("materials", [])), (eg, data.get("equipment", []))):
        for r_idx, row in enumerate(rows_data[: rt["max_rows_per_page"]]):
            yc = oy + 75.0 - r_idx * rt["row_height"]
            for col in grp["columns"]:
                val = row.get(col["key"], "")
                if val in (None, ""):
                    continue
                al = col["align"]
                col_w = col["x1"] - col["x0"]
                xp = ox + ((col["x0"] + col["x1"]) / 2.0 if al == "giua" else col["x0"] + 0.9)
                sval = str(val)
                h_txt = 1.95 if len(sval) >= 22 else (2.2 if len(sval) >= 14 else 2.4)
                wf = _fit_wf(sval, h_txt, col_w - 2.0, default_wf=0.88, min_wf=0.35)
                ents.append(_text(xp, yc, sval, height=h_txt, align=al, width_factor=wf))


def build_bia_spec(khung, data):
    spec = _base_spec(khung, f"Bìa QTCN - {data.get('ten_doi_tuong', '')}", required_layers=["Khung ten", "Net dam", "Chu"])
    append_bia_sheet(spec, khung, data)
    return spec


def build_bvcn_spec(khung, data):
    spec = _base_spec(khung, f"BVCN - {data.get('ten_chi_tiet', '')}", required_layers=["Khung ten", "Net dam", "Net manh", "Chu"])
    append_bvcn_sheet(spec, khung, data)
    return spec


def build_qdc_spec(khung, data):
    spec = _base_spec(khung, f"QDC - {data.get('ten_chi_tiet', '')}", required_layers=["Khung ten", "Net manh", "Chu"])
    append_qdc_sheet(spec, khung, data)
    return spec


def build_ptt_spec(khung, data):
    spec = _base_spec(khung, f"PTT - {data.get('ten_chi_tiet', '')}", required_layers=["Khung ten", "Net manh", "Chu"])
    append_ptt_sheet(spec, khung, data)
    return spec


def build_pnc_spec(khung, fixtures, data, is_plr=False):
    tag = "PLR" if is_plr else "PNC"
    req_layers = ["Khung ten", "Net manh", "Chu"]
    if any(e.get("layer") == "Be mat gia cong" for e in data.get("sketch_entities", [])):
        req_layers.append("Be mat gia cong")
    if data.get("sketch_inserts"):
        req_layers.append("Ky hieu ga dat")
    spec = _base_spec(khung, f"{tag} - {data.get('tieu_de', '').replace(chr(10), ' ')}", required_layers=req_layers)
    append_pnc_sheet(spec, khung, fixtures, data, is_plr=is_plr)
    return spec


def compile_paginated_booklet(
    plan: dict,
    out_dir: Path,
    combined: bool = True,
    pitch_x: float = 297.0,
    project_dir: Path | str | None = None,
    agency_profile: str | None = None,
) -> dict:
    """Bien dich toan bo qtcn_plan/1.0 (qua paginator) thanh 1 spec da-to (hoac tung to rieng) + lo.txt.
    Mac dinh:
    - pitch_x = 297.0 mm (khit canh A4 theo 247/253 cap to trong Mau QTCN 1.dwg, tuong thich STVPlot V2.5).
    - Tu dong nap ten don vi tu `project_dir/Name.txt` -> `ROOT/Name.txt` (ho tro da ho so `[SECTION]` qua `agency_profile`)
      -> `config/agency.local.json` neu `plan['metadata']` chua duoc gan tuong minh.
    """
    from capp_engine.paginator import paginate_qtcn_plan
    from scripts.agency_profile import resolve_agency_profile

    meta = plan.setdefault("metadata", {})
    if agency_profile or not meta.get("don_vi_line_1") or not meta.get("don_vi"):
        eff_profile = agency_profile or meta.get("agency_profile") or None
        prof = resolve_agency_profile(project_dir=project_dir, profile_name=eff_profile)
        if agency_profile:
            meta["don_vi_line_1"] = prof["don_vi_line_1"]
            meta["don_vi_line_2"] = prof["don_vi_line_2"]
            meta["don_vi"] = prof["don_vi"]
            meta["bo_phan"] = prof["bo_phan"]
            meta["agency_profile"] = prof["profile_name"]
        else:
            meta.setdefault("don_vi_line_1", prof["don_vi_line_1"])
            meta.setdefault("don_vi_line_2", prof["don_vi_line_2"])
            meta.setdefault("don_vi", prof["don_vi"])
            meta.setdefault("bo_phan", prof["bo_phan"])

    khung, fixtures = load_configs()
    pag = paginate_qtcn_plan(plan)
    out_dir.mkdir(parents=True, exist_ok=True)
    code = str(plan.get("part_info", {}).get("code", "QTCN")).replace("/", "_").replace("\\", "_").replace(" ", "_")

    written_specs = []
    if combined:
        req = ["Khung ten", "Net manh", "Chu"]
        spec = _base_spec(khung, f"QTCN - {plan.get('part_info', {}).get('name', code)}", required_layers=req)
        for idx, sh in enumerate(pag["sheets"]):
            ox = idx * pitch_x
            ft = sh["form_type"]
            if ft == "BIA":
                append_bia_sheet(spec, khung, sh["data"], ox=ox, oy=0.0)
            elif ft == "BVCN":
                append_bvcn_sheet(spec, khung, sh["data"], ox=ox, oy=0.0)
            elif ft == "QDC":
                append_qdc_sheet(spec, khung, sh["data"], ox=ox, oy=0.0)
            elif ft == "SDQT":
                append_sdqt_sheet(spec, khung, sh["data"], ox=ox, oy=0.0)
            elif ft == "PTT":
                append_ptt_sheet(spec, khung, sh["data"], ox=ox, oy=0.0)
            elif ft in ("PNC", "PLR"):
                append_pnc_sheet(spec, khung, fixtures, sh["data"], is_plr=(ft == "PLR"), ox=ox, oy=0.0)
        # Ensure required_layers reflect any used special layers
        used_layers = {e.get("layer") for e in spec["entities"]}
        for extra in ("Be mat gia cong", "Ky hieu ga dat"):
            if extra in used_layers and extra not in spec["validation"]["required_layers"]:
                spec["validation"]["required_layers"].append(extra)
        sp_path = out_dir / f"{code}_QTCN_full.spec.json"
        sp_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
        written_specs.append(sp_path)
    else:
        for sh in pag["sheets"]:
            ft = sh["form_type"]
            sno = sh["sheet_no"]
            if ft == "BIA":
                sp = build_bia_spec(khung, sh["data"])
            elif ft == "BVCN":
                sp = build_bvcn_spec(khung, sh["data"])
            elif ft == "QDC":
                sp = build_qdc_spec(khung, sh["data"])
            elif ft == "SDQT":
                sp = _base_spec(khung, f"SDQT - {sh['data'].get('ten_chi_tiet', '')}", required_layers=["Khung ten", "Net dam", "Net manh", "Chu"])
                append_sdqt_sheet(sp, khung, sh["data"])
            elif ft == "PTT":
                sp = build_ptt_spec(khung, sh["data"])
            else:
                sp = build_pnc_spec(khung, fixtures, sh["data"], is_plr=(ft == "PLR"))
            sp_path = out_dir / f"{code}_{sno:02d}_{ft}.spec.json"
            sp_path.write_text(json.dumps(sp, ensure_ascii=False, indent=2), encoding="utf-8")
            written_specs.append(sp_path)

    # Generate chay_lo.py batch script (pass --template STV_QTCN_Base.dxf for upright cover font 'To bia QT')
    tpl_arg = f' --template "{BASE_TEMPLATE_DXF.as_posix()}"' if BASE_TEMPLATE_DXF.is_file() else ""
    lo_lines = [f"# Batch AutoCAD cho bo QTCN {code} (BIA + {pag['total_sheets']} to noi dung = {pag.get('physical_pages', pag['total_sheets'])} trang A4)"]
    for sp in written_specs:
        stem = sp.name.replace(".spec.json", "")
        lo_lines.append(f"draw_spec --spec {sp.name} --out {stem}.dwg{tpl_arg} --ghi-de --report {stem}.draw_report.json")
        lo_lines.append(f"inspect_dwg --dwg {stem}.dwg --spec {sp.name} --kho-giay A4 --report {stem}.inspect.json")
    lo_path = out_dir / f"lo_{code}.txt"
    lo_path.write_text("\n".join(lo_lines) + "\n", encoding="utf-8")

    return {
        "total_sheets": pag["total_sheets"],
        "physical_pages": pag.get("physical_pages", pag["total_sheets"]),
        "ptt_pages": pag["ptt_pages"],
        "pnc_pages": pag["pnc_pages"],
        "specs": [str(p) for p in written_specs],
        "lo_txt": str(lo_path),
    }


def build_fixture_library_spec(khung, fixtures):
    spec = _base_spec(
        khung,
        "Thư viện Block Ký hiệu Đồ gá & Dao cắt QTCN (TCVN/STV)",
        required_layers=["Khung ten", "Net manh", "Chu", "Ky hieu ga dat"],
    )
    _add_outer_frame(spec, khung)
    ents = spec["entities"]
    ents.append(_text(156.0, 198.0, "THƯ VIỆN BLOCK KÝ HIỆU ĐỒ GÁ, ĐỊNH VỊ & DAO CẮT (STV-QTCN)", height=3.6, align="giua"))
    ents.append(_line(24.0, 193.0, 288.0, 193.0, layer="Net manh"))

    cols = 5
    dx, dy = 52.0, 56.0
    x_start, y_start = 48.0, 164.0
    for idx, (bname, blk) in enumerate(fixtures["blocks"].items()):
        spec["blocks"][bname] = {"base": blk["base"], "entities": blk["entities"]}
        r, c = divmod(idx, cols)
        cx = x_start + c * dx
        cy = y_start - r * dy
        ents.append(_rect(cx - 24.0, cy - 24.0, cx + 24.0, cy + 24.0, layer="Net manh"))
        ents.append({"type": "insert", "layer": "Ky hieu ga dat", "name": bname, "point": [cx, cy + 4.0]})
        short_name = bname.replace("STV_", "")
        ents.append(_text(cx, cy - 15.0, short_name, height=2.0, align="giua", width_factor=0.78))
        desc_short = blk["description"].split("(")[0].strip()
        if len(desc_short) > 25:
            desc_short = desc_short[:25].rsplit(" ", 1)[0]
        ents.append(_text(cx, cy - 20.0, desc_short, height=1.8, align="giua", width_factor=0.8))
    return spec


def generate_stage1_samples():
    khung, fixtures = load_configs()
    out_dir = ROOT / "templates_cad" / "dwt_generated" / "samples_verified"
    out_dir.mkdir(parents=True, exist_ok=True)

    bia_spec = build_bia_spec(khung, {
        "tieu_de_chinh": "QUY TRÌNH CÔNG NGHỆ SẢN XUẤT CHI TIẾT",
        "ten_doi_tuong": "TÊN CHI TIẾT: TRỤC CHÍNH (MẪU KIỂM CHỨNG CHẶNG 1)",
        "ky_hieu": "19.TB-MP-HLCTĐK.02.02.01.01 QT",
        "so_to": "08",
        "nam": "2026",
    })
    (out_dir / "mau_BIA.spec.json").write_text(json.dumps(bia_spec, ensure_ascii=False, indent=2), encoding="utf-8")

    qdc_spec = build_qdc_spec(khung, {
        "ten_chi_tiet": "Trục chính",
        "ky_hieu_chi_tiet": "19.TB-MP-HLCTĐK.02.02.01.01",
        "vat_lieu": "Thép C45 TCVN 1766-75",
        "ky_hieu_sp": "19.TB-MP-HLCTĐK.02.02.01.00",
        "so_to": "08",
        "to_so": "02",
    })
    (out_dir / "mau_QDC.spec.json").write_text(json.dumps(qdc_spec, ensure_ascii=False, indent=2), encoding="utf-8")

    ptt_spec = build_ptt_spec(khung, {
        "ten_chi_tiet": "Trục chính",
        "ky_hieu_chi_tiet": "19.TB-MP-HLCTĐK.02.02.01.01",
        "vat_lieu": "Thép C45 TCVN 1766-75",
        "ky_hieu_sp": "19.TB-MP-HLCTĐK.02.02.01.00",
        "so_to": "08",
        "to_so": "03",
        "rows": [
            {"stt": "1", "ten_nguyen_cong": "Chuẩn bị phôi (cắt phôi Ø16×L)", "to_so": "04", "thiet_bi_ten": "Máy cưa vòng", "thiet_bi_ky_hieu": "", "bac_tho": "5/7", "dinh_muc": "0,15", "noi_thuc_hien": "PX Cơ khí"},
            {"stt": "2", "ten_nguyen_cong": "Tiện khỏa mặt, tiện trụ ngoài Ø12", "to_so": "05", "thiet_bi_ten": "Máy tiện vạn năng", "thiet_bi_ky_hieu": "T616", "bac_tho": "5/7", "dinh_muc": "0,50", "noi_thuc_hien": "PX Cơ khí"},
            {"stt": "3", "ten_nguyen_cong": "Tiện rãnh, vát mép, tiện ren", "to_so": "06", "thiet_bi_ten": "Máy tiện vạn năng", "thiet_bi_ky_hieu": "T616", "bac_tho": "5/7", "dinh_muc": "0,35", "noi_thuc_hien": "PX Cơ khí"},
            {"stt": "4", "ten_nguyen_cong": "Làm sạch bavia, vệ sinh chi tiết", "to_so": "07", "thiet_bi_ten": "Dụng cụ nguội", "thiet_bi_ky_hieu": "", "bac_tho": "5/7", "dinh_muc": "0,10", "noi_thuc_hien": "PX Cơ khí"},
            {"stt": "5", "ten_nguyen_cong": "Kiểm tra sản phẩm & bảo quản, nhập kho", "to_so": "08", "thiet_bi_ten": "Thước cặp, panme, nilon bọc", "thiet_bi_ky_hieu": "0-150/0,02", "bac_tho": "5/7", "dinh_muc": "0,10", "noi_thuc_hien": "KCS"},
        ],
    })
    (out_dir / "mau_PTT.spec.json").write_text(json.dumps(ptt_spec, ensure_ascii=False, indent=2), encoding="utf-8")

    pnc_spec = build_pnc_spec(khung, fixtures, {
        "tieu_de": "NGUYÊN CÔNG 2:\nTIỆN KHỎA MẶT, TIỆN TRỤ Ø12",
        "ten_chi_tiet": "Trục chính",
        "ky_hieu_chi_tiet": "19.TB-MP-HLCTĐK.02.02.01.01",
        "vat_lieu": "Thép C45 TCVN 1766-75",
        "ky_hieu_sp": "19.TB-MP-HLCTĐK.02.02.01.00",
        "so_to": "08",
        "to_so": "05",
        "bac_tho": "5/7",
        "dinh_muc": "0,5 giờ/sp",
        "ty_le_hong": "0%",
        "cn_kiem": "100%",
        "kcs_kiem": "100%",
        "sketch_entities": [
            _line(46.0, 122.0, 128.0, 122.0, layer="Duong tam"),
            _line(58.0, 134.0, 82.0, 134.0, layer="Net manh"),
            _line(58.0, 110.0, 82.0, 110.0, layer="Net manh"),
            _line(58.0, 110.0, 58.0, 134.0, layer="Net manh"),
            _line(82.0, 134.0, 82.0, 130.0, layer="Be mat gia cong"),
            _line(82.0, 110.0, 82.0, 114.0, layer="Be mat gia cong"),
            _line(82.0, 130.0, 114.0, 130.0, layer="Be mat gia cong"),
            _line(82.0, 114.0, 114.0, 114.0, layer="Be mat gia cong"),
            _line(114.0, 114.0, 114.0, 130.0, layer="Be mat gia cong"),
            {"type": "linear_dimension", "p1": [82.0, 130.0], "p2": [114.0, 130.0], "dimline": [98.0, 142.0], "text": "32"},
            {"type": "linear_dimension", "p1": [114.0, 114.0], "p2": [114.0, 130.0], "dimline": [126.0, 122.0], "angle": 90, "text": "Ø16"},
        ],
        "sketch_inserts": [
            {"type": "insert", "name": "STV_GA_MAM_CAP_3_CHAU", "point": [64.0, 134.0], "scale": 1.0, "rotation": 0.0},
            {"type": "insert", "name": "STV_GA_CHOT_TY_CO_DINH", "point": [64.0, 110.0], "scale": 1.0, "rotation": 0.0},
            {"type": "insert", "name": "STV_GA_LUC_KEP_W", "point": [72.0, 134.0], "scale": 1.0, "rotation": 0.0},
            {"type": "insert", "name": "STV_DAO_TIEN_MAT_DAU", "point": [114.0, 113.5], "scale": 0.9, "rotation": -90.0},
            {"type": "insert", "name": "STV_GA_CHAY_DAO_S", "point": [102.0, 102.0], "scale": 1.0, "rotation": 0.0},
            {"type": "insert", "name": "STV_GA_QUAY_TRUC_CHINH_N", "point": [53.0, 122.0], "scale": 1.0, "rotation": 0.0},
        ],
        "steps": [
            "Bước 1: Gá kẹp phôi trên mâm cặp 3 chấu tự định tâm (khử 4 bậc tự do), rà đồng tâm <= 0,05 mm.",
            "Bước 2: Tiện khỏa mặt đầu làm chuẩn dài (n = 800 vg/ph, S = 0,15 mm/vg, t = 1,0 mm).",
            "Bước 3: Tiện thô và tinh trụ ngoài đạt kích thước bản vẽ, độ nhám Ra 1,6.",
        ],
        "tech_requirements": [
            "1. Tiện đạt kích thước bản vẽ, đảm bảo dung sai độ trụ và độ nhám bề mặt.",
            "2. Không để vết dao, xước bề mặt lắp ghép.",
            "3. Kiểm tra 100% đường kính ngoài bằng panme 0-25 mm.",
        ],
        "materials": [
            {"ten": "Phôi thép tròn", "ky_hieu": "Ø16×55 C45", "so_luong": "1"},
            {"ten": "Dung dịch trơn nguội", "ky_hieu": "Emulsion", "so_luong": "Đủ"},
        ],
        "equipment": [
            {"ten": "Máy tiện vạn năng", "ky_hieu": "T616", "so_luong": "1"},
            {"ten": "Mâm cặp 3 chấu", "ky_hieu": "Ø160", "so_luong": "1"},
            {"ten": "Dao tiện mặt đầu", "ky_hieu": "P20", "so_luong": "1"},
            {"ten": "Dao tiện ngoài", "ky_hieu": "P20", "so_luong": "1"},
            {"ten": "Thước cặp", "ky_hieu": "0-150/0,02", "so_luong": "1"},
            {"ten": "Panme ngoài", "ky_hieu": "0-25/0,01", "so_luong": "1"},
        ],
    }, is_plr=False)
    (out_dir / "mau_PNC.spec.json").write_text(json.dumps(pnc_spec, ensure_ascii=False, indent=2), encoding="utf-8")

    plr_spec = build_pnc_spec(khung, fixtures, {
        "tieu_de": "NGUYÊN CÔNG 1:\nLẮP RÁP CỤM CỐ ĐỊNH MÁY TÍNH",
        "ten_chi_tiet": "Cụm cố định máy tính",
        "ky_hieu_chi_tiet": "19.TB-MP-HLCTĐK.02.02.01.00",
        "vat_lieu": "Theo bảng kê",
        "ky_hieu_sp": "19.TB-MP-HLCTĐK.00.00.00.00",
        "so_to": "04",
        "to_so": "04",
        "bac_tho": "5/7",
        "dinh_muc": "0,5 giờ/cụm",
        "ty_le_hong": "0%",
        "cn_kiem": "100%",
        "kcs_kiem": "100%",
        "steps": [
            "Bước 1: Kiểm tra đầy đủ 9 mục chi tiết theo bảng kê BL 02.02.01, vệ sinh sạch ba via, dầu mỡ.",
            "Bước 2: Lắp bạc nhựa POM (5) vào trụ ngoài (4), lồng lò xo ép (7) và trục chính (1), lắp nắp chặn (3).",
            "Bước 3: Dán đệm cao su (6) và bắt cụm lên đế nhôm (2) bằng bu lông chìm M5×15 (8) và M4×15 (9).",
            "Bước 4: Kiểm tra hành trình kẹp nhả êm, không kẹt, siết đủ lực các mối ghép ren.",
        ],
        "materials": [
            {"ten": "Trục chính", "ky_hieu": "02.02.01.01", "so_luong": "1"},
            {"ten": "Đế nhôm", "ky_hieu": "02.02.01.02", "so_luong": "1"},
            {"ten": "Nắp chặn", "ky_hieu": "02.02.01.03", "so_luong": "1"},
            {"ten": "Trụ ngoài", "ky_hieu": "02.02.01.04", "so_luong": "1"},
            {"ten": "Bạc nhựa POM", "ky_hieu": "02.02.01.05", "so_luong": "1"},
            {"ten": "Đệm cao su", "ky_hieu": "02.02.01.06", "so_luong": "1"},
            {"ten": "Lò xo ép", "ky_hieu": "TC", "so_luong": "1"},
            {"ten": "Bu lông chìm M5/M4", "ky_hieu": "DIN 7991", "so_luong": "Bộ"},
        ],
        "equipment": [
            {"ten": "Bộ lục giác lắp ráp", "ky_hieu": "M3-M8", "so_luong": "1"},
            {"ten": "Tô vít lực", "ky_hieu": "1-6 Nm", "so_luong": "1"},
            {"ten": "Thước cặp", "ky_hieu": "0-150/0,02", "so_luong": "1"},
            {"ten": "Dưỡng kiểm hành trình", "ky_hieu": "", "so_luong": "1"},
        ],
    }, is_plr=True)
    (out_dir / "mau_PLR.spec.json").write_text(json.dumps(plr_spec, ensure_ascii=False, indent=2), encoding="utf-8")

    fix_dir = ROOT / "templates_cad" / "blocks_fixture"
    fix_spec = build_fixture_library_spec(khung, fixtures)
    (fix_dir / "STV_Fixture_Library.spec.json").write_text(json.dumps(fix_spec, ensure_ascii=False, indent=2), encoding="utf-8")
    print("STATUS: OK | Generated 6 Stage 1 specs (BIA, QDC, PTT, PNC, PLR, FIXTURE_LIB)")


def main():
    ap = argparse.ArgumentParser(description="Bien dich khung QTCN co quan sang spec stv.dwg/1.0")
    ap.add_argument("--gen-stage1-samples", action="store_true")
    ap.add_argument("--from-plan", help="Duong dan qtcn_plan.json de bien dich ca bo QTCN da phan trang")
    ap.add_argument("--out-dir", help="Thu muc dich khi dung --from-plan")
    ap.add_argument("--split-sheets", action="store_true", help="Xuat tung to rieng thay vi ghep 1 file da-to")
    a = ap.parse_args()
    if a.gen_stage1_samples:
        generate_stage1_samples()
    elif a.from_plan:
        plan = json.loads(Path(a.from_plan).read_text(encoding="utf-8"))
        out_dir = Path(a.out_dir or (Path(a.from_plan).parent / "dwg_specs"))
        res = compile_paginated_booklet(plan, out_dir, combined=not a.split_sheets)
        print(f"STATUS: OK | sheets={res['total_sheets']} (PTT={res['ptt_pages']}, PNC/PLR={res['pnc_pages']}) | lo={res['lo_txt']}")
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
