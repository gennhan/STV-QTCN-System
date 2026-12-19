# -*- coding: utf-8 -*-
"""Kiem toan phap y toan dien (Forensic Deep Audit) 100% cac to ban ve trong Mau QTCN 1.dwg
(qua Mau_QTCN_1_cache.dxf) de doi chieu tung chi tiet nho nhat voi pipeline STV-QTCN-System hien tai.

Chay qua:
  conda run -n qtcn_py --no-capture-output python scripts/forensic_audit_mau_qtcn.py
"""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from typing import Any

import ezdxf

ROOT = Path(__file__).resolve().parents[1]
CACHE_DXF = ROOT / "templates_cad" / "dwt_generated" / "analysis" / "Mau_QTCN_1_cache.dxf"
OUT_JSON = ROOT / "templates_cad" / "dwt_generated" / "analysis" / "forensic_audit_mau_qtcn.json"

FRAME_BLOCKS = {"Khung to bia", "Khung QT chung", "Khung tien trinh", "Khung Nguyen cong"}


def _clean_mtext(s: str) -> str:
    if not s:
        return ""
    s = s.replace("\\P", "\n").replace("\\p", "\n")
    s = re.sub(r"\\[A-Za-z][^;]*;", "", s)
    s = s.replace("{", "").replace("}", "")
    s = s.replace("%%c", "Ø").replace("%%C", "Ø").replace("%%p", "±").replace("%%P", "±").replace("%%d", "°")
    return s.strip()


def _text_pos(e) -> tuple[float, float] | None:
    try:
        if e.dxftype() == "TEXT":
            ap = e.dxf.get("align_point", None)
            ip = e.dxf.insert
            p = ap if (ap is not None and (abs(ap.x) > 1e-3 or abs(ap.y) > 1e-3)) else ip
            return (float(p.x), float(p.y))
        if e.dxftype() == "MTEXT":
            p = e.dxf.insert
            return (float(p.x), float(p.y))
    except Exception:
        pass
    return None


def main() -> int:
    doc = ezdxf.readfile(str(CACHE_DXF))
    msp = doc.modelspace()

    # 1. Locate all A4 sheet frames by their block inserts
    raw_frames: list[dict[str, Any]] = []
    block_counts = Counter()
    for e in msp:
        if e.dxftype() == "INSERT":
            bn = e.dxf.name
            block_counts[bn] += 1
            if bn in ("Khung to bia", "Khung QT chung"):
                ix, iy = float(e.dxf.insert.x), float(e.dxf.insert.y)
                sx, sy = float(e.dxf.get("xscale", 1.0)), float(e.dxf.get("yscale", 1.0))
                raw_frames.append({"block": bn, "ix": ix, "iy": iy, "sx": sx, "sy": sy})

    # Determine bounding box of each frame block in its local coordinates
    blk_extents: dict[str, tuple[float, float, float, float]] = {}
    for bn in ("Khung to bia", "Khung QT chung", "Khung tien trinh", "Khung Nguyen cong", "Khung ten QT"):
        if bn not in doc.blocks:
            continue
        xs, ys = [], []
        for ent in doc.blocks[bn]:
            t = ent.dxftype()
            if t == "LINE":
                xs.extend([ent.dxf.start.x, ent.dxf.end.x])
                ys.extend([ent.dxf.start.y, ent.dxf.end.y])
            elif t == "LWPOLYLINE":
                for p in ent.get_points():
                    xs.append(p[0]); ys.append(p[1])
        if xs:
            blk_extents[bn] = (round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2))

    # Build sheets with world bbox (x0, y0, x1, y1)
    sheets: list[dict[str, Any]] = []
    for rf in raw_frames:
        ex = blk_extents.get(rf["block"], (0, 0, 297, 210))
        x0 = rf["ix"] + ex[0] * rf["sx"]
        y0 = rf["iy"] + ex[1] * rf["sy"]
        x1 = rf["ix"] + ex[2] * rf["sx"]
        y1 = rf["iy"] + ex[3] * rf["sy"]
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        sheets.append({
            "frame_block": rf["block"],
            "bbox": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)],
            "w": round(x1 - x0, 2),
            "h": round(y1 - y0, 2),
            "texts": [],
            "sub_blocks": [],
            "dim_count": 0,
            "hatch_count": 0,
            "layers_geom": Counter(),
        })

    # Deduplicate overlapping frames (same center within 20mm)
    dedup: list[dict[str, Any]] = []
    for s in sorted(sheets, key=lambda z: (-round(z["bbox"][1] / 100.0), z["bbox"][0])):
        cx = (s["bbox"][0] + s["bbox"][2]) / 2
        cy = (s["bbox"][1] + s["bbox"][3]) / 2
        if any(abs((d["bbox"][0] + d["bbox"][2]) / 2 - cx) < 30 and abs((d["bbox"][1] + d["bbox"][3]) / 2 - cy) < 30 for d in dedup):
            continue
        dedup.append(s)
    sheets = dedup

    # Index sheets by row (y bucket every 250mm) for fast spatial assignment
    def _find_sheet(px: float, py: float):
        for idx, s in enumerate(sheets):
            x0, y0, x1, y1 = s["bbox"]
            if (x0 - 2) <= px <= (x1 + 2) and (y0 - 2) <= py <= (y1 + 2):
                return idx
        return None

    # Assign texts, inserts, dims, hatches to sheets
    for e in msp:
        et = e.dxftype()
        if et in ("TEXT", "MTEXT"):
            pos = _text_pos(e)
            if not pos:
                continue
            si = _find_sheet(pos[0], pos[1])
            if si is None:
                continue
            x0, y0, _, _ = sheets[si]["bbox"]
            txt = _clean_mtext(e.text if et == "MTEXT" else e.dxf.text)
            if not txt:
                continue
            sheets[si]["texts"].append({
                "t": txt,
                "lx": round(pos[0] - x0, 1),
                "ly": round(pos[1] - y0, 1),
                "h": round(float(e.dxf.char_height if et == "MTEXT" else e.dxf.height), 2),
                "style": str(e.dxf.get("style", "")),
                "color": int(e.dxf.get("color", 256)),
                "layer": str(e.dxf.get("layer", "")),
            })
        elif et == "INSERT":
            ix, iy = float(e.dxf.insert.x), float(e.dxf.insert.y)
            si = _find_sheet(ix, iy)
            if si is not None and e.dxf.name not in ("Khung to bia", "Khung QT chung"):
                sheets[si]["sub_blocks"].append(e.dxf.name)
        elif et == "DIMENSION":
            dp = e.dxf.get("defpoint", None)
            if dp is not None:
                si = _find_sheet(float(dp.x), float(dp.y))
                if si is not None:
                    sheets[si]["dim_count"] += 1
        elif et == "HATCH":
            # approximate first vertex
            try:
                p0 = e.paths.paths[0].vertices[0]
                si = _find_sheet(float(p0[0]), float(p0[1]))
                if si is not None:
                    sheets[si]["hatch_count"] += 1
            except Exception:
                pass
        elif et in ("LINE", "CIRCLE", "ARC", "LWPOLYLINE"):
            try:
                if et == "LINE":
                    px, py = float(e.dxf.start.x), float(e.dxf.start.y)
                elif et in ("CIRCLE", "ARC"):
                    px, py = float(e.dxf.center.x), float(e.dxf.center.y)
                else:
                    p0 = next(iter(e.get_points()))
                    px, py = float(p0[0]), float(p0[1])
                si = _find_sheet(px, py)
                if si is not None:
                    sheets[si]["layers_geom"][str(e.dxf.get("layer", ""))] += 1
            except Exception:
                pass

    # Group sheets into rows (each row = 1 booklet!) by y0 within 60mm
    rows: list[list[dict[str, Any]]] = []
    for s in sorted(sheets, key=lambda z: -z["bbox"][1]):
        placed = False
        for r in rows:
            if abs(r[0]["bbox"][1] - s["bbox"][1]) < 60:
                r.append(s)
                placed = True
                break
        if not placed:
            rows.append([s])
    for r in rows:
        r.sort(key=lambda z: z["bbox"][0])

    # Classify each sheet and extract key fields
    def _classify_sheet(s: dict[str, Any]) -> dict[str, Any]:
        txts = s["texts"]
        if s["frame_block"] == "Khung to bia":
            bia_lines = sorted(txts, key=lambda z: -z["ly"])
            so_to = ""
            ky_hieu = ""
            tieu_de = ""
            ten_dt = ""
            nam = ""
            for t in bia_lines:
                up = t["t"].upper()
                if "SỐ TỜ" in up:
                    so_to = t["t"]
                elif "KÝ HIỆU" in up:
                    ky_hieu = t["t"]
                elif "QUY TRÌNH" in up:
                    tieu_de = t["t"]
                elif "TÊN " in up:
                    ten_dt = t["t"]
                elif "NĂM " in up:
                    nam = t["t"]
            return {
                "kind": "BIA",
                "tieu_de": tieu_de,
                "ten_dt": ten_dt,
                "ky_hieu": ky_hieu,
                "so_to": so_to,
                "nam": nam,
                "all_texts": [t["t"] for t in bia_lines],
            }

        # Non-cover sheet: read header (ly > 180)
        hdr_txts = [t for t in txts if t["ly"] >= 182]
        so_to = ""
        to_so = ""
        title_parts = []
        for t in sorted(hdr_txts, key=lambda z: (-z["ly"], z["lx"])):
            up = t["t"].upper()
            if "SỐ TỜ" in up:
                so_to = t["t"]
            elif "TỜ SỐ" in up:
                to_so = t["t"]
            elif 65 <= t["lx"] <= 160:
                title_parts.append(t["t"])
        title = " | ".join(title_parts)
        up_title = title.upper()
        sub_set = set(s["sub_blocks"])
        all_up = " ".join(t["t"].upper() for t in txts)

        if "BẢN VẼ CÔNG NGHỆ" in up_title or "BẢN VẼ TỔNG LẮP" in up_title or "BẢN VẼ LẮP" in up_title:
            kind = "BVCN"
        elif "QUY ĐỊNH CHUNG" in all_up:
            kind = "QDC"
        elif "SƠ ĐỒ QUÁ TRÌNH" in up_title:
            kind = "SDQT"
        elif "TIẾN TRÌNH" in up_title or "Khung tien trinh" in sub_set:
            kind = "PTT"
        elif "NGUYÊN CÔNG" in up_title or "Khung Nguyen cong" in sub_set:
            kind = "PNC"
        elif "BẢNG KÊ" in up_title:
            kind = "BK"
        else:
            kind = "OTHER"

        # Footer & body details
        body_txts = [t["t"] for t in sorted(txts, key=lambda z: (-z["ly"], z["lx"])) if 30 <= t["ly"] <= 182]
        ftr_txts = [t["t"] for t in sorted(txts, key=lambda z: (-z["ly"], z["lx"])) if t["ly"] < 30]
        return {
            "kind": kind,
            "title": title,
            "so_to": so_to,
            "to_so": to_so,
            "sub_blocks": sorted(sub_set),
            "dim_count": s["dim_count"],
            "hatch_count": s["hatch_count"],
            "n_texts": len(txts),
            "body_sample": body_txts[:8],
            "footer_dates": [x for x in ftr_txts if re.search(r"\d{1,2}/\d{2,4}", x)],
            "layers_top": dict(s["layers_geom"].most_common(6)),
        }

    booklets = []
    seq_patterns = Counter()
    pitch_xs = []
    numbering_rules = Counter()
    bia_titles = Counter()
    bia_kyhieu_suffix = Counter()
    bvcn_titles = Counter()
    bvcn_samples = []
    qdc_samples = []
    pnc_title_formats = Counter()
    pnc_special_ops = []  # Chuẩn bị, Kiểm tra, Sơn, Bảo quản
    ptt_samples = []
    sdqt_samples = []

    for r_idx, row in enumerate(rows):
        b_sheets = []
        for i in range(len(row) - 1):
            dx = round(row[i + 1]["bbox"][0] - row[i]["bbox"][0], 2)
            pitch_xs.append(dx)
        for s in row:
            info = _classify_sheet(s)
            b_sheets.append(info)
            if info["kind"] == "BIA":
                bia_titles[info["tieu_de"]] += 1
                m = re.search(r"\b(QT\w*)\s*$", info["ky_hieu"])
                bia_kyhieu_suffix[m.group(1) if m else "NONE"] += 1
            elif info["kind"] == "BVCN":
                bvcn_titles[info["title"]] += 1
                if len(bvcn_samples) < 5:
                    bvcn_samples.append({
                        "row": r_idx,
                        "title": info["title"],
                        "so_to": info["so_to"],
                        "to_so": info["to_so"],
                        "dim_count": info["dim_count"],
                        "hatch_count": info["hatch_count"],
                        "body_sample": info["body_sample"],
                        "layers_top": info["layers_top"],
                    })
            elif info["kind"] == "QDC" and len(qdc_samples) < 3:
                qdc_samples.append({"row": r_idx, "title": info["title"], "so_to": info["so_to"], "to_so": info["to_so"], "body": info["body_sample"]})
            elif info["kind"] == "SDQT" and len(sdqt_samples) < 3:
                sdqt_samples.append({"row": r_idx, "title": info["title"], "so_to": info["so_to"], "to_so": info["to_so"], "body": info["body_sample"]})
            elif info["kind"] == "PTT" and len(ptt_samples) < 3:
                ptt_samples.append({"row": r_idx, "so_to": info["so_to"], "to_so": info["to_so"], "body": info["body_sample"]})
            elif info["kind"] == "PNC":
                t_up = info["title"].upper()
                if re.search(r"NGUYÊN CÔNG\s+0\d", t_up):
                    pnc_title_formats["ZERO_PADDED (01)"] += 1
                elif re.search(r"NGUYÊN CÔNG\s+\d", t_up):
                    pnc_title_formats["NO_ZERO_PAD (1)"] += 1
                else:
                    pnc_title_formats["OTHER"] += 1
                if any(k in t_up for k in ("CHUẨN BỊ", "KIỂM TRA", "BẢO QUẢN", "NHẬP KHO", "SƠN", "VỆ SINH")):
                    if len(pnc_special_ops) < 20:
                        pnc_special_ops.append({
                            "row": r_idx,
                            "title": info["title"],
                            "to_so": info["to_so"],
                            "dim_count": info["dim_count"],
                            "sub_blocks": info["sub_blocks"],
                            "has_drawing_geom": sum(info["layers_top"].values()) > 25,
                        })

        kinds = [x["kind"] for x in b_sheets]
        # Collapse consecutive PNCs for pattern summary
        collapsed = []
        for k in kinds:
            if k == "PNC" and collapsed and collapsed[-1] == "PNC*":
                continue
            collapsed.append("PNC*" if k == "PNC" else k)
        seq_patterns[" -> ".join(collapsed)] += 1

        # Analyze page numbering rule (BIA count vs Tờ số 01)
        if b_sheets and b_sheets[0]["kind"] == "BIA" and len(b_sheets) >= 2:
            m_st = re.search(r"(\d+)", b_sheets[0]["so_to"])
            m_t1 = re.search(r"(\d+)", b_sheets[1].get("to_so", ""))
            m_tlast = re.search(r"(\d+)", b_sheets[-1].get("to_so", ""))
            if m_st and m_t1 and m_tlast:
                st_n = int(m_st.group(1))
                t1_n = int(m_t1.group(1))
                tlast_n = int(m_tlast.group(1))
                n_total = len(b_sheets)
                n_no_bia = len(b_sheets) - 1
                numbering_rules[f"first_after_bia=T{t1_n:02d} | bia_so_to==n_no_bia:{st_n==n_no_bia} | bia_so_to==n_total:{st_n==n_total} | last==bia_so_to:{tlast_n==st_n}"] += 1

        booklets.append({
            "row_idx": r_idx,
            "n_sheets": len(b_sheets),
            "sequence": " -> ".join(collapsed),
            "bia_so_to": b_sheets[0].get("so_to", "") if b_sheets else "",
            "sheet2_kind_to_so": f"{b_sheets[1]['kind']}({b_sheets[1].get('to_so','')})" if len(b_sheets) > 1 else "",
            "last_kind_to_so": f"{b_sheets[-1]['kind']}({b_sheets[-1].get('to_so','')})" if b_sheets else "",
        })

    # Inspect fixture/symbol blocks used inside Mau QTCN 1
    non_frame_blocks = {k: v for k, v in block_counts.most_common(40) if k not in FRAME_BLOCKS and not k.startswith("*")}

    # Inspect layer table and styles
    layers_info = {l.dxf.name: {"color": l.dxf.color, "lt": l.dxf.linetype, "lw": l.dxf.lineweight} for l in doc.layers}
    styles_info = {s.dxf.name: {"font": s.dxf.font, "width": round(float(s.dxf.width), 3), "oblique": round(float(s.dxf.oblique), 2)} for s in doc.styles}

    report = {
        "total_sheets_detected": len(sheets),
        "total_booklet_rows": len(rows),
        "frame_block_extents": blk_extents,
        "pitch_x_common": Counter(round(p, 1) for p in pitch_xs).most_common(10),
        "sequence_patterns": seq_patterns.most_common(20),
        "numbering_rules": numbering_rules.most_common(10),
        "bia_titles": bia_titles.most_common(15),
        "bia_kyhieu_suffix": bia_kyhieu_suffix.most_common(10),
        "bvcn_titles": bvcn_titles.most_common(10),
        "bvcn_samples": bvcn_samples,
        "qdc_samples": qdc_samples,
        "sdqt_samples": sdqt_samples,
        "ptt_samples": ptt_samples,
        "pnc_title_formats": pnc_title_formats.most_common(10),
        "pnc_special_ops": pnc_special_ops,
        "top_blocks": non_frame_blocks,
        "styles": styles_info,
        "layers_count": len(layers_info),
        "booklets_overview": booklets,
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"AUDITED: {len(sheets)} sheets across {len(rows)} booklets -> {OUT_JSON.relative_to(ROOT)}")
    print("TOP SEQUENCES:", seq_patterns.most_common(5))
    print("NUMBERING:", numbering_rules.most_common(5))
    print("PITCH_X:", Counter(round(p, 1) for p in pitch_xs).most_common(5))
    print("BIA_SUFFIX:", bia_kyhieu_suffix.most_common(5))
    print("BVCN_TITLES:", bvcn_titles.most_common(5))
    print("PNC_TITLE_FMT:", pnc_title_formats.most_common(5))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
