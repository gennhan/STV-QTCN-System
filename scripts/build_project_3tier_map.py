# -*- coding: utf-8 -*-
"""Chang 4: Phan tich toan bo 117 to cua bo ban ve Inventor (idw_sheet_index.json)
thanh Ban do 3 cap QTCN chuan co quan:
  - Cap 1: Quy trinh Tong lap (duoi .00.00.00.00)
  - Cap 2: Quy trinh SX Cum chi tiet / Don vi lap (duoi .00, khong phai .00.00.00.00)
  - Cap 3: Quy trinh SX Chi tiet tu che (duoi != .00)
Gom thanh cac Dot cuon chieu (Waves) theo nhom cum chinh (01, 02, 03, ...) va xuat:
  - workspace/HSDA_FULL/00_project_map/project_3tier_hierarchy.json
  - workspace/HSDA_FULL/00_project_map/PROJECT_3TIER_ROLLOUT_MAP.md
  - workspace/HSDA_FULL/00_project_map/PROJECT_3TIER_TRACKER.xlsx
Chay tren agy_py.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
INDEX_JSON = ROOT / "workspace" / "02.02.01" / "01_from_inventor" / "idw_sheet_index.json"
OUT_DIR = ROOT / "workspace" / "HSDA_FULL" / "00_project_map"

CODE_RE = re.compile(r"(\d{2}\.[A-ZĐ0-9\-]+(?:\.\d{2}){2,4})", re.IGNORECASE)
PILOT_SUFFIXES_DONE = {
    ".02.02.01.00",
    ".02.02.01.01",
    ".02.02.01.02",
    ".02.02.01.03",
    ".02.02.01.04",
    ".02.02.01.05",
    ".02.02.01.06",
}


def is_pilot_done(code: str) -> bool:
    return any(str(code or "").endswith(sfx) for sfx in PILOT_SUFFIXES_DONE)


def parse_sheet_code_and_name(sheet_name: str) -> tuple[str, str]:
    clean = re.sub(r":\d+$", "", str(sheet_name or "")).strip()
    m = CODE_RE.search(clean)
    code = m.group(1) if m else ""
    rest = clean[m.end():].strip() if m else clean
    rest = re.sub(r"^(BK|BL)\s*[-–]?\s*", "", rest, flags=re.IGNORECASE).strip()
    rest = re.sub(r"^[-–]\s*", "", rest).strip()
    return code, rest


def classify_tier(code: str, sheet_type: str, ref_path: str, title: str = "") -> tuple[int, str, str]:
    """Phan loai 3 cap QTCN chinh xac theo duoi Part Number (quy chuan co quan):
    - .00.00.00.00 -> Cap 1 (Quy trinh Tong lap)
    - duoi .00 (khac .00.00.00.00) -> Cap 2 (Quy trinh SX Cum / Don vi lap; rieng 'Mạch ...' gan co PCB)
    - duoi != .00 -> Cap 3 (Quy trinh SX Chi tiet tu che)
    Returns (tier_num, tier_label, cluster_group_key)."""
    if not code:
        return (0, "Danh mục / Không phân mã", "00_MISC")
    parts = code.split(".")
    tail = parts[-4:] if len(parts) >= 4 else parts[-2:]
    grp = f"{tail[0]}.{tail[1]}" if len(tail) >= 2 else tail[0]
    if len(tail) == 4 and tail == ["00", "00", "00", "00"]:
        return (1, "Cấp 1 - Quy trình Tổng lắp", "00_TONG_LAP")
    if parts[-1] == "00":
        is_pcb = "MẠCH " in str(title or "").upper() or "PCB" in str(title or "").upper()
        lbl = "Cấp 2 - Mạch điện tử (PCB — cần xác nhận)" if is_pcb else "Cấp 2 - Quy trình SX Cụm / Đơn vị lắp (.00)"
        return (2, lbl, grp)
    return (3, "Cấp 3 - Quy trình SX Chi tiết", grp)


def build_3tier_map(index_data: dict[str, Any]) -> dict[str, Any]:
    sheets = index_data.get("sheets", [])
    items_by_code: dict[str, dict[str, Any]] = {}
    skipped: list[dict[str, Any]] = []

    for sh in sheets:
        idx = int(sh["index"])
        sname = sh["name"]
        stype = sh.get("sheet_type", "BVCT")
        ref_path = sh.get("ref_path", "")
        views_cnt = int(sh.get("views_count", 0) or 0)
        code, title = parse_sheet_code_and_name(sname)

        if views_cnt == 0 and not code:
            skipped.append({"sheet_index": idx, "name": sname, "reason": "Tờ danh kê / không có hình chiếu"})
            continue

        tier_num, tier_label, grp_key = classify_tier(code, stype, ref_path, title)
        is_pcb = "PCB" in tier_label
        key = code or f"SHEET_{idx:03d}"
        if key not in items_by_code:
            items_by_code[key] = {
                "code": code or key,
                "name": title or sname,
                "tier": tier_num,
                "tier_label": tier_label,
                "is_pcb": is_pcb,
                "cluster_group": grp_key,
                "major_group": grp_key.split(".")[0] if "." in grp_key else grp_key,
                "document_type": "assembly" if tier_num == 1 else ("manufacture_subassembly" if tier_num == 2 else "manufacture_part"),
                "sheets": [],
                "bk_sheets": [],
                "bl_sheets": [],
                "bvct_sheets": [],
                "ref_paths": [],
                "status": "DONE_PILOT_V4" if is_pilot_done(code) else ("PCB_REVIEW" if is_pcb else "PENDING"),
            }
        rec = items_by_code[key]
        rec["sheets"].append(idx)
        if stype == "BK":
            rec["bk_sheets"].append(idx)
        elif stype == "BL":
            rec["bl_sheets"].append(idx)
        else:
            rec["bvct_sheets"].append(idx)
        if ref_path and ref_path not in rec["ref_paths"]:
            rec["ref_paths"].append(ref_path)
        # Prefer richer title (e.g. mixed-case BL title over all-caps BK or empty)
        if title and (not rec["name"] or len(title) > len(rec["name"])):
            rec["name"] = title

    items = sorted(items_by_code.values(), key=lambda x: (x["tier"], min(x["sheets"])))

    # Group into rollout waves by major_group (00_TONG_LAP, 01, 02, 03...)
    waves_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for it in items:
        waves_map[it["major_group"]].append(it)

    waves = []
    for w_idx, (mg, w_items) in enumerate(sorted(waves_map.items()), start=1):
        w_items_sorted = sorted(w_items, key=lambda x: min(x["sheets"]))
        all_sheets = sorted({s for it in w_items_sorted for s in it["sheets"]})
        done_cnt = sum(1 for it in w_items_sorted if it["status"] == "DONE_PILOT_V4")
        waves.append({
            "wave_id": f"WAVE_{w_idx:02d}_{mg}",
            "major_group": mg,
            "booklets_total": len(w_items_sorted),
            "booklets_done": done_cnt,
            "booklets_pending": len(w_items_sorted) - done_cnt,
            "tier1_count": sum(1 for it in w_items_sorted if it["tier"] == 1),
            "tier2_count": sum(1 for it in w_items_sorted if it["tier"] == 2),
            "tier3_count": sum(1 for it in w_items_sorted if it["tier"] == 3),
            "sheet_indices": all_sheets,
            "items": w_items_sorted,
        })

    return {
        "schema": "stv.project_3tier_map/1.0",
        "source_idw": index_data.get("source_idw", ""),
        "total_idw_sheets": index_data.get("total_sheets", len(sheets)),
        "skipped_sheets": skipped,
        "summary": {
            "total_qtcn_booklets": len(items),
            "tier1_tong_lap": sum(1 for it in items if it["tier"] == 1),
            "tier2_cum_lap": sum(1 for it in items if it["tier"] == 2 and not it.get("is_pcb")),
            "tier2_pcb": sum(1 for it in items if it.get("is_pcb")),
            "tier3_chi_tiet": sum(1 for it in items if it["tier"] == 3),
            "done_pilot_v4": sum(1 for it in items if it["status"] == "DONE_PILOT_V4"),
            "pending_mech": sum(1 for it in items if it["status"] == "PENDING"),
            "waves_count": len(waves),
        },
        "waves": waves,
    }


def write_markdown(pmap: dict[str, Any], out_md: Path) -> None:
    s = pmap["summary"]
    lines = [
        "# Bản đồ 3 Cấp QTCN & Kế hoạch Cuốn chiếu Toàn dự án (`BV-2D.HSDA.05.11.2026.idw`)",
        "",
        f"- **Nguồn Inventor:** `{pmap['source_idw']}` (**{pmap['total_idw_sheets']} tờ**)",
        f"- **Tổng số quyển QTCN cần lập:** **{s['total_qtcn_booklets']} quyển**",
        f"  - **Cấp 1 — Quy trình Tổng lắp (`.00.00.00.00`):** {s['tier1_tong_lap']} quyển",
        f"  - **Cấp 2 — Quy trình SX Cụm / Đơn vị lắp (`.00`, cơ khí):** {s['tier2_cum_lap']} quyển",
        f"  - **Mạch điện tử (`PCB` — cần xác nhận có lập QTCN cơ khí hay tách riêng):** {s['tier2_pcb']} tờ",
        f"  - **Cấp 3 — Quy trình SX Chi tiết (`!= .00`):** {s['tier3_chi_tiet']} quyển",
        f"- **Đã hoàn thành Pilot V4 (`02.02.01`):** **{s['done_pilot_v4']} quyển** | **Còn lại (cơ khí):** **{s['pending_mech']} quyển**",
        "",
        "## Tổng hợp các Đợt cuốn chiếu (Waves)",
        "",
        "| Wave | Nhóm cụm | Tổng quyển | Cấp 1 | Cấp 2 (`.00`) | Cấp 3 (Chi tiết) | Đã xong | Còn lại | Dải tờ IDW |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for w in pmap["waves"]:
        sh_rng = f"#{min(w['sheet_indices'])}..#{max(w['sheet_indices'])} ({len(w['sheet_indices'])} tờ)" if w["sheet_indices"] else "-"
        lines.append(
            f"| `{w['wave_id']}` | `{w['major_group']}` | {w['booklets_total']} | {w['tier1_count']} | {w['tier2_count']} | {w['tier3_count']} | {w['booklets_done']} | {w['booklets_pending']} | {sh_rng} |"
        )

    lines.append("")
    for w in pmap["waves"]:
        lines.append(f"## {w['wave_id']} (Nhóm `{w['major_group']}` — {w['booklets_total']} quyển)")
        lines.append("")
        lines.append("| STT | Cấp | Mã bản vẽ | Tên cụm / chi tiết | Tờ IDW | Trạng thái |")
        lines.append("|---:|---|---|---|---|---|")
        for idx, it in enumerate(w["items"], start=1):
            sh_s = ", ".join(f"#{n}" for n in it["sheets"])
            st = "✅ DONE (V4)" if it["status"] == "DONE_PILOT_V4" else ("🔌 PCB (Xác nhận)" if it.get("is_pcb") else "⏳ Chờ trích xuất")
            lines.append(f"| {idx} | Cấp {it['tier']} | `{it['code']}` | {it['name']} | {sh_s} | {st} |")
        lines.append("")

    out_md.write_text("\n".join(lines), encoding="utf-8")


def write_excel(pmap: dict[str, Any], out_xlsx: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Ke_hoach_3_Cap_QTCN"
    headers = ["STT", "Wave", "Cấp QTCN", "Loại hồ sơ", "Mã bản vẽ", "Tên cụm / chi tiết", "Tờ BK", "Tờ BL", "Tờ BVCT", "Trạng thái", "Ghi chú vật liệu (Cổng #1)"]
    ws.append(headers)

    fill_h = PatternFill("solid", fgColor="1F4E78")
    fill_done = PatternFill("solid", fgColor="E2EFDA")
    font_h = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    font_b = Font(name="Arial", size=10)
    thin = Side(style="thin", color="BFBFBF")
    bdr = Border(left=thin, right=thin, top=thin, bottom=thin)

    for c in range(1, len(headers) + 1):
        cell = ws.cell(1, c)
        cell.fill = fill_h
        cell.font = font_h
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = bdr
    ws.row_dimensions[1].height = 24

    row_no = 2
    stt = 1
    for w in pmap["waves"]:
        for it in w["items"]:
            ws.append([
                stt,
                w["wave_id"],
                f"Cấp {it['tier']}",
                it["document_type"],
                it["code"],
                it["name"],
                ",".join(str(x) for x in it["bk_sheets"]),
                ",".join(str(x) for x in it["bl_sheets"]),
                ",".join(str(x) for x in it["bvct_sheets"]),
                it["status"],
                "Đã duyệt Pilot V4" if it["status"] == "DONE_PILOT_V4" else "Chờ xác nhận Cổng #1",
            ])
            for c in range(1, len(headers) + 1):
                cell = ws.cell(row_no, c)
                cell.font = font_b
                cell.border = bdr
                if it["status"] == "DONE_PILOT_V4":
                    cell.fill = fill_done
                cell.alignment = Alignment(horizontal="center" if c in (1, 3, 7, 8, 9, 10) else "left", vertical="center")
            row_no += 1
            stt += 1

    widths = [6, 18, 10, 22, 28, 36, 10, 10, 12, 16, 26]
    for i, w_col in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w_col
    ws.freeze_panes = "A2"
    wb.save(out_xlsx)


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Phan cap 3 tang QTCN (bo mach PCB) tu idw_sheet_index.json")
    ap.add_argument("--index", default=str(INDEX_JSON), help="Duong dan toi idw_sheet_index.json")
    ap.add_argument("--out-dir", default=str(OUT_DIR), help="Thu muc xuat ban do 3 tang (00_project_map)")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    idx_data = json.loads(Path(args.index).read_text(encoding="utf-8"))
    pmap = build_3tier_map(idx_data)

    json_p = out_dir / "project_3tier_hierarchy.json"
    md_p = out_dir / "PROJECT_3TIER_ROLLOUT_MAP.md"
    xlsx_p = out_dir / "PROJECT_3TIER_TRACKER.xlsx"

    json_p.write_text(json.dumps(pmap, ensure_ascii=False, indent=2), encoding="utf-8")
    write_markdown(pmap, md_p)
    write_excel(pmap, xlsx_p)

    s = pmap["summary"]
    print(f"STATUS: OK | sheets={pmap['total_idw_sheets']} | booklets={s['total_qtcn_booklets']} (T1={s['tier1_tong_lap']}, T2_mech={s['tier2_cum_lap']}, PCB={s['tier2_pcb']}, T3={s['tier3_chi_tiet']}) | done={s['done_pilot_v4']} | pending_mech={s['pending_mech']}")
    for w in pmap["waves"]:
        print(f"  - {w['wave_id']}: {w['booklets_total']} booklets (T1={w['tier1_count']}, T2={w['tier2_count']}, T3={w['tier3_count']}) | done={w['booklets_done']}")
    print(f"OUT_MD: {md_p}")
    print(f"OUT_XLSX: {xlsx_p}")


if __name__ == "__main__":
    main()
