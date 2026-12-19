# -*- coding: utf-8 -*-
"""Trich xuat chi tiet hinh hoc va noi dung cac khung bieu mau QTCN (Bia, PTT, PNC, PLR),
thu vien block ky hieu ga dat/dao cu, va cac mau quy trinh thuc te tu Mau_QTCN_1_cache.dxf.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import ezdxf

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS_DIR = ROOT / "templates_cad" / "dwt_generated" / "analysis"
DXF_PATH = ANALYSIS_DIR / "Mau_QTCN_1_cache.dxf"


def clean_text(s: str) -> str:
    if not s:
        return ""
    s = re.sub(r"\\P", "\n", s)
    s = re.sub(r"\\[A-Za-z][^;]*;", "", s)
    s = s.replace("{", "").replace("}", "")
    return s.strip()


def dump_block_geometry(doc, blk_name: str):
    if blk_name not in doc.blocks:
        return None
    blk = doc.blocks[blk_name]
    lines = []
    polys = []
    texts = []
    inserts = []
    other = Counter()
    xs, ys = [], []

    for e in blk:
        et = e.dxftype()
        layer = getattr(e.dxf, "layer", "0")
        color = getattr(e.dxf, "color", 256)
        if et == "LINE":
            x1, y1 = round(float(e.dxf.start.x), 3), round(float(e.dxf.start.y), 3)
            x2, y2 = round(float(e.dxf.end.x), 3), round(float(e.dxf.end.y), 3)
            lines.append({"p1": [x1, y1], "p2": [x2, y2], "layer": layer, "color": color})
            xs.extend([x1, x2]); ys.extend([y1, y2])
        elif et == "LWPOLYLINE":
            pts = [[round(float(p[0]), 3), round(float(p[1]), 3)] for p in e.get_points("xy")]
            polys.append({"pts": pts, "closed": bool(e.closed), "layer": layer, "color": color})
            for p in pts:
                xs.append(p[0]); ys.append(p[1])
        elif et in ("TEXT", "MTEXT"):
            txt = clean_text(e.dxf.text if et == "TEXT" else e.text)
            loc = e.dxf.insert
            x, y = round(float(loc.x), 3), round(float(loc.y), 3)
            h = round(float(getattr(e.dxf, "height", getattr(e.dxf, "char_height", 0.0))), 3)
            st = getattr(e.dxf, "style", "")
            rot = round(float(getattr(e.dxf, "rotation", 0.0)), 1)
            texts.append({"type": et, "x": x, "y": y, "h": h, "style": st, "rot": rot, "layer": layer, "text": txt})
            xs.append(x); ys.append(y)
        elif et == "INSERT":
            loc = e.dxf.insert
            inserts.append({
                "name": e.dxf.name,
                "x": round(float(loc.x), 3),
                "y": round(float(loc.y), 3),
                "sx": round(float(getattr(e.dxf, "xscale", 1.0)), 3),
                "sy": round(float(getattr(e.dxf, "yscale", 1.0)), 3),
                "rot": round(float(getattr(e.dxf, "rotation", 0.0)), 1),
                "layer": layer,
            })
        else:
            other[et] += 1

    # Extract unique horizontal & vertical line coordinates (rounded to 0.1 mm)
    v_lines = defaultdict(list)  # x -> [(y_min, y_max)]
    h_lines = defaultdict(list)  # y -> [(x_min, x_max)]
    all_segs = list(lines)
    for pl in polys:
        pts = pl["pts"]
        n = len(pts)
        for i in range(n - 1):
            all_segs.append({"p1": pts[i], "p2": pts[i + 1]})
        if pl["closed"] and n >= 3:
            all_segs.append({"p1": pts[-1], "p2": pts[0]})
    for seg in all_segs:
        x1, y1 = seg["p1"]
        x2, y2 = seg["p2"]
        if abs(x1 - x2) < 0.05 and abs(y2 - y1) >= 0.5:
            v_lines[round(x1, 2)].append([round(min(y1, y2), 2), round(max(y1, y2), 2)])
        elif abs(y1 - y2) < 0.05 and abs(x2 - x1) >= 0.5:
            h_lines[round(y1, 2)].append([round(min(x1, x2), 2), round(max(x1, x2), 2)])

    bbox = [min(xs), min(ys), max(xs), max(ys)] if xs else None
    return {
        "name": blk_name,
        "bbox": bbox,
        "size": [round(bbox[2] - bbox[0], 2), round(bbox[3] - bbox[1], 2)] if bbox else None,
        "counts": {"lines": len(lines), "polys": len(polys), "texts": len(texts), "inserts": len(inserts), **dict(other)},
        "inserts": inserts,
        "v_grid": {str(k): v for k, v in sorted(v_lines.items())},
        "h_grid": {str(k): v for k, v in sorted(h_lines.items())},
        "texts": sorted(texts, key=lambda t: (-t["y"], t["x"])),
        "lines": lines,
        "polys": polys,
    }


def main():
    doc = ezdxf.readfile(str(DXF_PATH))
    msp = doc.modelspace()

    # 1. Inspect core QTCN blocks in detail
    core_block_names = [
        "Khung QT chung",
        "Khung QT Chung vs ChuKy",
        "Khung ten QT",
        "Khung tien trinh",
        "Khung Nguyen cong",
        "Khung A3",
        "123",
    ]
    core_blocks = {}
    for bn in core_block_names:
        info = dump_block_geometry(doc, bn)
        if info:
            core_blocks[bn] = info

    # 2. List ALL 108 non-anonymous blocks with complete info (to find every fixture/tool/cover/PLR block)
    all_blocks_summary = []
    msp_insert_count = Counter()
    msp_inserts_by_name = defaultdict(list)
    for e in msp:
        if e.dxftype() == "INSERT":
            bn = e.dxf.name
            msp_insert_count[bn] += 1
            msp_inserts_by_name[bn].append((
                round(float(e.dxf.insert.x), 2),
                round(float(e.dxf.insert.y), 2),
                round(float(getattr(e.dxf, "xscale", 1.0)), 3),
                round(float(getattr(e.dxf, "yscale", 1.0)), 3),
                round(float(getattr(e.dxf, "rotation", 0.0)), 1),
            ))

    for blk in doc.blocks:
        bn = blk.name
        if bn.startswith("*Model_Space") or bn.startswith("*Paper_Space") or bn.startswith("*D") or bn.startswith("*X"):
            continue
        ec = Counter()
        txts = []
        sub = []
        xs, ys = [], []
        for e in blk:
            et = e.dxftype()
            ec[et] += 1
            if et == "TEXT":
                t = clean_text(e.dxf.text)
                if t: txts.append(t)
            elif et == "MTEXT":
                t = clean_text(e.text)
                if t: txts.append(t)
            elif et == "INSERT":
                sub.append(e.dxf.name)
            try:
                if et == "LINE":
                    xs += [e.dxf.start.x, e.dxf.end.x]; ys += [e.dxf.start.y, e.dxf.end.y]
                elif et == "LWPOLYLINE":
                    for p in e.get_points("xy"): xs.append(p[0]); ys.append(p[1])
                elif et in ("CIRCLE", "ARC"):
                    xs += [e.dxf.center.x - e.dxf.radius, e.dxf.center.x + e.dxf.radius]
                    ys += [e.dxf.center.y - e.dxf.radius, e.dxf.center.y + e.dxf.radius]
                elif et == "SOLID":
                    for k in ("vtx0", "vtx1", "vtx2", "vtx3"):
                        v = getattr(e.dxf, k)
                        xs.append(v.x); ys.append(v.y)
            except Exception:
                pass
        sz = [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2)] if xs else [0, 0]
        all_blocks_summary.append({
            "name": bn,
            "msp_inserts": msp_insert_count[bn],
            "size": sz,
            "entities": dict(ec),
            "sub_blocks": sub,
            "texts": txts[:15],
        })
    all_blocks_summary.sort(key=lambda b: (-b["msp_inserts"], b["name"]))

    # 3. Search ModelSpace for Bìa (To bia QT style or BÌA / QUY TRÌNH CÔNG NGHỆ texts) and PLR (Lắp ráp)
    bia_texts = []
    plr_texts = []
    all_msp_texts = []
    red_layers_or_colors = Counter()
    for e in msp:
        et = e.dxftype()
        col = getattr(e.dxf, "color", 256)
        lay = getattr(e.dxf, "layer", "0")
        if col == 1:
            red_layers_or_colors[(et, lay)] += 1
        if et in ("TEXT", "MTEXT"):
            txt = clean_text(e.dxf.text if et == "TEXT" else e.text)
            if not txt:
                continue
            loc = e.dxf.insert
            x, y = round(float(loc.x), 2), round(float(loc.y), 2)
            h = round(float(getattr(e.dxf, "height", getattr(e.dxf, "char_height", 0.0))), 2)
            st = getattr(e.dxf, "style", "")
            item = {"x": x, "y": y, "h": h, "style": st, "layer": lay, "text": txt}
            all_msp_texts.append(item)
            up = txt.upper()
            if st == "To bia QT" or "BÌA" in up or "QUY TRÌNH CÔNG NGHỆ" in up or "PHIẾU LẮP" in up or "LẮP RÁP" in up:
                if "LẮP RÁP" in up or "PHIẾU LẮP" in up:
                    plr_texts.append(item)
                else:
                    bia_texts.append(item)

    # 4. Inspect how Khung QT chung / Khung QT Chung vs ChuKy / Khung tien trinh / Khung Nguyen cong align in MSP!
    # Take first 3 Khung tien trinh inserts and find co-located blocks & texts within their A4 frame
    def inspect_sheet_around(ix, iy, w=300, h=220, x_off=-295, y_off=-30):
        x0, x1 = ix + x_off, ix + x_off + w
        y0, y1 = iy + y_off, iy + y_off + h
        co_blocks = []
        for bn, plist in msp_inserts_by_name.items():
            for px, py, sx, sy, rot in plist:
                if x0 - 15 <= px <= x1 + 15 and y0 - 15 <= py <= y1 + 15:
                    co_blocks.append({"name": bn, "x": px, "y": py, "dx": round(px - ix, 2), "dy": round(py - iy, 2), "sx": sx, "sy": sy})
        co_texts = [t for t in all_msp_texts if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1]
        co_texts.sort(key=lambda t: (-t["y"], t["x"]))
        return {"origin": [ix, iy], "co_blocks": co_blocks, "texts": co_texts[:80]}

    sample_ptt = []
    for pos in msp_inserts_by_name["Khung tien trinh"][:3]:
        sample_ptt.append(inspect_sheet_around(pos[0], pos[1], w=305, h=225, x_off=-295, y_off=-45))

    sample_pnc = []
    for pos in msp_inserts_by_name["Khung Nguyen cong"][:4]:
        sample_pnc.append(inspect_sheet_around(pos[0], pos[1], w=305, h=225, x_off=-295, y_off=-45))

    # Inspect regions around Bìa texts (cluster by 350mm proximity)
    bia_clusters = []
    for bt in bia_texts:
        placed = False
        for cl in bia_clusters:
            if abs(bt["x"] - cl["cx"]) < 350 and abs(bt["y"] - cl["cy"]) < 300:
                cl["items"].append(bt)
                placed = True
                break
        if not placed:
            bia_clusters.append({"cx": bt["x"], "cy": bt["y"], "items": [bt]})

    # Inspect regions around PLR texts
    plr_clusters = []
    for pt in plr_texts:
        placed = False
        for cl in plr_clusters:
            if abs(pt["x"] - cl["cx"]) < 350 and abs(pt["y"] - cl["cy"]) < 250:
                cl["items"].append(pt)
                placed = True
                break
        if not placed:
            plr_clusters.append({"cx": pt["x"], "cy": pt["y"], "items": [pt]})

    # Inspect fixture/symbol candidate blocks in detail (A$C*, Mũi Khoan, Dao Phay Ngón, Surface*, etc.)
    symbol_blocks = {}
    for bi in all_blocks_summary:
        bn = bi["name"]
        if (bn.startswith("A$C") or "Khoan" in bn or "Dao" in bn or "Phay" in bn
                or "Tiện" in bn or "Kẹp" in bn or "Chốt" in bn or "Gá" in bn
                or "Surface" in bn or "Balloon" in bn or bi["size"][0] <= 120 and bi["msp_inserts"] >= 2):
            symbol_blocks[bn] = dump_block_geometry(doc, bn)

    result = {
        "core_blocks": core_blocks,
        "all_blocks_summary": all_blocks_summary,
        "red_color1_entities": {f"{k[0]}@{k[1]}": v for k, v in red_layers_or_colors.most_common(20)},
        "sample_ptt": sample_ptt,
        "sample_pnc": sample_pnc,
        "bia_clusters": bia_clusters[:10],
        "plr_clusters": plr_clusters[:10],
        "symbol_blocks_names": list(symbol_blocks.keys()),
        "symbol_blocks": symbol_blocks,
    }

    out_json = ANALYSIS_DIR / "qtcn_deep_extract.json"
    out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # Build human-readable summary md
    md = ["# Phân tích Chuyên sâu Cấu trúc Khung & Ký hiệu QTCN (`Mau QTCN 1.dwg`)", ""]
    for bn in core_block_names:
        cb = core_blocks.get(bn)
        if not cb:
            continue
        md.append(f"## Block `{bn}`")
        md.append(f"- BBox: `{cb['bbox']}` | Size: `{cb['size']}` | Entities: `{cb['counts']}`")
        if cb["inserts"]:
            md.append(f"- Sub-inserts: `{cb['inserts']}`")
        md.append(f"- V-grid X ({len(cb['v_grid'])}): `{list(cb['v_grid'].keys())}`")
        md.append(f"- H-grid Y ({len(cb['h_grid'])}): `{list(cb['h_grid'].keys())}`")
        md.append("- Texts inside block:")
        for t in cb["texts"]:
            md.append(f"  - `({t['x']}, {t['y']})` h={t['h']} [{t['style']}]: {t['text'].replace(chr(10), ' / ')}")
        md.append("")

    md.append("## Tương quan ghép tờ mẫu (Co-located blocks)")
    if sample_ptt:
        md.append(f"- Mẫu PTT #1 origin={sample_ptt[0]['origin']}:")
        for b in sample_ptt[0]["co_blocks"]:
            md.append(f"  - `{b['name']}` dx={b['dx']}, dy={b['dy']}, scale=({b['sx']},{b['sy']})")
    if sample_pnc:
        md.append(f"- Mẫu PNC #1 origin={sample_pnc[0]['origin']}:")
        for b in sample_pnc[0]["co_blocks"]:
            md.append(f"  - `{b['name']}` dx={b['dx']}, dy={b['dy']}, scale=({b['sx']},{b['sy']})")

    md.append("")
    md.append(f"## Cụm Bìa tìm thấy ({len(bia_clusters)} cụm)")
    for i, cl in enumerate(bia_clusters[:6]):
        md.append(f"- Cụm #{i+1} quanh ({cl['cx']}, {cl['cy']}): " + " | ".join(f"{x['text'][:40]} (h={x['h']},{x['style']})" for x in cl["items"][:8]))

    md.append("")
    md.append(f"## Cụm Lắp ráp (PLR) tìm thấy ({len(plr_clusters)} cụm)")
    for i, cl in enumerate(plr_clusters[:6]):
        md.append(f"- Cụm #{i+1} quanh ({cl['cx']}, {cl['cy']}): " + " | ".join(f"{x['text'][:50]} (h={x['h']})" for x in cl["items"][:6]))

    md.append("")
    md.append(f"## Danh sách toàn bộ 108 block ({len(all_blocks_summary)} block)")
    for bi in all_blocks_summary:
        md.append(f"- `{bi['name']}`: {bi['msp_inserts']}x | size={bi['size']} | ent={bi['entities']} | sub={bi['sub_blocks']} | txt={bi['texts'][:3]}")

    md.append("")
    md.append(f"## Đối tượng màu đỏ (ACI=1) trong ModelSpace (tô bề mặt gia công)")
    for k, v in red_layers_or_colors.most_common(15):
        md.append(f"- `{k[0]} @ {k[1]}`: {v}")

    out_md = ANALYSIS_DIR / "qtcn_deep_summary.md"
    out_md.write_text("\n".join(md), encoding="utf-8")

    # Stdout hygiene (<= 15 lines)
    print(f"STATUS: OK | core_blocks={len(core_blocks)} | all_blocks={len(all_blocks_summary)}")
    print(f"BIA_CLUSTERS={len(bia_clusters)} | PLR_CLUSTERS={len(plr_clusters)} | SYMBOL_BLOCKS={len(symbol_blocks)}")
    print("RED_COLOR1_TOP: " + ", ".join(f"{k[0]}@{k[1]}={v}" for k, v in red_layers_or_colors.most_common(5)))
    print(f"OUT_JSON: {out_json}")
    print(f"OUT_MD: {out_md}")


if __name__ == "__main__":
    main()
