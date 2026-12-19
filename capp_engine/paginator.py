# -*- coding: utf-8 -*-
"""Khoang trong #2: Bo tu dong ngat trang bang (Multi-page Pagination) cho ho so QTCN.

Tu dong chia:
- PTT: toi da 23 dong/to (theo dung khung_qtcn.json -> forms.PTT.max_rows_per_page),
  ke thua tieu de 8 cot + Header/Footer.
- PNC / PLR: toi da 8 dong materials_list / 8 dong equipment_list / toi da 6 dong buoc
  cong viec moi to; khi vuot se tach sang to noi tiep "(Tiếp theo)".
- Dong bo 100% cot "Tờ số" trong bang PTT va cap "Tờ số / Số tờ" tren tat ca cac to
  (BIA + QDC + PTT* + PNC/PLR*).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
KHUNG_JSON = ROOT / "templates_cad" / "dwt_generated" / "khung_qtcn.json"


def _load_limits() -> dict[str, int]:
    if KHUNG_JSON.is_file():
        cfg = json.loads(KHUNG_JSON.read_text(encoding="utf-8"))
        ptt_max = int(cfg["forms"]["PTT"].get("max_rows_per_page", 23))
        pnc_res_max = int(cfg["forms"]["PNC"]["right_panel"]["resources_table"].get("max_rows_per_page", 8))
    else:
        ptt_max, pnc_res_max = 23, 8
    return {
        "ptt_rows": ptt_max,
        "pnc_resource_rows": pnc_res_max,
        "pnc_step_lines": 8,
    }


def _chunk(seq: list[Any], size: int) -> list[list[Any]]:
    if not seq:
        return [[]]
    return [seq[i : i + size] for i in range(0, len(seq), size)]


def _estimate_step_lines(steps: list[dict[str, Any]], chars_per_line: int = 72) -> list[int]:
    lines = []
    for st in steps:
        desc = str(st.get("description", ""))
        lines.append(max(1, math.ceil((len(desc) + 12) / chars_per_line)))
    return lines


def _split_steps_by_lines(steps: list[dict[str, Any]], max_lines: int) -> list[list[dict[str, Any]]]:
    if not steps:
        return [[]]
    est = _estimate_step_lines(steps)
    chunks: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    cur_lines = 0
    for st, n_ln in zip(steps, est):
        if cur and cur_lines + n_ln > max_lines:
            chunks.append(cur)
            cur = [st]
            cur_lines = n_ln
        else:
            cur.append(st)
            cur_lines += n_ln
    if cur:
        chunks.append(cur)
    return chunks


def paginate_qtcn_plan(plan: dict[str, Any], limits: dict[str, int] | None = None) -> dict[str, Any]:
    """Phan trang toan bo qtcn_plan/1.0 thanh danh sach to co dinh (sheets[]),
    cap nhat dong bo So to / To so va tra ve goi du lieu san sang bien dich CAD.
    """
    lim = limits or _load_limits()
    meta = plan.get("metadata", {})
    part = plan.get("part_info", {})
    ops = plan.get("operations", [])
    doc_type = plan.get("document_type", "manufacture_part")

    include_cover = bool(meta.get("include_cover", True))
    include_bvcn = bool(meta.get("include_tech_drawing", True))
    include_qdc = bool(meta.get("include_general_rules", True))
    include_sdqt = bool(meta.get("include_process_diagram", True))

    # 1. Pre-split every operation into 1..k PNC/PLR pages so we know exact page numbers
    op_pages_spec: list[tuple[dict[str, Any], list[dict[str, Any]]]] = []
    for op in ops:
        ftype = op.get("form_type", "PLR" if doc_type == "assembly" else "PNC")
        if ftype == "PTT_ONLY":
            op_pages_spec.append((op, []))
            continue
        mat_chunks = _chunk(list(op.get("materials_list", [])), lim["pnc_resource_rows"])
        eq_chunks = _chunk(list(op.get("equipment_list", [])), lim["pnc_resource_rows"])
        step_chunks = _split_steps_by_lines(list(op.get("steps", [])), lim["pnc_step_lines"])
        n_pages = max(len(mat_chunks), len(eq_chunks), len(step_chunks), 1)
        pages = []
        for p_idx in range(n_pages):
            pages.append({
                "form_type": ftype,
                "op_no": op["op_no"],
                "sub_page": p_idx + 1,
                "sub_total": n_pages,
                "op": op,
                "steps": step_chunks[p_idx] if p_idx < len(step_chunks) else [],
                "materials": mat_chunks[p_idx] if p_idx < len(mat_chunks) else [],
                "equipment": eq_chunks[p_idx] if p_idx < len(eq_chunks) else [],
                "draw_sketch": p_idx == 0,
            })
        op_pages_spec.append((op, pages))

    # 2. Compute exact agency page numbering (Mau QTCN 1.dwg: BIA is sheet 0 and NOT counted in So to;
    #    BVCN = To so 01, QDC = 02, SDQT = 03, PTT = 04, NC1 = 05..N)
    n_ptt_pages = max(1, math.ceil(len(ops) / lim["ptt_rows"]))
    cover_page_no = 0 if include_cover else None
    cursor = 1
    bvcn_page_no = None
    if include_bvcn:
        bvcn_page_no = cursor
        cursor += 1
    qdc_page_no = None
    if include_qdc:
        qdc_page_no = cursor
        cursor += 1
    sdqt_page_no = None
    if include_sdqt:
        sdqt_page_no = cursor
        cursor += 1
    ptt_start_page = cursor
    cursor += n_ptt_pages

    # Map each operation to its starting & ending page number(s)
    op_sheet_ref: dict[int, str] = {}
    pnc_sheet_entries: list[dict[str, Any]] = []
    for op, pages in op_pages_spec:
        if not pages:
            op_sheet_ref[op["op_no"]] = "-"
            continue
        first_p = cursor
        last_p = cursor + len(pages) - 1
        op_sheet_ref[op["op_no"]] = f"{first_p:02d}" if first_p == last_p else f"{first_p:02d}-{last_p:02d}"
        for pg in pages:
            pg["sheet_no"] = cursor
            pnc_sheet_entries.append(pg)
            cursor += 1

    total_sheets = cursor - 1
    so_to_str = f"{total_sheets:02d}"

    # Common header metadata
    mat_obj = part.get("material", {})
    mat_name = mat_obj.get("name", "") if isinstance(mat_obj, dict) else str(mat_obj)
    common = {
        "don_vi": meta.get("don_vi", "Trung tâm Công nghệ"),
        "bo_phan": meta.get("bo_phan", "PCN"),
        "ten_chi_tiet": part.get("name", ""),
        "ky_hieu_chi_tiet": part.get("code", ""),
        "vat_lieu": mat_name,
        "ky_hieu_sp": meta.get("ky_hieu_sp") or part.get("parent_assembly_code", ""),
        "so_to": so_to_str,
        "nguoi_ky": meta.get("nguoi_ky", {}),
        "ngay_ky": meta.get("ngay_ky", ""),
    }

    sheets: list[dict[str, Any]] = []

    # BIA sheet (Trang Bia khong tinh vao So to, luon dung hau to thong nhat 'QT' theo Mau QTCN 1)
    if cover_page_no is not None:
        if doc_type == "assembly":
            title_main = "QUY TRÌNH CÔNG NGHỆ LẮP RÁP SẢN PHẨM"
            obj_prefix = "TÊN SẢN PHẨM: "
        elif doc_type == "manufacture_subassembly":
            title_main = "QUY TRÌNH CÔNG NGHỆ SẢN XUẤT CỤM CHI TIẾT"
            obj_prefix = "TÊN CỤM CHI TIẾT: "
        else:
            title_main = "QUY TRÌNH CÔNG NGHỆ SẢN XUẤT CHI TIẾT"
            obj_prefix = "TÊN CHI TIẾT: "
        raw_kh = str(meta.get("ky_hieu_qtcn") or f"{part.get('code', '')} QT").strip()
        if raw_kh.upper().endswith(" QTLR"):
            raw_kh = raw_kh[:-5] + " QT"
        bia_data = {
            "tieu_de_chinh": title_main,
            "ten_doi_tuong": f"{obj_prefix}{part.get('name', '').upper()}",
            "ky_hieu": raw_kh,
            "so_to": so_to_str,
            "nam": str(meta.get("nam", 2026)),
        }
        if meta.get("don_vi_line_1"):
            bia_data["don_vi_line_1"] = str(meta["don_vi_line_1"])
        if meta.get("don_vi_line_2"):
            bia_data["don_vi_line_2"] = str(meta["don_vi_line_2"])
        sheets.append({
            "sheet_no": cover_page_no,
            "so_to": total_sheets,
            "form_type": "BIA",
            "data": bia_data,
        })

    # BVCN sheet (Ban ve Cong nghe — bat buoc ngay sau Trang Bia, To so: 01 theo 27/27 quyen Mau QTCN 1)
    if bvcn_page_no is not None:
        bom_items = list(part.get("bom_items") or [])
        if not bom_items and doc_type in ("assembly", "manufacture_subassembly"):
            for op in ops:
                if op.get("materials_list"):
                    bom_items = [
                        {
                            "pos": str(idx + 1),
                            "ten": str(m.get("ten", "")),
                            "ky_hieu": str(m.get("ky_hieu", "")),
                            "so_luong": str(m.get("so_luong", "")),
                        }
                        for idx, m in enumerate(op["materials_list"])
                    ]
                    break
        sheets.append({
            "sheet_no": bvcn_page_no,
            "so_to": total_sheets,
            "form_type": "BVCN",
            "data": {
                **common,
                "tieu_de": meta.get("bvcn_title") or "BẢN VẼ CÔNG NGHỆ\n(HOẶC BẢN VẼ TỔNG LẮP, BẢN VẼ SỬA CHỮA)",
                "to_so": f"{bvcn_page_no:02d}",
                "document_type": doc_type,
                "ten_label_prefix": "Tên cụm sản phẩm: " if doc_type == "assembly" else "Tên cụm, nhóm, chi tiết: ",
                "bvcn_entities": list(plan.get("_composed_bvcn_entities") or []),
                "bvcn_notes": list(meta.get("bvcn_notes") or part.get("general_notes") or []),
                "bom_items": bom_items,
            },
        })

    # QDC sheet (co ten chi tiet / cum chi tiet trong Dieu 1 theo ban goc)
    if qdc_page_no is not None:
        sheets.append({
            "sheet_no": qdc_page_no,
            "so_to": total_sheets,
            "form_type": "QDC",
            "data": {
                **common,
                "tieu_de": "QUY TRÌNH CÔNG NGHỆ",
                "to_so": f"{qdc_page_no:02d}",
                "document_type": doc_type,
            },
        })

    # SDQT sheet (So do qua trinh cong nghe - bat buoc truoc to PTT)
    if sdqt_page_no is not None:
        sheets.append({
            "sheet_no": sdqt_page_no,
            "so_to": total_sheets,
            "form_type": "SDQT",
            "data": {
                **common,
                "tieu_de": "SƠ ĐỒ QUÁ TRÌNH CÔNG NGHỆ",
                "to_so": f"{sdqt_page_no:02d}",
                "op_names": [str(op["name"]) for op in ops],
            },
        })

    # PTT sheets (auto-paginated every 23 rows; cot Dinh muc CHI GHI SO, khong ghi gio/sp)
    ptt_rows_all = []
    for op in ops:
        mach = op.get("machine", {})
        tn = op.get("time_norm", {})
        if tn.get("total_hours_per_unit") is not None:
            dm_num = f"{float(tn['total_hours_per_unit']):.2f}".replace(".", ",")
        else:
            dm_raw = str(tn.get("display_text", "")).strip()
            dm_num = dm_raw.split()[0] if dm_raw else ""
        ptt_rows_all.append({
            "stt": str(op["op_no"]),
            "ten_nguyen_cong": op["name"],
            "to_so": op_sheet_ref[op["op_no"]],
            "thiet_bi_ten": mach.get("name", ""),
            "thiet_bi_ky_hieu": mach.get("code", ""),
            "bac_tho": op.get("worker_grade", "5/7"),
            "dinh_muc": dm_num,
            "noi_thuc_hien": op.get("workplace", "PX Cơ khí"),
        })

    for p_idx, row_chunk in enumerate(_chunk(ptt_rows_all, lim["ptt_rows"])):
        sno = ptt_start_page + p_idx
        tieu_de = "TIẾN TRÌNH CÔNG NGHỆ" if n_ptt_pages == 1 else f"TIẾN TRÌNH CÔNG NGHỆ\n(Tờ {p_idx + 1}/{n_ptt_pages})"
        sheets.append({
            "sheet_no": sno,
            "so_to": total_sheets,
            "form_type": "PTT",
            "data": {
                **common,
                "tieu_de": tieu_de,
                "to_so": f"{sno:02d}",
                "rows": row_chunk,
            },
        })

    # PNC / PLR sheets
    for entry in pnc_sheet_entries:
        op = entry["op"]
        sno = entry["sheet_no"]
        suffix = f" (Tiếp theo {entry['sub_page']}/{entry['sub_total']})" if entry["sub_total"] > 1 else ""
        tieu_de = f"NGUYÊN CÔNG {op['op_no']}{suffix}:\n{op['name'].upper()}"
        tn = op.get("time_norm", {})
        dm_raw = tn.get("display_text") or (f"{tn['total_hours_per_unit']:.2f} giờ/sp".replace(".", ",") if tn.get("total_hours_per_unit") is not None else "")
        dm = dm_raw.replace("giờ/cụm", "giờ/sp")

        formatted_steps = []
        n_st = len(entry["steps"])
        for s_idx, st in enumerate(entry["steps"]):
            desc_clean = str(st["description"]).strip().rstrip(".;")
            cp = st.get("cutting_params") or {}
            cp_suffix = ""
            if cp.get("n_rpm") and cp.get("f_mm_rev_or_min"):
                ap_txt = f", t={cp['ap_mm']} mm" if cp.get("ap_mm") else ""
                cp_suffix = f" (n={int(round(cp['n_rpm']))} vg/ph, S={cp['f_mm_rev_or_min']}{ap_txt})"
            end_punct = "." if s_idx == n_st - 1 else ";"
            formatted_steps.append(f"Bước {st['step_no']}: {desc_clean}{cp_suffix}{end_punct}")

        raw_scrap = str(op.get("scrap_rate_limit", "") or "").strip()
        scrap_val = "" if raw_scrap in ("", "0%") else raw_scrap

        sheets.append({
            "sheet_no": sno,
            "so_to": total_sheets,
            "form_type": entry["form_type"],
            "op_no": op["op_no"],
            "draw_sketch": entry["draw_sketch"],
            "data": {
                **common,
                "tieu_de": tieu_de,
                "to_so": f"{sno:02d}",
                "bac_tho": op.get("worker_grade", "5/7"),
                "dinh_muc": dm,
                "ty_le_hong": scrap_val,
                "cn_kiem": op.get("cn_inspection", "100%"),
                "kcs_kiem": op.get("kcs_inspection", "100%"),
                "steps": formatted_steps,
                "tech_requirements": op.get("tech_requirements"),
                "safety_requirements": op.get("safety_requirements") or None,
                "materials": entry["materials"],
                "equipment": entry["equipment"],
                "sketch_entities": op.get("_composed_sketch_entities", []) if entry["draw_sketch"] else [],
                "sketch_inserts": op.get("_composed_sketch_inserts", []) if entry["draw_sketch"] else [],
            },
        })

    return {
        "total_sheets": total_sheets,
        "physical_pages": len(sheets),
        "ptt_pages": n_ptt_pages,
        "pnc_pages": len(pnc_sheet_entries),
        "op_sheet_ref": op_sheet_ref,
        "sheets": sheets,
    }
