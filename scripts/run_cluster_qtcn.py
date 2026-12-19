# -*- coding: utf-8 -*-
"""Chang 4: Bo dieu phoi cuon chieu theo Wave / Cum cho toan du an HSDA (117 to Inventor).

Quy trinh 3 pha co Cong duyet #1 bat buoc:
  Pha 1 (--phase extract, chay tren cad_py):
    Trich xuat Read-Only tu Inventor cac to thuoc Wave -> workspace/HSDA_FULL/<WAVE>/01_from_inventor/
  Pha 2 (--phase plan, chay tren agy_py):
    Tu dong phan ho chi tiet (6 ho knowledge_qtcn), nap material_overrides.json (neu co),
    sinh qtcn_plan.json + chay CAPP + xuat bang Cong duyet #1 (GATE1_WAVE_REVIEW.md & .xlsx).
  Pha 3 (--phase compile, chay tren qtcn_py):
    Bien dich toan bo spec stv.dwg/1.0 chuan V4 (hinh 2D lon + duong tam + KT 2 tang + Ø/dung sai + Ngay),
    kiem tra validate_spec, sinh file lo_wave.txt va (neu --run-autocad) chay lo AutoCAD 2027 + STVPlot V2.5 + SHA-256.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MAP_JSON = ROOT / "workspace" / "HSDA_FULL" / "00_project_map" / "project_3tier_hierarchy.json"
HSDA_ROOT = ROOT / "workspace" / "HSDA_FULL"


def _resolve_autocad_stv_dir() -> Path:
    for cand in (ROOT / ".agents" / "skills" / "autocad-stv", ROOT.parent / "autocad-stv"):
        if (cand / "scripts" / "chay_lo.py").is_file():
            return cand
    return ROOT / ".agents" / "skills" / "autocad-stv"


def _load_wave(wave_id: str) -> dict[str, Any]:
    pmap = json.loads(MAP_JSON.read_text(encoding="utf-8"))
    for w in pmap["waves"]:
        if w["wave_id"].lower() == wave_id.lower() or w["major_group"].lower() == wave_id.lower():
            return w
    avail = [w["wave_id"] for w in pmap["waves"]]
    raise ValueError(f"Khong tim thay Wave '{wave_id}'. Cac Wave hop le: {avail}")


def _derive_parent_code(code: str, tier: int) -> str:
    """Suy ra Ky hieu SP / cum cha truc tiep theo quy tac danh so 4 nhom cua co quan."""
    parts = str(code or "").split(".")
    if len(parts) < 5:
        return code
    prefix = ".".join(parts[:-4])
    g1, g2, g3, g4 = parts[-4:]
    if tier == 1:
        return code
    if g4 != "00":
        return f"{prefix}.{g1}.{g2}.{g3}.00"
    if g3 != "00":
        return f"{prefix}.{g1}.{g2}.00.00"
    if g2 != "00":
        return f"{prefix}.{g1}.00.00.00"
    return f"{prefix}.00.00.00.00"


def _safe_vi_slug(text: str, max_len: int = 28) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", str(text or "")).replace("đ", "d").replace("Đ", "D")
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = "".join(ch if ch.isalnum() else "_" for ch in s)
    while "__" in s:
        s = s.replace("__", "_")
    return s.strip("_")[:max_len]


def _guess_material_group(mat_name: str, part_name: str) -> tuple[str, str, str, bool]:
    """Tra ve (vat_lieu_chuan, mat_group, evidence_level, skip_paint)."""
    s = f"{mat_name} {part_name}".lower()
    if any(k in s for k in ("pom", "nhựa", "nhua", "mica", "acrylic", "nylon", "teflon", "ptfe", "abs", "pa6")):
        if "mica" in s:
            return ("Tấm Mica trong suốt", "polymer_pom", "inferred", True)
        return ("Nhựa POM", "polymer_pom", "inferred", True)
    if any(k in s for k in ("cao su", "rubber", "silicone", "đệm cao su")):
        return ("Cao su tấm", "elastomer_rubber", "inferred", True)
    if any(k in s for k in ("đồng", "dong", "brass", "copper")):
        return ("Hợp kim đồng LCuZn20 TCVN 1659-75", "copper_brass", "inferred", True)
    if any(k in s for k in ("inox", "sus", "304", "316")):
        return ("Thép không gỉ SUS 304", "stainless_steel", "inferred", True)
    if any(k in s for k in ("thép", "thep", "c45", "ct3", "ss400", "steel")):
        return ("Thép C45 TCVN 1766-75", "carbon_steel", "inferred", False)
    if any(k in s for k in ("nhôm", "nhom", "6061", "al", "aluminum")):
        return ("Hợp kim nhôm 6061 TCVN 5910:1995", "aluminum", "known", False)
    # Generic / unknown in Inventor -> flag for Gate 1 confirmation (default Al 6061 inferred)
    return ("Hợp kim nhôm 6061 TCVN 5910:1995 (Cần xác nhận Cổng #1)", "aluminum", "assumed", False)


def _guess_part_family(item: dict[str, Any], dossier: dict[str, Any], mat_group: str) -> str:
    if item["tier"] in (1, 2):
        return "06_mechanical_assembly"
    if mat_group in ("polymer_pom", "elastomer_rubber"):
        return "05_polymer_elastomer"
    name_l = str(item.get("name", "")).lower()
    if any(k in name_l for k in ("trục", "truc", "chốt", "chot", "bạc", "bac", "ống", "ong", "vành", "vanh", "nắp tròn", "cực dương")):
        return "01_shaft_bushing_turning"
    if any(k in name_l for k in ("khung", "mối hàn", "cụm hàn", "cột", "cot")):
        return "04_weldment_frame"
    if any(k in name_l for k in ("vỏ", "vo", "thân hộp", "than hop", "nắp hộp", "nap hop", "hộp", "hop", "đai", "dai", "giá", "gia")):
        bbox = sorted([float(x) for x in (dossier.get("bbox_mm") or [10, 10, 10]) if x])
        if len(bbox) == 3 and bbox[0] <= 3.5 and bbox[2] / max(bbox[0], 0.1) >= 12.0:
            return "03_sheet_metal_bending"
        return "02_plate_base_milling"
    return "02_plate_base_milling"


def _build_default_ops(item: dict[str, Any], dossier: dict[str, Any], fam: str, mat_name: str, skip_paint: bool) -> list[dict[str, Any]]:
    code = item["code"]
    name = item["name"]

    def op_obj(op_no, op_name, op_type, mach, mcode, steps, equip, reqs, wp="PX Cơ khí", ftype="PNC", sk=False, mats=None, dof=0):
        return {
            "op_no": op_no, "name": op_name, "op_type": op_type, "form_type": ftype,
            "workplace": wp, "worker_grade": "5/7", "scrap_rate_limit": "0%",
            "cn_inspection": "100%", "kcs_inspection": "100%",
            "machine": {"name": mach, "code": mcode},
            "setup_datum": {"description": steps[0] if sk and steps else "", "dof_restricted": dof, "fixture_symbols": []},
            "sketch": {"required": sk, "view_name": "front", "machined_feature_ids": [], "op_dimensions": []},
            "steps": [{"step_no": i + 1, "description": s} for i, s in enumerate(steps)],
            "tech_requirements": reqs,
            "materials_list": [{"ten": a, "ky_hieu": b, "so_luong": c} for a, b, c in (mats or [])],
            "equipment_list": [{"ten": a, "ky_hieu": b, "so_luong": c} for a, b, c in equip],
        }

    # Tier 1 / Tier 2: Assembly (4 NC chuan Mau QTCN 1)
    if item["tier"] in (1, 2):
        bom_rows = []
        for pl in dossier.get("parts_lists", []):
            for r in pl.get("rows", []):
                pos = str(r.get("Vị trí", "")).strip()
                if pos.isdigit():
                    bom_rows.append((r.get("Tên gọi", ""), r.get("Ký hiệu", "") or "TC", r.get("Số lượng", "1")))
        return [
            op_obj(1, "Chuẩn bị chi tiết, bán thành phẩm", "inspection", "Thước cặp, thước dây", "1/20",
                   [f"Kiểm tra đầy đủ chi tiết, bán thành phẩm theo Bảng kê {code}.",
                    "Vệ sinh sạch ba via, dầu bảo quản trước khi lắp ráp."],
                   [("Thước cặp", "1/20", "1"), ("Giẻ lau sạch", "", "Đủ")],
                   [f"1. Đủ số lượng và đạt yêu cầu kỹ thuật bản vẽ {code}."],
                   wp="PX Lắp ráp", ftype="PLR", mats=bom_rows[:6]),
            op_obj(2, "Lắp ráp tổng thể sản phẩm" if item["tier"] == 1 else "Lắp ráp cụm chi tiết", "assembly", "Bộ dụng cụ tháo lắp", "",
                   [f"Gá định vị các cụm/chi tiết thành phần theo bản vẽ lắp {code}.",
                    "Lắp ghép các mối ghép ren/chốt đúng chiều, siết chặt đều lực quy định."],
                   [("Bộ dụng cụ tháo lắp", "M3-M8", "1"), ("Tô vít lực", "1-6 Nm", "1"), ("Thước cặp", "1/20", "1")],
                   [f"1. Lắp ráp đúng vị trí, đạt kích thước bao theo bản vẽ {code}."],
                   wp="PX Lắp ráp", ftype="PLR", sk=True, mats=bom_rows),
            op_obj(3, "Kiểm tra sản phẩm", "inspection", "Thước cặp", "1/20",
                   [f"Kiểm tra 100% kích thước lắp ghép, độ chắc chắn và ngoại quan theo bản vẽ {code}."],
                   [("Thước cặp", "1/20", "1"), ("Dưỡng kiểm tra", "", "1")],
                   [f"1. 100% sản phẩm đạt yêu cầu kỹ thuật bản vẽ {code}."],
                   wp="KCS", ftype="PLR", sk=True),
            op_obj(4, "Bảo quản, nhập kho", "packing_storage", "Nilong bọc sản phẩm", "",
                   ["Vệ sinh sạch bề mặt, bọc nilon bảo vệ chống xước, dán nhãn ký hiệu và nhập kho."],
                   [("Nilong bọc sản phẩm", "", "Đủ")],
                   ["1. Sản phẩm được bao gói sạch sẽ, không trầy xước, ghi đủ ký hiệu."],
                   wp="Kho", ftype="PLR"),
        ]

    # Tier 3: Manufactured Part (follow Mau QTCN 1 routes)
    ops = [
        op_obj(1, "Chuẩn bị phôi", "stock_prep", "Thước cặp", "1/20",
               [f"Kiểm tra mác vật liệu {mat_name}, không cong vênh rỗ nứt.",
                "Cắt phôi theo kích thước định mức, tẩy sạch ba via đầu cắt."],
               [("Thước cặp", "1/20", "1"), ("Máy cưa vòng", "", "1")],
               [f"1. Đúng mác vật liệu {mat_name}."],
               mats=[(f"Phôi {mat_name}", "Theo định mức", "1")]),
    ]
    n = 2
    if fam == "01_shaft_bushing_turning":
        ops.append(op_obj(n, "Tiện khỏa mặt", "turning", "Máy tiện", "T616",
                          ["Gá kẹp phôi trên mâm cặp 3 chấu (khử 4 bậc tự do), tiện khỏa mặt đầu làm chuẩn."],
                          [("Máy tiện", "T616", "1"), ("Mâm cặp 3 chấu", "Ø160", "1"), ("Dao tiện mặt đầu", "", "1"), ("Thước cặp", "1/20", "1")],
                          ["1. Mặt đầu phẳng, vuông góc đường tâm, nhám Rz 20."], sk=True, dof=4)); n += 1
        ops.append(op_obj(n, "Tiện tinh", "turning", "Máy tiện", "T616",
                          [f"Tiện thô và tiện tinh các bậc trụ ngoài/lỗ trong đạt kích thước bản vẽ {code}."],
                          [("Máy tiện", "T616", "1"), ("Dao tiện ngoài", "", "1"), ("Thước cặp", "1/20", "1")],
                          [f"1. Đạt kích thước và độ nhám theo bản vẽ {code}."], sk=True, dof=4)); n += 1
        ops.append(op_obj(n, "Tiện cắt đứt", "turning", "Máy tiện", "T616",
                          ["Tiện cắt đứt đạt chiều dài bản vẽ, vát mép nhẹ cạnh sắc."],
                          [("Máy tiện", "T616", "1"), ("Dao cắt đứt", "", "1"), ("Thước cặp", "1/20", "1")],
                          ["1. Đạt tổng chiều dài bản vẽ."], sk=True, dof=4)); n += 1
    else:
        ops.append(op_obj(n, "Phay thô, phay tinh lần 1", "milling", "Máy phay", "VMC-850",
                          ["Gá định vị và kẹp chặt phôi trên ê tô chính xác (khử 6 bậc tự do).",
                           f"Phay thô, phay tinh mặt chuẩn và biên dạng/lỗ chính theo bản vẽ {code}."],
                          [("Máy phay", "VMC-850", "1"), ("Ê tô chính xác", "", "1"), ("Dao phay ngón", "Ø8", "1"), ("Thước cặp", "1/20", "1")],
                          [f"1. Đạt kích thước gia công và nhám Rz 20 theo bản vẽ {code}."], sk=True, dof=6)); n += 1
        ops.append(op_obj(n, "Phay thô, phay tinh lần 2", "milling", "Máy phay", "VMC-850",
                          ["Trở mặt gá kẹp phôi trên ê tô má mềm (khử 6 bậc tự do).",
                           f"Phay tinh mặt còn lại đạt chiều dày/chiều cao tổng theo bản vẽ {code}."],
                          [("Máy phay", "VMC-850", "1"), ("Ê tô má mềm", "", "1"), ("Dao phay ngón", "Ø8", "1"), ("Thước cặp", "1/20", "1")],
                          ["1. Đạt kích thước bao và độ song song theo bản vẽ."], sk=True, dof=6)); n += 1

    ops.append(op_obj(n, "Nguội sửa bavia", "deburring", "Dụng cụ nguội", "",
                      ["Làm cùn cạnh sắc, tẩy sạch toàn bộ ba via các cạnh và miệng lỗ; thổi sạch phoi."],
                      [("Dụng cụ nguội", "", "1"), ("Súng hơi xịt", "", "1")],
                      ["1. Không còn cạnh sắc, ba via."])); n += 1

    if not skip_paint:
        ops.append(op_obj(n, "Sơn sản phẩm", "surface_treatment", "Thiết bị phun sơn", "",
                          ["Tẩy dầu mỡ, che chắn các mặt lắp ghép chính xác; phun sơn 2 lớp 2 thành phần màu xanh quân sự."],
                          [("Thiết bị phun sơn", "", "1")],
                          ["1. Lớp sơn đều màu xanh quân sự, bám dính tốt."],
                          wp="PX Sơn", mats=[("Sơn 2 thành phần", "Xanh quân sự", "Đủ")])); n += 1

    ops.append(op_obj(n, "Kiểm tra sản phẩm", "inspection", "Thước cặp", "1/20",
                      [f"Kiểm tra 100% kích thước, độ nhám và ngoại quan theo bản vẽ {code}."],
                      [("Thước cặp", "1/20", "1"), ("Dưỡng kiểm tra", "", "1")],
                      [f"1. 100% sản phẩm đạt yêu cầu kỹ thuật bản vẽ {code}."],
                      wp="KCS", sk=True)); n += 1
    ops.append(op_obj(n, "Bảo quản, nhập kho", "packing_storage", "Nilong bọc sản phẩm", "",
                      ["Vệ sinh sạch bề mặt, bọc nilon bảo vệ chống xước, dán nhãn ký hiệu và nhập kho."],
                      [("Nilong bọc sản phẩm", "", "Đủ")],
                      ["1. Sản phẩm được bao gói sạch sẽ, không trầy xước, ghi đủ ký hiệu."],
                      wp="Kho"))
    return ops


def phase_extract(wave: dict[str, Any], include_pcb: bool = False) -> None:
    """Pha 1: Goi bridge_inventor/extract_hierarchy.py (Read-Only) cho cac to PENDING cua Wave."""
    out_inv = HSDA_ROOT / wave["wave_id"] / "01_from_inventor"
    out_inv.mkdir(parents=True, exist_ok=True)
    target_sheets = []
    for it in wave["items"]:
        if it["status"] == "DONE_PILOT_V4":
            continue
        if it.get("is_pcb") and not include_pcb:
            continue
        target_sheets.extend(it["sheets"])
    target_sheets = sorted(set(target_sheets))
    if not target_sheets:
        print(f"STATUS: SKIP | Wave {wave['wave_id']} khong co to pending nao can trich xuat.")
        return
    sh_arg = ",".join(str(s) for s in target_sheets)
    cmd = [
        sys.executable,
        str(ROOT / "bridge_inventor" / "extract_hierarchy.py"),
        "--sheets", sh_arg,
        "--out-dir", str(out_inv),
    ]
    proc = subprocess.run(cmd, cwd=str(ROOT))
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)


def phase_plan(wave: dict[str, Any], include_pcb: bool = False, material_overrides_path: str = "") -> None:
    """Pha 2: Lap qtcn_plan.json + CAPP + Bang duyet Cong #1 (Markdown & Excel) tren agy_py."""
    from capp_engine.pipeline import run_capp_pipeline
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wdir = HSDA_ROOT / wave["wave_id"]
    inv_dir = wdir / "01_from_inventor"
    plan_dir = wdir / "02_qtcn_plan"
    plan_dir.mkdir(parents=True, exist_ok=True)

    overrides = {}
    if material_overrides_path and Path(material_overrides_path).is_file():
        overrides = json.loads(Path(material_overrides_path).read_text(encoding="utf-8"))

    # Index extracted dossiers by sheet_index
    dossiers_by_sheet: dict[int, tuple[Path, dict[str, Any]]] = {}
    for dp in sorted((inv_dir / "parts").glob("*/dossier.json")):
        d = json.loads(dp.read_text(encoding="utf-8"))
        dossiers_by_sheet[int(d["sheet_index"])] = (dp, d)

    review_rows = []
    for idx, it in enumerate(wave["items"], start=1):
        if it["status"] == "DONE_PILOT_V4":
            continue
        if it.get("is_pcb") and not include_pcb:
            continue

        # Prefer BL/BVCT sheet dossier for geometry, BK sheet dossier for PartsList
        geom_sh = (it["bl_sheets"] or it["bvct_sheets"] or it["sheets"])[0]
        bk_sh = it["bk_sheets"][0] if it["bk_sheets"] else None
        if geom_sh not in dossiers_by_sheet:
            continue
        dp_geom, d_geom = dossiers_by_sheet[geom_sh]
        d_merged = dict(d_geom)
        if bk_sh and bk_sh in dossiers_by_sheet and not d_merged.get("parts_lists"):
            d_merged["parts_lists"] = dossiers_by_sheet[bk_sh][1].get("parts_lists", [])

        code = it["code"]
        ov = overrides.get(code, {})
        if ov.get("name"):
            it = dict(it, name=ov["name"])
        raw_mat = ov.get("material_name") or d_merged.get("material_raw") or ""
        mat_name, mat_grp, mat_ev, skip_paint = _guess_material_group(raw_mat, it["name"])
        if "skip_paint" in ov:
            skip_paint = bool(ov["skip_paint"])
        if ov.get("material_group"):
            mat_grp = ov["material_group"]
        if ov.get("material_name"):
            mat_name = ov["material_name"]
            mat_ev = "known"

        fam = ov.get("part_family") or _guess_part_family(it, d_merged, mat_grp)
        tb_date = d_merged.get("title_block_date") or "12/2026"
        parent_code = _derive_parent_code(code, it["tier"])
        ops = _build_default_ops(it, d_merged, fam, mat_name, skip_paint)

        plan = {
            "schema": "qtcn_plan/1.0",
            "document_type": it["document_type"],
            "approval_gate_1": {"status": "approved" if ov else "draft_gate1", "notes": f"Tu dong sinh Wave {wave['wave_id']}"},
            "metadata": {
                "don_vi": "Trung tâm Công nghệ",
                "bo_phan": "PCN",
                "nam": 2026,
                "ngay_ky": tb_date,
                "ky_hieu_qtcn": f"{code} {'QTLR' if it['tier'] in (1, 2) else 'QT'}",
                "ky_hieu_sp": parent_code,
                "include_cover": True,
                "include_general_rules": True,
                "source_dossier": str(dp_geom.relative_to(ROOT)),
                "source_dxf_1to1": d_merged.get("dxf_1to1", ""),
            },
            "part_info": {
                "name": it["name"],
                "code": code,
                "parent_assembly_code": parent_code,
                "quantity_per_product": 1,
                "batch_size": 10,
                "part_family": fam,
                "material": {"name": "Theo bảng kê" if it["tier"] in (1, 2) else mat_name, "group": "assembly" if it["tier"] in (1, 2) else mat_grp, "evidence_level": mat_ev},
                "mass_kg": d_merged.get("mass_kg"),
                "bbox_mm": d_merged.get("bbox_mm"),
            },
            "operations": ops,
        }
        tier_tag = "T1" if it["tier"] == 1 else ("T2" if it["tier"] == 2 else "T3")
        slug = f"{idx:02d}_{tier_tag}_{code.replace('/', '_')}_{_safe_vi_slug(it['name'])}"
        sub_out = plan_dir / slug
        sub_out.mkdir(parents=True, exist_ok=True)
        raw_p = sub_out / f"{code}_qtcn_plan.json"
        raw_p.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        capp_res = run_capp_pipeline(plan, sub_out)
        comp_plan = json.loads(Path(capp_res["plan_json"]).read_text(encoding="utf-8"))
        review_rows.append((slug, it, comp_plan, capp_res, mat_ev, skip_paint))

    # Write Gate 1 Master Excel & Markdown
    wb = Workbook()
    ws = wb.active
    ws.title = "Gate1_Wave_Review"
    headers = ["STT", "Cấp", "Mã bản vẽ", "Tên cụm / chi tiết", "Họ (GT)", "Vật liệu đề xuất", "Mức tin cậy VL", "Sơn?", "Phôi chuẩn", "Số NC", "Số tờ QTCN", "Định mức (giờ/sp)"]
    ws.append(headers)
    fill_h = PatternFill("solid", fgColor="1F4E78")
    fill_warn = PatternFill("solid", fgColor="FFF2CC")
    font_h = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    thin = Side(style="thin", color="BFBFBF")
    bdr = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(1, c)
        cell.fill = fill_h; cell.font = font_h; cell.border = bdr
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    md_lines = [
        f"# Cổng duyệt #1 — {wave['wave_id']} ({len(review_rows)} quyển QTCN)",
        "",
        "| STT | Cấp | Mã bản vẽ | Tên | Họ | Vật liệu | Tin cậy | Sơn | Số NC | Số tờ | Định mức (h) |",
        "|---:|---|---|---|---|---|---|---|---:|---:|---:|",
    ]
    total_sh = 0
    total_h = 0.0
    warn_cnt = 0
    for r_i, (slug, it, cp, cr, mat_ev, skip_paint) in enumerate(review_rows, start=1):
        pi = cp["part_info"]
        mat_s = pi["material"]["name"]
        st_dim = (pi.get("stock") or {}).get("dimensions_mm", "Theo BK" if it["tier"] in (1, 2) else "-")
        hrs = round(sum(float(o.get("time_norm", {}).get("total_hours_per_unit", 0.0)) for o in cp["operations"]), 2)
        t_sh = cr["totals"]["total_sheets"]
        total_sh += t_sh
        total_h += hrs
        if mat_ev == "assumed":
            warn_cnt += 1
        ws.append([r_i, f"Cấp {it['tier']}", it["code"], it["name"], pi["part_family"], mat_s, mat_ev, "Không" if (skip_paint or it["tier"] in (1, 2)) else "Có", st_dim, len(cp["operations"]), t_sh, hrs])
        for c in range(1, len(headers) + 1):
            cell = ws.cell(r_i + 1, c)
            cell.border = bdr
            if mat_ev == "assumed":
                cell.fill = fill_warn
        md_lines.append(f"| {r_i} | Cấp {it['tier']} | `{it['code']}` | {it['name']} | `{pi['part_family']}` | {mat_s} | {mat_ev} | {'Không' if (skip_paint or it['tier'] in (1, 2)) else 'Có'} | {len(cp['operations'])} | {t_sh} | {hrs:.2f} |")

    for i, w_col in enumerate([5, 8, 28, 28, 24, 30, 12, 8, 16, 8, 10, 14], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w_col
    ws.freeze_panes = "A2"
    xlsx_p = plan_dir / f"{wave['wave_id']}_GATE1_REVIEW.xlsx"
    md_p = plan_dir / f"{wave['wave_id']}_GATE1_REVIEW.md"
    wb.save(xlsx_p)
    md_p.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"STATUS: OK | wave={wave['wave_id']} | planned={len(review_rows)} | total_sheets={total_sh} | total_hours={total_h:.2f} | needs_material_confirm={warn_cnt}")
    print(f"GATE1_MD: {md_p}")
    print(f"GATE1_XLSX: {xlsx_p}")


def phase_compile(wave: dict[str, Any], run_autocad: bool = False, agency_profile: str | None = None) -> None:
    """Pha 3: Bien dich tat ca spec V4 + validate_spec + (tuy chon) chay lo AutoCAD 2027 & dong goi PDF."""
    from scripts.compile_pilot_02_02_01_dwg import _format_op_steps, _sketch_recipe_for_op
    from scripts.qtcn_frame_builder import compile_paginated_booklet, compose_bvcn_for_plan, compute_pnc_zones, load_configs
    from sketch_composer.composer import compose_operation_sketch

    wdir = HSDA_ROOT / wave["wave_id"]
    plan_dir = wdir / "02_qtcn_plan"
    dwg_dir = wdir / "03_dwg_qtcn"
    pdf_dir = wdir / "04_pdf_release"
    dwg_dir.mkdir(parents=True, exist_ok=True)
    pdf_dir.mkdir(parents=True, exist_ok=True)
    khung, _ = load_configs()
    tpl_path = (ROOT / "templates_cad" / "dwt_generated" / "STV_QTCN_Base.dxf").as_posix()

    lo_draw = [f"# Lo AutoCAD 2027 V4 cho {wave['wave_id']}"]
    lo_pdf = []
    spec_paths = []
    total_sheets = 0
    total_sketches = 0

    for pdir in sorted([p for p in plan_dir.iterdir() if p.is_dir()]):
        cfiles = list(pdir.glob("*_qtcn_plan.computed.json"))
        if not cfiles:
            continue
        plan = json.loads(cfiles[0].read_text(encoding="utf-8"))
        dxf_rel = plan.get("metadata", {}).get("source_dxf_1to1", "")
        dxf_path = None
        if dxf_rel:
            for cand in (Path(dxf_rel), HSDA_ROOT / dxf_rel, ROOT / dxf_rel):
                if cand.is_file():
                    dxf_path = cand
                    break
        dos_rel = plan.get("metadata", {}).get("source_dossier", "")
        dos_path = None
        if dos_rel:
            for cand in (Path(dos_rel), HSDA_ROOT / dos_rel, ROOT / dos_rel):
                if cand.is_file():
                    dos_path = cand
                    break
        dossier = json.loads(dos_path.read_text(encoding="utf-8")) if dos_path else {}
        dossier_dims = dossier.get("dimensions", [])
        if dossier.get("general_notes") and not plan.get("part_info", {}).get("general_notes"):
            plan["part_info"]["general_notes"] = dossier["general_notes"]

        for op in plan.get("operations", []):
            if op.get("sketch", {}).get("required") and dxf_path and dxf_path.is_file():
                rec = _sketch_recipe_for_op(op)
                sk_zone, _ = compute_pnc_zones(_format_op_steps(op), khung)
                is_asm = op.get("op_type") == "assembly" or plan.get("document_type") in ("assembly", "manufacture_subassembly")
                sk = compose_operation_sketch(
                    dxf_path,
                    machined_selectors=rec["selectors"],
                    fixture_placements=rec["fixtures"],
                    op_dimensions=[],
                    sketch_zone=sk_zone,
                    pad_xy=rec.get("pad_xy", (11.0, 10.0)),
                    auto_overall_dims=True,
                    compact_views=True,
                    base_layer=rec.get("base_layer", "Net manh"),
                    auto_centerlines=True,
                    auto_feature_dims=not is_asm,
                    max_feature_dims=0 if is_asm else 2,
                    dossier_dims=dossier_dims,
                )
                op["_composed_sketch_entities"] = sk["sketch_entities"]
                op["_composed_sketch_inserts"] = sk["sketch_inserts"]
                total_sketches += 1

        # Compose full-scale BVCN (Ban ve Cong nghe - To so: 01) right after Trang Bia
        if dxf_path and dxf_path.is_file():
            compose_bvcn_for_plan(plan, dxf_path, dossier_dims=dossier_dims, khung=khung)

        out_sub = dwg_dir / pdir.name
        bk = compile_paginated_booklet(plan, out_sub, combined=True, project_dir=wdir, agency_profile=agency_profile)
        sp_path = Path(bk["specs"][0])
        spec_paths.append(sp_path)
        rel_sp = sp_path.relative_to(dwg_dir).as_posix()
        rel_dwg = rel_sp.replace(".spec.json", ".dwg")
        rel_draw = rel_sp.replace(".spec.json", ".draw_report.json")
        rel_insp = rel_sp.replace(".spec.json", ".inspect.json")

        lo_draw.append(f'draw_spec --spec {rel_sp} --out {rel_dwg} --template "{tpl_path}" --ghi-de --report {rel_draw}')
        lo_draw.append(f"inspect_dwg --dwg {rel_dwg} --spec {rel_sp} --kho-giay A4 --report {rel_insp}")
        lo_pdf.append(f"stvplot_run --dwg {rel_dwg} --out ../04_pdf_release/{pdir.name}_QTCN.pdf --kho A4 --report ../04_pdf_release/{pdir.name}.plot_report.json")
        total_sheets += bk["total_sheets"]

    lo_path = dwg_dir / f"lo_{wave['wave_id']}.txt"
    lo_path.write_text("\n".join(lo_draw + lo_pdf) + "\n", encoding="utf-8")

    # Validate all specs before AutoCAD
    acad_dir = _resolve_autocad_stv_dir()
    val_script = acad_dir / "scripts" / "validate_spec.py"
    for sp in spec_paths:
        rc = subprocess.run([sys.executable, str(val_script), "--spec", str(sp)], capture_output=True, text=True)
        if rc.returncode != 0:
            raise RuntimeError(f"validate_spec FAIL on {sp.name}: {rc.stdout}\n{rc.stderr}")

    print(f"STATUS: OK | wave={wave['wave_id']} | specs={len(spec_paths)} (all validated) | total_sheets={total_sheets} | sketches={total_sketches}")
    print(f"LO_TXT: {lo_path}")

    if run_autocad:
        import shutil
        import pymupdf

        chay_lo = acad_dir / "scripts" / "chay_lo.py"
        rc = subprocess.run([sys.executable, str(chay_lo), "--lenh", lo_path.name, "--report", f"lo_{wave['wave_id']}_report.json"], cwd=str(dwg_dir))
        if rc.returncode != 0:
            raise SystemExit(rc.returncode)
        # Copy Excel norms into 04_pdf_release/excel_dinh_muc/
        xlsx_dir = pdf_dir / "excel_dinh_muc"
        xlsx_dir.mkdir(parents=True, exist_ok=True)
        for xp in sorted([*plan_dir.glob("*_GATE1_REVIEW.xlsx"), *plan_dir.glob("*/*_dinh_muc.xlsx")]):
            if xp.is_file():
                shutil.copy2(xp, xlsx_dir / xp.name)
        # Render QA PNG previews (first, middle sketch, and inspection page of representative PDFs)
        qa_dir = pdf_dir / "qa_pdf_previews"
        qa_dir.mkdir(parents=True, exist_ok=True)
        pdfs = sorted(pdf_dir.glob("*.pdf"))
        sample_pdfs = pdfs[:2] + ([pdfs[len(pdfs) // 2]] if len(pdfs) > 3 else []) + ([pdfs[-1]] if len(pdfs) > 2 else [])
        seen_p = set()
        for pdf_p in sample_pdfs:
            if pdf_p.name in seen_p:
                continue
            seen_p.add(pdf_p.name)
            with pymupdf.open(str(pdf_p)) as doc:
                for pg_idx in sorted({0, min(5, len(doc) - 1), max(0, len(doc) - 2)}):
                    doc[pg_idx].get_pixmap(dpi=150).save(str(qa_dir / f"QA_{pdf_p.stem}_p{pg_idx + 1:02d}.png"))
        # SHA-256 release manifest
        entries = []
        for kind, pat, base in (("pdf", "*.pdf", pdf_dir), ("dwg", "*/*_QTCN_full.dwg", dwg_dir), ("xlsx", "*.xlsx", xlsx_dir)):
            for p in sorted(base.glob(pat)):
                h = hashlib.sha256(p.read_bytes()).hexdigest()
                entries.append({"kind": kind, "path": str(p.relative_to(wdir)), "bytes": p.stat().st_size, "sha256": h})
        m_p = pdf_dir / "release_manifest_sha256.json"
        m_p.write_text(json.dumps({
            "schema": "stv.release_manifest/1.0",
            "wave_id": wave["wave_id"],
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "counts": {
                "pdf": sum(1 for e in entries if e["kind"] == "pdf"),
                "dwg": sum(1 for e in entries if e["kind"] == "dwg"),
                "xlsx": sum(1 for e in entries if e["kind"] == "xlsx"),
            },
            "files": entries,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"RELEASE_MANIFEST: {m_p} (pdf={sum(1 for e in entries if e['kind']=='pdf')}, dwg={sum(1 for e in entries if e['kind']=='dwg')}, xlsx={sum(1 for e in entries if e['kind']=='xlsx')})")


def main():
    ap = argparse.ArgumentParser(description="Chay cuon chieu QTCN theo Wave cho toan du an HSDA")
    ap.add_argument("--wave", required=True, help="VD: WAVE_01_00_TONG_LAP, WAVE_02_01, WAVE_05_04, WAVE_07_06...")
    ap.add_argument("--phase", required=True, choices=["extract", "plan", "compile"])
    ap.add_argument("--include-pcb", action="store_true", help="Co trich xuat/lap QTCN cho to Mach dien tu (PCB) hay khong")
    ap.add_argument("--material-overrides", default="", help="File JSON ghi de vat lieu/ho chi tiet sau Cong #1")
    ap.add_argument("--work-dir", default="", help="Thu muc du an (chua 00_project_map/project_3tier_hierarchy.json; mac dinh workspace/HSDA_FULL)")
    ap.add_argument("--agency-profile", default=None, help="Ten ho so [SECTION] trong Name.txt (VD: TTCN, HVKTQS, Z111)")
    ap.add_argument("--run-autocad", action="store_true", help="Chay luon lo AutoCAD 2027 + STVPlot V2.5 o pha compile")
    a = ap.parse_args()

    global HSDA_ROOT, MAP_JSON
    if a.work_dir:
        HSDA_ROOT = Path(a.work_dir).resolve()
        MAP_JSON = HSDA_ROOT / "00_project_map" / "project_3tier_hierarchy.json"

    wave = _load_wave(a.wave)
    if a.phase == "extract":
        phase_extract(wave, include_pcb=a.include_pcb)
    elif a.phase == "plan":
        phase_plan(wave, include_pcb=a.include_pcb, material_overrides_path=a.material_overrides)
    elif a.phase == "compile":
        phase_compile(wave, run_autocad=a.run_autocad, agency_profile=a.agency_profile)


if __name__ == "__main__":
    main()
