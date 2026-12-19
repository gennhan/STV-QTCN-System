# -*- coding: utf-8 -*-
"""Phan tich vi mo (Micro-Detail Audit) tu Mau_QTCN_1_cache.dxf:
- Trang Bia (BIA): kiem tra ATTRIB, font, suffix QT, quy tac dem So to / To so
- Ban ve Cong nghe (BVCN): tieu de, noi dung, ghi chu YCKT, view 2D/3D
- Quy dinh chung (QDC): toan van cau chu goc
- PTT: quy tac cot To so (5 vs 05), Dinh muc, Noi thuc hien, Ky hieu
- PNC/PLR: op nao co hinh ve (Chuan bi phoi / Gia cong / Nguoi / Son / Kiem tra / Bao quan),
  bang Nguyen vat lieu & Thiet bi tung loai NC, dinh dang dm/tl_hong/yckt/ycat/steps.
"""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import ezdxf

ROOT = Path(__file__).resolve().parents[1]
CACHE_DXF = ROOT / "templates_cad" / "dwt_generated" / "analysis" / "Mau_QTCN_1_cache.dxf"
OUT_JSON = ROOT / "templates_cad" / "dwt_generated" / "analysis" / "forensic_micro_details.json"


def _clean(s: str) -> str:
    s = (s or "").replace("\\P", "\n").replace("\\p", "\n")
    s = re.sub(r"\\[A-Za-z][^;]*;", "", s)
    return s.replace("{", "").replace("}", "").replace("%%c", "Ø").replace("%%C", "Ø").replace("%%p", "±").strip()


def main() -> int:
    doc = ezdxf.readfile(str(CACHE_DXF))
    msp = doc.modelspace()

    # 1. Inspect ALL BIA inserts (Khung to bia) + their ATTRIBs + surrounding texts
    bia_records = []
    khung_chung_boxes = []
    for e in msp:
        if e.dxftype() == "INSERT":
            bn = e.dxf.name
            ix, iy = float(e.dxf.insert.x), float(e.dxf.insert.y)
            sx, sy = float(e.dxf.get("xscale", 1.0)), float(e.dxf.get("yscale", 1.0))
            if bn == "Khung to bia":
                attribs = {a.dxf.tag: _clean(a.dxf.text) for a in e.attribs}
                bia_records.append({"ix": round(ix, 1), "iy": round(iy, 1), "sx": sx, "sy": sy, "attribs": attribs})
            elif bn == "Khung QT chung":
                khung_chung_boxes.append((ix - 297.0 * sx, iy, ix, iy + 210.0 * sy))

    # Also find ALL sheets by scanning Khung QT chung (use exact block extent)
    ex_x, ex_y = [], []
    for ent in doc.blocks["Khung QT chung"]:
        if ent.dxftype() == "LINE":
            ex_x.extend([ent.dxf.start.x, ent.dxf.end.x]); ex_y.extend([ent.dxf.start.y, ent.dxf.end.y])
        elif ent.dxftype() == "LWPOLYLINE":
            for p in ent.get_points(): ex_x.append(p[0]); ex_y.append(p[1])
    bx0, by0, bx1, by1 = min(ex_x), min(ex_y), max(ex_x), max(ex_y)

    # Collect every sheet (Khung QT chung)
    sheets = []
    for e in msp:
        if e.dxftype() == "INSERT" and e.dxf.name == "Khung QT chung":
            ix, iy = float(e.dxf.insert.x), float(e.dxf.insert.y)
            sx, sy = float(e.dxf.get("xscale", 1.0)), float(e.dxf.get("yscale", 1.0))
            x0, x1 = sorted([ix + bx0 * sx, ix + bx1 * sx])
            y0, y1 = sorted([iy + by0 * sy, iy + by1 * sy])
            sheets.append({"x0": x0, "y0": y0, "x1": x1, "y1": y1, "txts": [], "dims": 0, "geoms": 0, "blks": []})

    # Deduplicate
    uniq = []
    for s in sorted(sheets, key=lambda z: (-round(z["y0"] / 80), z["x0"])):
        if any(abs(u["x0"] - s["x0"]) < 30 and abs(u["y0"] - s["y0"]) < 30 for u in uniq):
            continue
        uniq.append(s)
    sheets = uniq

    def find_s(px, py):
        for i, s in enumerate(sheets):
            if (s["x0"] - 3) <= px <= (s["x1"] + 3) and (s["y0"] - 3) <= py <= (s["y1"] + 3):
                return i
        return None

    # Populate texts/dims/geoms/blocks per sheet
    for e in msp:
        et = e.dxftype()
        if et in ("TEXT", "MTEXT"):
            p = e.dxf.insert
            if et == "TEXT":
                ap = e.dxf.get("align_point", None)
                if ap is not None and (abs(ap.x) > 1e-3 or abs(ap.y) > 1e-3):
                    p = ap
            si = find_s(float(p.x), float(p.y))
            if si is not None:
                t = _clean(e.text if et == "MTEXT" else e.dxf.text)
                if t:
                    sheets[si]["txts"].append({
                        "t": t,
                        "lx": round(float(p.x) - sheets[si]["x0"], 1),
                        "ly": round(float(p.y) - sheets[si]["y0"], 1),
                    })
        elif et == "DIMENSION":
            dp = e.dxf.get("defpoint", None)
            if dp is not None:
                si = find_s(float(dp.x), float(dp.y))
                if si is not None:
                    sheets[si]["dims"] += 1
        elif et == "INSERT":
            if e.dxf.name not in ("Khung QT chung", "Khung ten QT", "Khung tien trinh", "Khung Nguyen cong"):
                si = find_s(float(e.dxf.insert.x), float(e.dxf.insert.y))
                if si is not None:
                    sheets[si]["blks"].append(e.dxf.name)
        elif et in ("LINE", "CIRCLE", "ARC", "LWPOLYLINE", "SPLINE", "ELLIPSE"):
            try:
                if et == "LINE": px, py = float(e.dxf.start.x), float(e.dxf.start.y)
                elif et in ("CIRCLE", "ARC", "ELLIPSE"): px, py = float(e.dxf.center.x), float(e.dxf.center.y)
                elif et == "LWPOLYLINE":
                    p0 = next(iter(e.get_points())); px, py = float(p0[0]), float(p0[1])
                else:
                    p0 = e.control_points[0]; px, py = float(p0[0]), float(p0[1])
                si = find_s(px, py)
                if si is not None:
                    # Count geometry inside body drawing zone (left panel for PNC, full body for BVCN)
                    lx, ly = px - sheets[si]["x0"], py - sheets[si]["y0"]
                    if 21 <= lx <= 155 and 70 <= ly <= 168:
                        sheets[si]["geoms"] += 1
            except Exception:
                pass

    # Group into booklets by row + split whenever BVCN restarts
    rows = []
    for s in sorted(sheets, key=lambda z: -z["y0"]):
        placed = False
        for r in rows:
            if abs(r[0]["y0"] - s["y0"]) < 60:
                r.append(s); placed = True; break
        if not placed:
            rows.append([s])
    for r in rows:
        r.sort(key=lambda z: z["x0"])

    # Detailed inspection of 1 complete PART booklet & 1 complete ASSEMBLY booklet + aggregate stats across ALL PNCs
    op_category_stats = {}
    numbering_audit = []
    full_part_booklet = None
    full_asm_booklet = None
    qdc_full_texts = []
    bvcn_notes = []
    pnc_params_samples = []
    ptt_toso_formats = Counter()
    ptt_dm_samples = []
    ptt_noithuchien_samples = []
    header_toso_formats = Counter()
    footer_dates_counter = Counter()

    for r in rows:
        # Check if row has multiple booklets (when BVCN appears twice)
        cur_bk = []
        sub_bks = []
        for s in r:
            hdr = " ".join(t["t"] for t in s["txts"] if t["ly"] >= 182).upper()
            if "BẢN VẼ CÔNG NGHỆ" in hdr and cur_bk:
                sub_bks.append(cur_bk)
                cur_bk = [s]
            else:
                cur_bk.append(s)
        if cur_bk:
            sub_bks.append(cur_bk)

        for bk in sub_bks:
            # Find matching BIA immediately to the left of bk[0]
            bx = bk[0]["x0"]
            by = bk[0]["y0"]
            matched_bia = None
            for b in bia_records:
                if abs(b["iy"] - by) < 80 and 150 <= (bx - (b["ix"] - 272)) <= 360:
                    matched_bia = b
                    break
                if abs(b["iy"] - by) < 80 and abs(b["ix"] - bx) < 400:
                    matched_bia = b

            bk_pages = []
            for s in bk:
                so_to = next((t["t"] for t in s["txts"] if t["ly"] >= 182 and "SỐ TỜ" in t["t"].upper()), "")
                to_so = next((t["t"] for t in s["txts"] if t["ly"] >= 182 and "TỜ SỐ" in t["t"].upper()), "")
                if to_so:
                    m = re.search(r"(\d+)", to_so)
                    if m:
                        header_toso_formats["ZERO_PAD" if len(m.group(1)) == 2 else "NO_PAD"] += 1
                title_txts = [t["t"] for t in sorted(s["txts"], key=lambda z: (-z["ly"], z["lx"])) if t["ly"] >= 182 and 68 <= t["lx"] <= 155]
                title = " / ".join(title_txts)
                up_t = title.upper()
                all_up = " ".join(t["t"].upper() for t in s["txts"])

                # Footer dates
                for t in s["txts"]:
                    if t["ly"] < 30 and re.search(r"\d{1,2}/\d{2,4}", t["t"]):
                        footer_dates_counter[t["t"]] += 1

                if "BẢN VẼ CÔNG NGHỆ" in up_t:
                    kind = "BVCN"
                    notes = [t["t"] for t in s["txts"] if 31 <= t["ly"] <= 95 and len(t["t"]) > 15]
                    if notes and len(bvcn_notes) < 8:
                        bvcn_notes.append({"title": title, "notes": notes, "dims": s["dims"], "geoms": s["geoms"]})
                elif "QUY ĐỊNH CHUNG" in all_up:
                    kind = "QDC"
                    if len(qdc_full_texts) < 3:
                        body = [t["t"] for t in sorted(s["txts"], key=lambda z: -z["ly"]) if 32 <= t["ly"] <= 181]
                        qdc_full_texts.append({"so_to": so_to, "to_so": to_so, "body": body})
                elif "SƠ ĐỒ QUÁ TRÌNH" in up_t:
                    kind = "SDQT"
                elif "TIẾN TRÌNH" in up_t:
                    kind = "PTT"
                    for t in s["txts"]:
                        if 32 <= t["ly"] <= 170:
                            if 125 <= t["lx"] <= 139 and re.match(r"^\d+$", t["t"]):
                                ptt_toso_formats["ZERO_PAD" if len(t["t"]) == 2 else "NO_PAD"] += 1
                            elif 261 <= t["lx"] <= 273 and len(ptt_dm_samples) < 15:
                                ptt_dm_samples.append(t["t"])
                            elif 273 <= t["lx"] <= 292 and len(ptt_noithuchien_samples) < 15:
                                ptt_noithuchien_samples.append(t["t"])
                elif "NGUYÊN CÔNG" in up_t:
                    kind = "PNC"
                    # Params strip (180..188)
                    params = [t["t"] for t in sorted(s["txts"], key=lambda z: z["lx"]) if 179 <= t["ly"] <= 188 and t["lx"] < 156]
                    if len(pnc_params_samples) < 15:
                        pnc_params_samples.append({"title": title, "params": params})
                    # Materials & Equipment table (y: 30..78)
                    mats = [t["t"] for t in sorted(s["txts"], key=lambda z: (-z["ly"], z["lx"])) if 31 <= t["ly"] <= 78 and 156 <= t["lx"] <= 225]
                    eqs = [t["t"] for t in sorted(s["txts"], key=lambda z: (-z["ly"], z["lx"])) if 31 <= t["ly"] <= 78 and 225 <= t["lx"] <= 292]
                    steps = [t["t"] for t in sorted(s["txts"], key=lambda z: -z["ly"]) if 31 <= t["ly"] <= 80 and 20 <= t["lx"] <= 155]
                    yckt = [t["t"] for t in sorted(s["txts"], key=lambda z: -z["ly"]) if 91 <= t["ly"] <= 179 and 156 <= t["lx"] <= 292]

                    # Categorize NC type
                    if "CHUẨN BỊ" in up_t: cat = "CHUAN_BI"
                    elif "KIỂM TRA" in up_t: cat = "KIEM_TRA"
                    elif "BẢO QUẢN" in up_t or "NHẬP KHO" in up_t: cat = "BAO_QUAN"
                    elif "SƠN" in up_t or "ANOT" in up_t: cat = "SON_ANOT"
                    elif "BAVIA" in up_t or "NGUỘI" in up_t or "VỆ SINH" in up_t: cat = "NGUOI_BAVIA"
                    elif "LẮP RÁP" in up_t: cat = "LAP_RAP"
                    else: cat = "GIA_CONG"

                    st = op_category_stats.setdefault(cat, {"count": 0, "with_geom": 0, "with_dims": 0, "with_blks": 0, "with_mats": 0, "sample": None})
                    st["count"] += 1
                    if s["geoms"] > 5: st["with_geom"] += 1
                    if s["dims"] > 0: st["with_dims"] += 1
                    if s["blks"]: st["with_blks"] += 1
                    if mats: st["with_mats"] += 1
                    if st["sample"] is None:
                        st["sample"] = {
                            "title": title, "to_so": to_so, "geoms": s["geoms"], "dims": s["dims"], "blks": s["blks"][:5],
                            "params": params, "steps": steps[:3], "yckt": yckt[:3], "mats": mats[:6], "eqs": eqs[:6],
                        }
                else:
                    kind = "OTHER"

                bk_pages.append({"kind": kind, "title": title, "so_to": so_to, "to_so": to_so, "geoms": s["geoms"], "dims": s["dims"]})

            # Record numbering audit
            first_toso = bk_pages[0]["to_so"] if bk_pages else ""
            last_toso = bk_pages[-1]["to_so"] if bk_pages else ""
            so_to_hdr = bk_pages[0]["so_to"] if bk_pages else ""
            bia_so_to = matched_bia["attribs"].get("SOTO", "") if matched_bia else ""
            numbering_audit.append({
                "n_non_bia_sheets": len(bk_pages),
                "bia_so_to": bia_so_to,
                "hdr_so_to": so_to_hdr,
                "first_sheet": f"{bk_pages[0]['kind']} ({first_toso})",
                "last_sheet": f"{bk_pages[-1]['kind']} ({last_toso})",
                "bia_ky_hieu": matched_bia["attribs"].get("KYHIEUCHITIET", "") if matched_bia else "",
                "bia_ten": matched_bia["attribs"].get("TENCHITIETQT", "") if matched_bia else "",
            })
            if full_asm_booklet is None and bk_pages and "THIẾT BỊ CHỐNG VA ĐÂM" in bk_pages[0]["title"].upper():
                full_asm_booklet = {"bia": matched_bia, "pages": bk_pages}
            if full_part_booklet is None and bk_pages and "NẮP NGOÀI CẦU CHÌ" in " ".join(t["t"] for t in bk[0]["txts"]).upper():
                full_part_booklet = {"bia": matched_bia, "pages": bk_pages}

    out = {
        "bia_count": len(bia_records),
        "bia_sample_attribs": [b["attribs"] for b in bia_records[:10]],
        "numbering_audit_sample": numbering_audit[:15],
        "header_toso_formats": dict(header_toso_formats),
        "ptt_toso_formats": dict(ptt_toso_formats),
        "ptt_dm_samples": ptt_dm_samples,
        "ptt_noithuchien_samples": ptt_noithuchien_samples,
        "footer_dates_found": dict(footer_dates_counter.most_common(10)),
        "bvcn_notes": bvcn_notes,
        "qdc_full_texts": qdc_full_texts,
        "pnc_params_samples": pnc_params_samples[:10],
        "op_category_stats": op_category_stats,
        "full_asm_booklet": full_asm_booklet,
        "full_part_booklet": full_part_booklet,
    }
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"MICRO_AUDIT DONE -> {OUT_JSON.relative_to(ROOT)}")
    print(f"BIA_COUNT={len(bia_records)} | HDR_TOSO={dict(header_toso_formats)} | PTT_TOSO={dict(ptt_toso_formats)}")
    print("OP_CATEGORY_STATS:")
    for k, v in op_category_stats.items():
        print(f"  {k}: total={v['count']} geom={v['with_geom']} dims={v['with_dims']} blks={v['with_blks']} mats={v['with_mats']}")
    print("NUMBERING_FIRST3:", numbering_audit[:3])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
