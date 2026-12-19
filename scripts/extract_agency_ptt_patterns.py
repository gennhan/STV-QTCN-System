# -*- coding: utf-8 -*-
"""Trich xuat toan bo trinh tu nguyen cong thuc te tu 58 to PTT trong Mau_QTCN_1_cache.dxf
(dac biet cac chi tiet Nhom 6061, Tien/Phay, Cao su, va Lap rap) de hoc tap toi da chuan co quan.
"""
from __future__ import annotations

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
    s = re.sub(r"\\P", " ", s)
    s = re.sub(r"\\[A-Za-z][^;]*;", "", s)
    s = s.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", s).strip()


def main():
    doc = ezdxf.readfile(str(DXF_PATH))
    msp = doc.modelspace()

    ptt_origins = []
    msp_texts = []
    for e in msp:
        et = e.dxftype()
        if et == "INSERT" and e.dxf.name == "Khung tien trinh":
            sx = round(float(getattr(e.dxf, "xscale", 1.0)), 2)
            if abs(sx - 1.0) < 0.05:
                ptt_origins.append((float(e.dxf.insert.x), float(e.dxf.insert.y)))
        elif et in ("TEXT", "MTEXT"):
            txt = clean_text(e.dxf.text if et == "TEXT" else e.text)
            if txt:
                msp_texts.append((float(e.dxf.insert.x), float(e.dxf.insert.y), txt))

    routes = []
    for idx, (ix, iy) in enumerate(ptt_origins, 1):
        ox, oy = ix - 292.0, iy - 30.0
        part_name = ""
        material = ""
        code = ""
        # Group rows by Y band (y_rel in [30..170], step 6mm)
        row_buckets = {}
        for x, y, txt in msp_texts:
            xr, yr = x - ox, y - oy
            if not (-2 <= xr <= 299 and -2 <= yr <= 212):
                continue
            if yr >= 195 and 150 <= xr <= 223:
                part_name = txt.replace("Tên cụm, nhóm, chi tiết:", "").strip()
            elif yr >= 195 and 222 <= xr <= 273:
                material = txt
            elif 187 <= yr <= 195 and 150 <= xr <= 223:
                code = txt
            elif 30 <= yr <= 170:
                rb = round((170.42 - yr) / 6.0)
                cell = row_buckets.setdefault(rb, {"stt": "", "op": "", "equip": "", "code": "", "grade": "", "dm": ""})
                if xr < 28:
                    cell["stt"] = txt
                elif 28 <= xr < 125:
                    cell["op"] = (cell["op"] + " " + txt).strip()
                elif 138 <= xr < 209:
                    cell["equip"] = (cell["equip"] + " " + txt).strip()
                elif 209 <= xr < 249:
                    cell["code"] = (cell["code"] + " " + txt).strip()
                elif 249 <= xr < 261:
                    cell["grade"] = txt
                elif 261 <= xr < 273:
                    cell["dm"] = txt

        ops = [row_buckets[k] for k in sorted(row_buckets) if row_buckets[k]["op"]]
        routes.append({
            "ptt_idx": idx,
            "code": code,
            "name": part_name,
            "material": material,
            "ops_count": len(ops),
            "ops": ops,
        })

    out_json = ANALYSIS_DIR / "agency_58_ptt_routes.json"
    out_json.write_text(json.dumps(routes, ensure_ascii=False, indent=2), encoding="utf-8")

    # Build concise markdown grouping key patterns: Nhom 6061, Tien/Phay, Cao su, Lap rap
    md = [f"# Toàn bộ {len(routes)} trình tự PTT thực tế trích từ `Mau QTCN 1.dwg`", ""]
    groups = [
        ("1. Chi tiết Nhôm 6061 & Gia công cắt gọt (Tiện / Phay / Khoan)",
         [r for r in routes if "NHÔM" in r["material"].upper() or any(k in " ".join(o["op"].upper() for o in r["ops"]) for k in ("TIỆN", "PHAY", "KHOAN"))]),
        ("2. Chi tiết Cao su / Phi kim",
         [r for r in routes if "CAO SU" in r["material"].upper()][:4]),
        ("3. Quy trình Lắp ráp / Cụm",
         [r for r in routes if any(k in " ".join(o["op"].upper() for o in r["ops"]) for k in ("LẮP RÁP", "LẮP"))][:6]),
    ]
    for title, items in groups:
        md.append(f"## {title} ({len(items)} mẫu)")
        for r in items[:12]:
            md.append(f"### `{r['code']}` — {r['name']} | VL: `{r['material']}` ({r['ops_count']} NC)")
            for o in r["ops"]:
                md.append(f"- NC {o['stt']}: **{o['op']}** | TB: `{o['equip']}` (`{o['code']}`) | Bậc: `{o['grade']}` | ĐM: `{o['dm']}`")
            md.append("")

    out_md = ANALYSIS_DIR / "agency_ptt_patterns.md"
    out_md.write_text("\n".join(md), encoding="utf-8")

    print(f"STATUS: OK | extracted_ptt_routes={len(routes)}")
    print(f"AL_OR_MACHINED={len(groups[0][1])} | RUBBER={len(groups[1][1])} | ASSEMBLY={len(groups[2][1])}")
    print(f"OUT_MD: {out_md}")


if __name__ == "__main__":
    main()
