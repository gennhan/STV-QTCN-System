# -*- coding: utf-8 -*-
"""Buoc 2.1: Quet nhanh danh muc toan bo sheet cua file .idw dang mo trong Inventor
(100% Read-Only, KHONG Activate sheet, KHONG Update2).
"""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bridge_inventor.extract_hierarchy import classify_sheet_type


def main():
    import win32com.client

    out_dir = ROOT / "workspace" / "02.02.01" / "01_from_inventor"
    out_dir.mkdir(parents=True, exist_ok=True)

    app = win32com.client.GetActiveObject("Inventor.Application")
    doc = app.ActiveDocument
    if int(doc.DocumentType) != 12292:
        raise SystemExit(f"ActiveDocument khong phai .idw (type={doc.DocumentType})")

    total = int(doc.Sheets.Count)
    active_name = str(doc.ActiveSheet.Name)
    sheets = []
    type_counts = Counter()

    for i in range(1, total + 1):
        sh = doc.Sheets.Item(i)
        name = str(sh.Name or f"Sheet:{i}")
        w_mm = round(float(sh.Width) * 10.0, 1)
        h_mm = round(float(sh.Height) * 10.0, 1)
        v_cnt = int(sh.DrawingViews.Count)
        pl_cnt = int(sh.PartsLists.Count)
        ref_path = ""
        ref_ext = ""
        if v_cnt > 0:
            try:
                ref_path = str(sh.DrawingViews.Item(1).ReferencedDocumentDescriptor.FullDocumentName or "")
                ref_ext = Path(ref_path).suffix.lower() if ref_path else ""
            except Exception:
                pass
        ref_doc_type = 12291 if ref_ext == ".iam" else (12290 if ref_ext == ".ipt" else None)
        stype = classify_sheet_type(name, "", pl_cnt > 0, ref_doc_type)
        type_counts[stype] += 1
        sheets.append({
            "index": i,
            "name": name,
            "sheet_type": stype,
            "size_mm": [w_mm, h_mm],
            "views_count": v_cnt,
            "parts_lists_count": pl_cnt,
            "ref_path": ref_path,
        })

    idx_path = out_dir / "idw_sheet_index.json"
    idx_path.write_text(json.dumps({
        "source_idw": str(doc.FullFileName),
        "active_sheet": active_name,
        "total_sheets": total,
        "type_counts": dict(type_counts),
        "sheets": sheets,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    # Find Pilot 02.02.01 candidates (by sheet name or ref_path containing 02.02.01 or Clamp)
    pilot = [
        s for s in sheets
        if "02.02.01" in s["name"] or "02.02.01" in s["ref_path"] or "clamp" in s["ref_path"].lower()
        or "cố định" in s["name"].lower() or "cố đinh" in s["name"].lower()
    ]
    md = [
        f"# Danh mục Sheet ứng viên Cụm Pilot `02.02.01`",
        f"- File `.idw`: `{doc.FullFileName}` | Tổng số tờ: **{total}** | Sheet đang mở: `{active_name}`",
        f"- Thống kê loại tờ toàn bộ: `{dict(type_counts)}`",
        "",
        "## Các tờ khớp `02.02.01` / `Clamp`",
        "| # | Tên Sheet | Loại | Khổ (mm) | Views | PL | File tham chiếu |",
        "|---:|---|---|---|---:|---:|---|",
    ]
    for s in pilot:
        md.append(f"| {s['index']} | `{s['name']}` | `{s['sheet_type']}` | {s['size_mm'][0]}×{s['size_mm'][1]} | {s['views_count']} | {s['parts_lists_count']} | `{Path(s['ref_path']).name if s['ref_path'] else ''}` |")

    md += ["", "## Các tờ xung quanh #53..#70 (để đối chiếu thứ tự cụm)",
           "| # | Tên Sheet | Loại | Views | PL | File tham chiếu |",
           "|---:|---|---|---:|---:|---|"]
    for s in sheets[52:70]:
        md.append(f"| {s['index']} | `{s['name']}` | `{s['sheet_type']}` | {s['views_count']} | {s['parts_lists_count']} | `{Path(s['ref_path']).name if s['ref_path'] else ''}` |")

    md_path = out_dir / "pilot_02_02_01_candidates.md"
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"STATUS: OK | IDW={Path(str(doc.FullFileName)).name} | total_sheets={total} | active={active_name}")
    print(f"TYPES: {dict(type_counts)}")
    print(f"PILOT_02.02.01_MATCHES: {len(pilot)} -> indexes={[s['index'] for s in pilot]}")
    print(f"OUT_INDEX: {idx_path}")
    print(f"OUT_MD: {md_path}")


if __name__ == "__main__":
    main()
