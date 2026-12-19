# -*- coding: utf-8 -*-
"""Trich xuat chi tiet:
1. Cau truc Khung to bia & Bia thuc te trong ModelSpace
2. Hinh hoc cac block ky hieu ga dat (A$C1D102131, A$C38334672, A$C40176D40, A$C5F66128C, Mui Khoan, Dao Phay Ngon)
3. Noi dung dien thuc te tren 3 to PTT + 3 to PNC + 2 to PLR (toa do tuong doi goc to A4 297x210)
4. Danh sach cac may moc, ten nguyen cong, vat lieu, bac tho thuc te trong toan bo 58 to PTT.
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


def inspect_block_full(doc, name):
    if name not in doc.blocks:
        return None
    blk = doc.blocks[name]
    ents = []
    for e in blk:
        et = e.dxftype()
        d = {"type": et, "layer": getattr(e.dxf, "layer", "0"), "color": getattr(e.dxf, "color", 256)}
        if et == "LINE":
            d["p1"] = [round(e.dxf.start.x, 3), round(e.dxf.start.y, 3)]
            d["p2"] = [round(e.dxf.end.x, 3), round(e.dxf.end.y, 3)]
        elif et == "LWPOLYLINE":
            d["pts"] = [[round(p[0], 3), round(p[1], 3)] for p in e.get_points("xy")]
            d["closed"] = bool(e.closed)
        elif et == "ARC":
            d["c"] = [round(e.dxf.center.x, 3), round(e.dxf.center.y, 3)]
            d["r"] = round(e.dxf.radius, 3)
            d["a1"] = round(e.dxf.start_angle, 1)
            d["a2"] = round(e.dxf.end_angle, 1)
        elif et == "CIRCLE":
            d["c"] = [round(e.dxf.center.x, 3), round(e.dxf.center.y, 3)]
            d["r"] = round(e.dxf.radius, 3)
        elif et in ("TEXT", "MTEXT", "ATTDEF"):
            loc = e.dxf.insert
            d["pos"] = [round(loc.x, 3), round(loc.y, 3)]
            d["h"] = round(float(getattr(e.dxf, "height", getattr(e.dxf, "char_height", 0.0))), 2)
            d["style"] = getattr(e.dxf, "style", "")
            if et == "ATTDEF":
                d["tag"] = e.dxf.tag
                d["prompt"] = getattr(e.dxf, "prompt", "")
                d["text"] = clean_text(e.dxf.text)
            else:
                d["text"] = clean_text(e.dxf.text if et == "TEXT" else e.text)
        elif et == "LEADER":
            d["verts"] = [[round(float(v[0]), 3), round(float(v[1]), 3)] for v in e.vertices]
        elif et == "SOLID":
            d["verts"] = [[round(getattr(e.dxf, f"vtx{i}").x, 3), round(getattr(e.dxf, f"vtx{i}").y, 3)] for i in range(4)]
        ents.append(d)
    return {"name": name, "count": len(ents), "entities": ents}


def main():
    doc = ezdxf.readfile(str(DXF_PATH))
    msp = doc.modelspace()

    # 1. Inspect key blocks in full
    target_blocks = [
        "Khung to bia",
        "A$C1D102131",
        "A$C38334672",
        "A$C40176D40",
        "A$C09673250",
        "A$C5F66128C",
        "Mũi Khoan",
        "Dao Phay Ngón",
        "DatumFilled45",
    ]
    blk_details = {bn: inspect_block_full(doc, bn) for bn in target_blocks}

    # 2. Collect all MSP texts, lines/polylines color/lineweight stats, and inserts
    msp_texts = []
    ptt_origins = []
    pnc_origins = []
    qt_chung_origins = []
    symbol_inserts = defaultdict(list)

    for e in msp:
        et = e.dxftype()
        if et in ("TEXT", "MTEXT"):
            txt = clean_text(e.dxf.text if et == "TEXT" else e.text)
            if txt:
                loc = e.dxf.insert
                msp_texts.append({
                    "x": round(float(loc.x), 2),
                    "y": round(float(loc.y), 2),
                    "h": round(float(getattr(e.dxf, "height", getattr(e.dxf, "char_height", 0.0))), 2),
                    "style": getattr(e.dxf, "style", ""),
                    "layer": getattr(e.dxf, "layer", "0"),
                    "color": getattr(e.dxf, "color", 256),
                    "text": txt,
                })
        elif et == "INSERT":
            bn = e.dxf.name
            ix, iy = round(float(e.dxf.insert.x), 2), round(float(e.dxf.insert.y), 2)
            sx = round(float(getattr(e.dxf, "xscale", 1.0)), 3)
            sy = round(float(getattr(e.dxf, "yscale", 1.0)), 3)
            rot = round(float(getattr(e.dxf, "rotation", 0.0)), 1)
            if bn == "Khung tien trinh":
                ptt_origins.append((ix, iy, sx, sy))
            elif bn == "Khung Nguyen cong":
                pnc_origins.append((ix, iy, sx, sy))
            elif bn == "Khung QT chung":
                qt_chung_origins.append((ix, iy, sx, sy))
            elif bn in ("A$C1D102131", "A$C38334672", "A$C40176D40", "A$C09673250", "Mũi Khoan", "Dao Phay Ngón"):
                symbol_inserts[bn].append((ix, iy, sx, sy, rot))

    # Normalized sheet frame: when Khung tien trinh / Khung Nguyen cong is at (ix, iy) with scale 1:
    # Its bbox is [ix-272, iy, ix, iy+158]
    # The full A4 sheet outer frame (297x210) is [ix-292, iy-30, ix+5, iy+180]
    # So relative to A4 bottom-left corner (ox = ix-292, oy = iy-30):
    #   x_rel = x - (ix - 292), y_rel = y - (iy - 30)
    def sheet_texts_rel(ix, iy):
        ox, oy = ix - 292.0, iy - 30.0
        out = []
        for t in msp_texts:
            xr = round(t["x"] - ox, 2)
            yr = round(t["y"] - oy, 2)
            if -2 <= xr <= 299 and -2 <= yr <= 212:
                out.append({**t, "xr": xr, "yr": yr})
        out.sort(key=lambda z: (-z["yr"], z["xr"]))
        return out

    # Inspect 4 PTT sheets + aggregate operations/machines/departments across ALL PTT sheets
    ptt_samples = []
    op_names = Counter()
    equip_names = Counter()
    workplaces = Counter()
    materials = Counter()
    grades = Counter()
    for idx, (ix, iy, sx, sy) in enumerate(ptt_origins):
        if abs(sx - 1.0) > 0.05:
            continue
        rel = sheet_texts_rel(ix, iy)
        if idx < 5:
            ptt_samples.append({"origin": [ix, iy], "texts": [{"xr": t["xr"], "yr": t["yr"], "h": t["h"], "text": t["text"]} for t in rel]})
        for t in rel:
            xr, yr, txt = t["xr"], t["yr"], t["text"]
            if 30 <= yr <= 170:
                if 28 <= xr <= 125:
                    op_names[txt.split("\n")[0][:60]] += 1
                elif 138 <= xr <= 209:
                    equip_names[txt.split("\n")[0][:60]] += 1
                elif 249 <= xr <= 261:
                    grades[txt[:15]] += 1
                elif 273 <= xr <= 292:
                    workplaces[txt[:20]] += 1
            elif yr >= 195 and 220 <= xr <= 273:
                materials[txt[:40]] += 1

    # Inspect 5 PNC sheets (choose ones that actually contain fixture symbols A$C1D102131!)
    pnc_with_symbols = []
    for ix, iy, sx, sy in pnc_origins:
        if abs(sx - 1.0) > 0.05:
            continue
        ox, oy = ix - 292.0, iy - 30.0
        syms = []
        for bn, plist in symbol_inserts.items():
            for px, py, psx, psy, prot in plist:
                xr, yr = round(px - ox, 1), round(py - oy, 1)
                if 20 <= xr <= 156 and 30 <= yr <= 172:
                    syms.append({"block": bn, "xr": xr, "yr": yr, "sx": psx, "sy": psy, "rot": prot})
        if syms:
            rel = sheet_texts_rel(ix, iy)
            pnc_with_symbols.append({
                "origin": [ix, iy],
                "symbols": syms,
                "texts": [{"xr": t["xr"], "yr": t["yr"], "h": t["h"], "text": t["text"]} for t in rel[:45]],
            })
            if len(pnc_with_symbols) >= 4:
                break

    # Also inspect 1 actual Cover sheet (Bìa) around (991.81, -237.96) and 1 PLR sheet around (2776.99, 120.97)
    def region_texts(cx, cy, dx=160, dy=120):
        out = [t for t in msp_texts if abs(t["x"] - cx) <= dx and abs(t["y"] - cy) <= dy]
        out.sort(key=lambda z: (-z["y"], z["x"]))
        return [{"x": t["x"], "y": t["y"], "h": t["h"], "style": t["style"], "text": t["text"]} for t in out[:40]]

    bia_manufacture_sample = region_texts(1125, -250, dx=160, dy=120)
    bia_assembly_sample = region_texts(1125, 190, dx=160, dy=120)
    plr_pnc_sample = region_texts(2900, 180, dx=160, dy=120)

    # Check how machining surfaces are highlighted inside the 4 pnc_with_symbols sketch areas (layer/color/lineweight)
    sketch_style_stats = Counter()
    pnc_boxes = [(p["origin"][0] - 272, p["origin"][1], p["origin"][0] - 135.5, p["origin"][1] + 142) for p in pnc_with_symbols]
    for e in msp:
        et = e.dxftype()
        if et not in ("LINE", "LWPOLYLINE", "CIRCLE", "ARC"):
            continue
        try:
            if et == "LINE":
                px, py = e.dxf.start.x, e.dxf.start.y
            elif et == "LWPOLYLINE":
                pt = next(iter(e.get_points("xy")), None)
                if not pt: continue
                px, py = pt[0], pt[1]
            else:
                px, py = e.dxf.center.x, e.dxf.center.y
            for b in pnc_boxes:
                if b[0] <= px <= b[2] and b[1] <= py <= b[3]:
                    lw = getattr(e.dxf, "lineweight", -1)
                    col = getattr(e.dxf, "color", 256)
                    lay = getattr(e.dxf, "layer", "0")
                    sketch_style_stats[(lay, col, lw)] += 1
                    break
        except Exception:
            pass

    out = {
        "block_details": blk_details,
        "ptt_count": len(ptt_origins),
        "pnc_count": len(pnc_origins),
        "top_operations": op_names.most_common(30),
        "top_equipment": equip_names.most_common(30),
        "top_grades": grades.most_common(15),
        "top_workplaces": workplaces.most_common(15),
        "top_materials": materials.most_common(20),
        "sketch_style_stats": {f"{k[0]}|col={k[1]}|lw={k[2]}": v for k, v in sketch_style_stats.most_common(20)},
        "ptt_samples": ptt_samples,
        "pnc_with_symbols": pnc_with_symbols,
        "bia_manufacture_sample": bia_manufacture_sample,
        "bia_assembly_sample": bia_assembly_sample,
        "plr_pnc_sample": plr_pnc_sample,
    }

    out_json = ANALYSIS_DIR / "qtcn_details_and_samples.json"
    out_json.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # Compact summary MD
    md = ["# Chi tiết Block Đồ gá, Tờ Bìa, Nội dung PTT/PNC/PLR mẫu", ""]
    md.append("## 1. Chi tiết Block `Khung to bia` và Block Ký hiệu Gá đặt / Dao cụ")
    for bn, bd in blk_details.items():
        if not bd: continue
        md.append(f"### `{bn}` ({bd['count']} entities)")
        for ent in bd["entities"][:15]:
            md.append(f"- `{ent}`")
        if bd["count"] > 15:
            md.append(f"- ... (+{bd['count'] - 15} entities trong JSON)")
    md.append("")
    md.append("## 2. Thống kê Công nghệ thực tế từ toàn bộ 58 tờ PTT")
    md.append("- **Top Nguyên công:** " + "; ".join(f"{k} ({v})" for k, v in op_names.most_common(15)))
    md.append("- **Top Thiết bị / Máy móc:** " + "; ".join(f"{k} ({v})" for k, v in equip_names.most_common(15)))
    md.append("- **Bậc thợ:** " + "; ".join(f"{k} ({v})" for k, v in grades.most_common(10)))
    md.append("- **Nơi thực hiện:** " + "; ".join(f"{k} ({v})" for k, v in workplaces.most_common(10)))
    md.append("- **Vật liệu (ô Header):** " + "; ".join(f"{k} ({v})" for k, v in materials.most_common(12)))
    md.append("- **Style nét trong vùng Sơ đồ PNC (layer|color|lw):** " + "; ".join(f"{k}={v}" for k, v in out["sketch_style_stats"].items()))
    md.append("")
    md.append("## 3. Mẫu nội dung Tờ Bìa Chế tạo & Tờ Bìa Lắp ráp")
    md.append("### Bìa Chế tạo:")
    for t in bia_manufacture_sample[:20]:
        md.append(f"- `({t['x']}, {t['y']})` h={t['h']}: {t['text'].replace(chr(10), ' / ')}")
    md.append("### Bìa Lắp ráp:")
    for t in bia_assembly_sample[:20]:
        md.append(f"- `({t['x']}, {t['y']})` h={t['h']}: {t['text'].replace(chr(10), ' / ')}")
    md.append("")
    md.append("## 4. Mẫu PTT #1 (tọa độ tương đối gốc A4 297×210)")
    if ptt_samples:
        for t in ptt_samples[0]["texts"][:35]:
            md.append(f"- `({t['xr']}, {t['yr']})` h={t['h']}: {t['text'].replace(chr(10), ' / ')}")
    md.append("")
    md.append("## 5. Mẫu PNC có ký hiệu gá đặt #1 (tọa độ tương đối gốc A4 297×210)")
    if pnc_with_symbols:
        md.append(f"- Symbols inside sketch: `{pnc_with_symbols[0]['symbols']}`")
        for t in pnc_with_symbols[0]["texts"][:35]:
            md.append(f"- `({t['xr']}, {t['yr']})` h={t['h']}: {t['text'].replace(chr(10), ' / ')}")
    md.append("")
    md.append("## 6. Mẫu PNC Lắp ráp (PLR)")
    for t in plr_pnc_sample[:25]:
        md.append(f"- `({t['x']}, {t['y']})` h={t['h']}: {t['text'].replace(chr(10), ' / ')}")

    out_md = ANALYSIS_DIR / "qtcn_details_summary.md"
    out_md.write_text("\n".join(md), encoding="utf-8")

    print(f"STATUS: OK | PTT={len(ptt_origins)} | PNC={len(pnc_origins)} | PNC_WITH_SYMS={len(pnc_with_symbols)}")
    print("TOP_OPS: " + ", ".join(f"{k}({v})" for k, v in op_names.most_common(6)))
    print("TOP_EQUIP: " + ", ".join(f"{k}({v})" for k, v in equip_names.most_common(6)))
    print("SKETCH_STYLES: " + ", ".join(f"{k}={v}" for k, v in list(out["sketch_style_stats"].items())[:5]))
    print(f"OUT_MD: {out_md}")


if __name__ == "__main__":
    main()
