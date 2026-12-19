# -*- coding: utf-8 -*-
"""Khoang trong #5c: Xuat song song bang duyet Cong #1 (Markdown) va bao cao Excel dinh muc
(.xlsx qua openpyxl tren agy_py) tu 1 nguon chan ly duy nhat qtcn_plan.json.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def _style_header(ws, row_idx: int, n_cols: int):
    fill = PatternFill("solid", fgColor="1F4E78")
    font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c in range(1, n_cols + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    ws.row_dimensions[row_idx].height = 24


def _style_data_rows(ws, start_row: int, end_row: int, n_cols: int):
    font = Font(name="Arial", size=10)
    thin = Side(style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for r in range(start_row, end_row + 1):
        for c in range(1, n_cols + 1):
            cell = ws.cell(row=r, column=c)
            cell.font = font
            cell.border = border
            cell.alignment = Alignment(vertical="center", wrap_text=True)


def _autofit(ws, max_width: int = 44):
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        best = 10
        for cell in col:
            val = str(cell.value or "")
            for line in val.splitlines():
                best = max(best, len(line) + 3)
        ws.column_dimensions[col_letter].width = min(best, max_width)


def export_excel_norms(plan: dict[str, Any], pagination: dict[str, Any], out_xlsx: Path) -> Path:
    """Xuat file Excel dinh muc 4 sheet khop 100% voi qtcn_plan.json."""
    out_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()

    meta = plan.get("metadata", {})
    part = plan.get("part_info", {})
    stock = part.get("stock", {})
    ops = plan.get("operations", [])
    totals = plan.get("totals", {})

    # Sheet 1: Tong hop QTCN & Dinh muc Phoi
    ws1 = wb.active
    ws1.title = "Tong_hop_QTCN"
    ws1.append(["HẠNG MỤC", "GIÁ TRỊ", "MỨC BẰNG CHỨNG / GHI CHÚ"])
    _style_header(ws1, 1, 3)
    mat = part.get("material", {})
    summary_rows = [
        ("Tên chi tiết / cụm", part.get("name", ""), "known"),
        ("Ký hiệu chi tiết", part.get("code", ""), "known"),
        ("Ký hiệu QTCN", meta.get("ky_hieu_qtcn", ""), "known"),
        ("Ký hiệu sản phẩm", meta.get("ky_hieu_sp", ""), "known"),
        ("Họ chi tiết (GT)", part.get("part_family", ""), "inferred"),
        ("Vật liệu", mat.get("name", ""), mat.get("evidence_level", "known")),
        ("Bao hình 3D (mm)", " × ".join(f"{x:g}" for x in part.get("bbox_mm", [])), "known"),
        ("Kích thước phôi chuẩn", stock.get("dimensions_mm", ""), stock.get("evidence_level", "inferred")),
        ("Khối lượng tinh (kg)", part.get("mass_kg"), "known"),
        ("Khối lượng phôi (kg)", stock.get("gross_mass_kg"), stock.get("evidence_level", "inferred")),
        ("Hệ số sử dụng vật liệu Ksd", stock.get("utilization_ratio"), stock.get("evidence_level", "inferred")),
        ("Ghi chú lượng dư phôi", stock.get("allowance_note", ""), stock.get("evidence_level", "inferred")),
        ("Tổng số tờ hồ sơ QTCN", pagination.get("total_sheets"), f"PTT={pagination.get('ptt_pages')}, PNC/PLR={pagination.get('pnc_pages')}"),
        ("Tổng định mức thời gian (giờ/sp)", totals.get("total_hours_per_unit"), "inferred [KN]"),
        ("Trạng thái Cổng duyệt #1", plan.get("approval_gate_1", {}).get("status", "draft"), ""),
    ]
    for r in summary_rows:
        ws1.append(list(r))
    _style_data_rows(ws1, 2, 1 + len(summary_rows), 3)
    _autofit(ws1, max_width=55)

    # Sheet 2: Tien trinh & Dinh muc thoi gian
    ws2 = wb.create_sheet("Tien_trinh_Dinh_muc")
    headers2 = ["Số TT", "Tên nguyên công", "Loại phiếu", "Tờ số", "Thiết bị / Máy", "Ký hiệu máy", "Bậc thợ", "T_cb (ph)", "T_m (ph)", "T_phụ (ph)", "Định mức (giờ/sp)", "Nơi thực hiện", "Bằng chứng"]
    ws2.append(headers2)
    _style_header(ws2, 1, len(headers2))
    op_ref = pagination.get("op_sheet_ref", {})
    for op in ops:
        tn = op.get("time_norm", {})
        mach = op.get("machine", {})
        ws2.append([
            op["op_no"],
            op["name"],
            op.get("form_type", "PNC"),
            op_ref.get(op["op_no"], ""),
            mach.get("name", ""),
            mach.get("code", ""),
            op.get("worker_grade", "5/7"),
            tn.get("setup_min"),
            tn.get("machining_min"),
            tn.get("auxiliary_min"),
            tn.get("total_hours_per_unit"),
            op.get("workplace", ""),
            tn.get("evidence_level", "inferred"),
        ])
    ws2.append(["", "TỔNG CỘNG", "", f"{pagination.get('total_sheets', 0)} tờ", "", "", "", "", "", "", totals.get("total_hours_per_unit"), "", "[KN]"])
    _style_data_rows(ws2, 2, 2 + len(ops), len(headers2))
    _autofit(ws2)

    # Sheet 3: Che do cat chi tiet theo buoc
    ws3 = wb.create_sheet("Che_do_cat")
    headers3 = ["NC", "Tên nguyên công", "Bước", "Nội dung bước", "Vc (m/ph)", "n (vg/ph)", "S / Vf", "ap (mm)", "Số lát", "Tm (ph)", "Bằng chứng"]
    ws3.append(headers3)
    _style_header(ws3, 1, len(headers3))
    r3 = 1
    for op in ops:
        for st in op.get("steps", []):
            cp = st.get("cutting_params") or {}
            ws3.append([
                op["op_no"],
                op["name"],
                st["step_no"],
                st["description"],
                cp.get("vc_m_min"),
                cp.get("n_rpm"),
                cp.get("f_mm_rev_or_min"),
                cp.get("ap_mm"),
                cp.get("passes"),
                cp.get("tm_min"),
                cp.get("evidence_level", ""),
            ])
            r3 += 1
    if r3 > 1:
        _style_data_rows(ws3, 2, r3, len(headers3))
    _autofit(ws3, max_width=50)

    # Sheet 4: Vat tu & Trang bi cong nghe
    ws4 = wb.create_sheet("Vat_tu_Thiet_bi")
    headers4 = ["NC", "Phân loại", "Tên vật tư / thiết bị", "Ký hiệu", "Số lượng"]
    ws4.append(headers4)
    _style_header(ws4, 1, len(headers4))
    r4 = 1
    for op in ops:
        for m in op.get("materials_list", []):
            ws4.append([op["op_no"], "Nguyên, vật liệu", m.get("ten", ""), m.get("ky_hieu", ""), m.get("so_luong", "")])
            r4 += 1
        for eq in op.get("equipment_list", []):
            ws4.append([op["op_no"], "Thiết bị, TBCN", eq.get("ten", ""), eq.get("ky_hieu", ""), eq.get("so_luong", "")])
            r4 += 1
    if r4 > 1:
        _style_data_rows(ws4, 2, r4, len(headers4))
    _autofit(ws4)

    wb.save(str(out_xlsx))
    return out_xlsx


def export_gate1_markdown(plan: dict[str, Any], pagination: dict[str, Any], out_md: Path) -> Path:
    """Xuat bang duyet nhanh Markdown cho Cong duyet ky su #1 (Human-in-the-Loop)."""
    out_md.parent.mkdir(parents=True, exist_ok=True)
    part = plan.get("part_info", {})
    stock = part.get("stock", {})
    totals = plan.get("totals", {})
    op_ref = pagination.get("op_sheet_ref", {})

    lines = [
        f"# Cổng duyệt #1 — Phương án Công nghệ `{part.get('code', '')}` ({part.get('name', '')})",
        "",
        f"- **Họ chi tiết (GT):** `{part.get('part_family', '')}` | **Loại hồ sơ:** `{plan.get('document_type', '')}`",
        f"- **Vật liệu:** `{part.get('material', {}).get('name', '')}` (`{part.get('material', {}).get('evidence_level', 'known')}`)",
        f"- **Phôi đề xuất:** `{stock.get('dimensions_mm', '')}` — khối lượng phôi `{stock.get('gross_mass_kg')}` kg, Ksd=`{stock.get('utilization_ratio')}` (`{stock.get('evidence_level', 'inferred')}`)",
        f"- **Phân trang tự động:** Tổng **{pagination.get('total_sheets')} tờ** (PTT: {pagination.get('ptt_pages')} tờ, PNC/PLR: {pagination.get('pnc_pages')} tờ)",
        f"- **Tổng định mức thời gian `[KN]`:** **{totals.get('total_hours_per_unit')} giờ/sp**",
        "",
        "## Bảng Tiến trình Công nghệ đề xuất",
        "| STT | Nguyên công | Tờ số | Thiết bị / Máy | Bậc thợ | Định mức | Nguồn |",
        "|---:|---|---|---|---|---|---|",
    ]
    for op in plan.get("operations", []):
        tn = op.get("time_norm", {})
        mach = op.get("machine", {})
        ev = "`[KN]`" if tn.get("evidence_level") == "inferred" else "`known`"
        lines.append(
            f"| {op['op_no']} | {op['name']} | {op_ref.get(op['op_no'], '')} | {mach.get('name', '')} {mach.get('code', '')} | "
            f"{op.get('worker_grade', '5/7')} | {tn.get('display_text', '')} | {ev} |"
        )
    lines += [
        "",
        "> **Yêu cầu Cổng duyệt #1:** Kỹ sư xác nhận kích thước phôi, trình tự nguyên công, máy móc và các trị số gắn `[KN]` trước khi chuyển sang sinh DWG hàng loạt.",
    ]
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_md
