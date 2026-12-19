# -*- coding: utf-8 -*-
"""Phan tich sau do cao chu (TEXT/MTEXT) va thong so DIMSTYLE (DIMEXO, DIMEXE, DIMTXT, DIMASZ)
tu ban goc co quan Mau_QTCN_1_cache.dxf, chuan hoa theo kho giay A4 ngang 297x210 mm."""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import ezdxf

ROOT = Path(__file__).resolve().parents[1]
DXF_P = ROOT / "templates_cad" / "dwt_generated" / "analysis" / "Mau_QTCN_1_cache.dxf"
OUT_JSON = ROOT / "templates_cad" / "dwt_generated" / "analysis" / "mau_qtcn_typography_audit.json"


def main():
    doc = ezdxf.readfile(str(DXF_P))
    msp = doc.modelspace()

    # 1. Inspect frame block insert scales (to know exact model->A4 scale factor in Mau QTCN 1!)
    frame_blocks = {"Khung to bia", "Khung QT chung", "Khung ten QT", "Khung tien trinh", "Khung Nguyen cong"}
    insert_scales = defaultdict(Counter)
    sheet_bboxes = []
    for e in msp.query("INSERT"):
        bn = e.dxf.name
        if bn in frame_blocks:
            sx = round(abs(float(e.dxf.xscale)), 4)
            insert_scales[bn][sx] += 1
            if bn == "Khung to bia":
                sheet_bboxes.append(("BIA", float(e.dxf.insert.x), float(e.dxf.insert.y), sx))

    # 2. Measure block internal sizes for Khung to bia & Khung QT chung
    blk_dims = {}
    for bn in frame_blocks:
        if bn in doc.blocks:
            xs, ys = [], []
            for ent in doc.blocks[bn]:
                if ent.dxftype() == "LINE":
                    xs += [ent.dxf.start.x, ent.dxf.end.x]
                    ys += [ent.dxf.start.y, ent.dxf.end.y]
                elif ent.dxftype() == "LWPOLYLINE":
                    pts = list(ent.get_points("xy"))
                    xs += [p[0] for p in pts]
                    ys += [p[1] for p in pts]
            if xs:
                blk_dims[bn] = {"w": round(max(xs) - min(xs), 2), "h": round(max(ys) - min(ys), 2)}

    # 3. Inspect ALL text heights in blocks AND in modelspace (categorized by content keywords!)
    cats = defaultdict(list)

    def _classify(txt: str, h: float, wf: float, st: str, src: str):
        t = txt.replace("\n", " ").strip()
        tu = t.upper()
        if not t:
            return
        if "TRUNG TÂM CÔNG NGHỆ" in tu and len(t) < 30 and "ĐƠN VỊ" not in tu:
            cats["BIA_don_vi"].append((h, wf, st, t[:45]))
        elif "QUY TRÌNH CÔNG NGHỆ SẢN XUẤT" in tu or "QUY TRÌNH CÔNG NGHỆ LẮP RÁP" in tu:
            cats["BIA_tieu_de_chinh"].append((h, wf, st, t[:50]))
        elif "TÊN CHI TIẾT" in tu or "TÊN SẢN PHẨM" in tu or "TÊN CỤM" in tu and len(t) < 60 and "NHÓM" not in tu:
            cats["BIA_ten_doi_tuong"].append((h, wf, st, t[:50]))
        elif tu.startswith("KÝ HIỆU:") and "CHI TIẾT" not in tu and "SP" not in tu:
            cats["BIA_ky_hieu"].append((h, wf, st, t[:50]))
        elif tu.startswith("SỐ TỜ:") and h > 3.5:
            cats["BIA_so_to"].append((h, wf, st, t[:40]))
        elif tu.startswith("NĂM "):
            cats["BIA_nam"].append((h, wf, st, t[:30]))
        elif "QUY ĐỊNH CHUNG VỀ KỸ THUẬT" in tu:
            cats["QDC_body"].append((h, wf, st, t[:60]))
        elif "SƠ ĐỒ QUÁ TRÌNH" in tu:
            cats["HEADER_tieu_de"].append((h, wf, st, t[:50]))
        elif "TIẾN TRÌNH CÔNG NGHỆ" in tu or "NGUYÊN CÔNG " in tu:
            cats["HEADER_tieu_de"].append((h, wf, st, t[:50]))
        elif "HÌNH VẼ" == tu:
            cats["PNC_hinh_ve_title"].append((h, wf, st, t))
        elif "NỘI DUNG CÔNG VIỆC" in tu:
            cats["PNC_steps"].append((h, wf, st, t[:60]))
        elif "YÊU CẦU KỸ THUẬT" in tu or "YÊU CẦU AN TOÀN" in tu:
            cats["PNC_reqs"].append((h, wf, st, t[:60]))
        elif any(k in tu for k in ("BƯỚC 1:", "BƯỚC 2:", "PHẢI THỰC HIỆN ĐẦY ĐỦ")):
            cats["PNC_body_lines"].append((h, wf, st, t[:60]))
        elif src == "block:Khung QT chung":
            cats["BLOCK_header_labels"].append((h, wf, st, t[:40]))
        elif src == "block:Khung ten QT":
            cats["BLOCK_footer_labels"].append((h, wf, st, t[:40]))
        elif src == "block:Khung tien trinh":
            cats["BLOCK_ptt_headers"].append((h, wf, st, t[:40]))
        elif src == "block:Khung Nguyen cong":
            cats["BLOCK_pnc_headers"].append((h, wf, st, t[:40]))
        elif any(k in tu for k in ("CHUẨN BỊ PHÔI", "TIỆN TINH", "PHAY TINH", "KIỂM TRA SẢN PHẨM", "BẢO QUẢN")):
            cats["SDQT_or_PTT_data"].append((h, wf, st, t[:45]))

    for bn in frame_blocks:
        if bn in doc.blocks:
            for e in doc.blocks[bn]:
                if e.dxftype() == "TEXT":
                    _classify(e.dxf.text, round(float(e.dxf.height), 2), round(float(getattr(e.dxf, "width", 1.0)), 2), e.dxf.style, f"block:{bn}")
                elif e.dxftype() == "MTEXT":
                    _classify(e.plain_text(), round(float(e.dxf.char_height), 2), 1.0, e.dxf.style, f"block:{bn}")

    all_msp_heights = Counter()
    for e in msp:
        if e.dxftype() == "TEXT":
            h = round(float(e.dxf.height), 2)
            wf = round(float(getattr(e.dxf, "width", 1.0)), 2)
            all_msp_heights[h] += 1
            _classify(e.dxf.text, h, wf, e.dxf.style, "msp")
        elif e.dxftype() == "MTEXT":
            h = round(float(e.dxf.char_height), 2)
            all_msp_heights[h] += 1
            _classify(e.plain_text(), h, 1.0, e.dxf.style, "msp")

    # 4. Inspect ALL DIMSTYLES & actual DIMENSION overrides in Mau QTCN 1
    dimstyles = {}
    for ds in doc.dimstyles:
        dxf = ds.dxf
        dimstyles[ds.dxf.name] = {
            "dimscale": getattr(dxf, "dimscale", None),
            "dimtxt": getattr(dxf, "dimtxt", None),
            "dimasz": getattr(dxf, "dimasz", None),
            "dimexo": getattr(dxf, "dimexo", None),
            "dimexe": getattr(dxf, "dimexe", None),
            "dimgap": getattr(dxf, "dimgap", None),
            "dimlfac": getattr(dxf, "dimlfac", None),
        }

    dim_used_styles = Counter()
    dim_sample_exo = Counter()
    for d in msp.query("DIMENSION"):
        dim_used_styles[d.dxf.dimstyle] += 1
        ov = d.get_dim_style() if hasattr(d, "get_dim_style") else None
        # Also read raw xdata overrides if present
        if d.has_xdata("ACAD"):
            xd = d.get_xdata("ACAD")
            for i, (code, val) in enumerate(xd):
                if code == 1070 and val == 42 and i + 1 < len(xd):  # 42 = DIMEXO
                    dim_sample_exo[round(float(xd[i + 1][1]), 3)] += 1

    # Summarize median/mode heights per category
    cat_summary = {}
    for k, vals in sorted(cats.items()):
        hs = Counter(v[0] for v in vals)
        wfs = Counter(v[1] for v in vals)
        cat_summary[k] = {
            "count": len(vals),
            "top_heights": hs.most_common(5),
            "top_wf": wfs.most_common(3),
            "samples": vals[:3],
        }

    report = {
        "block_sizes": blk_dims,
        "insert_scales": {k: dict(v) for k, v in insert_scales.items()},
        "top_msp_text_heights": all_msp_heights.most_common(15),
        "category_summary": cat_summary,
        "dimstyles": dimstyles,
        "dim_used_styles": dict(dim_used_styles),
        "dim_xdata_exo": dict(dim_sample_exo),
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("BLOCK_SIZES:", blk_dims)
    print("INSERT_SCALES:", {k: dict(v) for k, v in insert_scales.items()})
    print("TOP_MSP_HEIGHTS:", all_msp_heights.most_common(10))
    print("DIM_USED_STYLES:", dict(dim_used_styles))
    for k, v in cat_summary.items():
        print(f"  {k}: heights={v['top_heights'][:3]} wf={v['top_wf'][:2]}")
    print("OUT:", OUT_JSON)


if __name__ == "__main__":
    main()
