# -*- coding: utf-8 -*-
"""Khoang trong #6: Bo nap tri thuc 6 ho chi tiet (Group Technology), danh muc may
va du lieu cat; tu dong phan loai chi tiet tu dossier.json va sinh ban nhap qtcn_plan/1.0.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import yaml

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = ROOT / "knowledge_qtcn"
FAMILIES_DIR = KNOWLEDGE_DIR / "part_families"
MACHINES_YAML = KNOWLEDGE_DIR / "machine_catalog" / "workshop_machines.yaml"
CUTTING_YAML = KNOWLEDGE_DIR / "cutting_data" / "materials_cutting_defaults.yaml"


def load_all_families() -> dict[str, dict[str, Any]]:
    out = {}
    for p in sorted(FAMILIES_DIR.glob("*.yaml")):
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
        out[data["family_id"]] = data
    return out


def load_machine_catalog() -> dict[str, Any]:
    return yaml.safe_load(MACHINES_YAML.read_text(encoding="utf-8"))


def load_cutting_data() -> dict[str, Any]:
    return yaml.safe_load(CUTTING_YAML.read_text(encoding="utf-8"))


def detect_material_group(material_name: str) -> str:
    s = (material_name or "").upper()
    if any(k in s for k in ("POM", "DELRIN", "NYLON", "PA6", "NHỰA", "PTFE", "TEFLON")):
        return "polymer_pom"
    if any(k in s for k in ("CAO SU", "RUBBER", "NBR", "EPDM", "SILICON")):
        return "elastomer_rubber"
    if any(k in s for k in ("NHÔM", "NHOM", "6061", "5052", "A6061", "AL ")):
        return "aluminum"
    if any(k in s for k in ("SUS", "INOX", "304", "316", "THÉP KHÔNG GỈ")):
        return "stainless_steel"
    if any(k in s for k in ("ĐỒNG", "BRASS", "COPPER")):
        return "copper_brass"
    if any(k in s for k in ("GỖ", "WOOD", "COMPOSITE")):
        return "composite_wood"
    if any(k in s for k in ("BẢNG KÊ", "LẮP", "ASSEMBLY")):
        return "assembly"
    return "carbon_steel"


def classify_part_family(dossier: dict[str, Any]) -> str:
    """Tu dong phan loai chi tiet/cum vao 1 trong 6 ho chi tiet Group Technology."""
    sheet_type = str(dossier.get("sheet_type", "BVCT")).upper()
    name = str(dossier.get("name", "")).upper()
    mat_name = str(dossier.get("material", "")).upper()
    mat_grp = detect_material_group(mat_name)
    notes = " ".join(str(x) for x in dossier.get("general_notes", [])).upper()

    if sheet_type in ("BL", "BK") or "CỤM" in name or "LẮP RÁP" in name:
        if "HÀN" in name or "HÀN" in notes:
            return "03_frame_welded_housing"
        return "06_mechanical_assembly"
    if mat_grp in ("polymer_pom", "elastomer_rubber"):
        return "05_polymer_elastomer"
    if any(k in name for k in ("KHUNG", "HÀN", "VỎ HÀN", "GIÁ HÀN")) or "MỐI HÀN" in notes:
        return "03_frame_welded_housing"
    if any(k in name for k in ("CHẤN", "UỐN", "TẤM CHẮN", "VỎ HỘP", "THANH U")) or "CHẤN" in notes:
        return "04_sheet_metal"
    if any(k in name for k in ("TRỤC", "BẠC", "NẮP CHẶN", "TRỤ", "CON LĂN", "CHỐT", "PISTON", "TY", "ỐC", "REN")):
        return "01_shaft_bushing_turning"
    if any(k in name for k in ("ĐẾ", "TẤM", "MẶT BÍCH", "GÁ", "KHỐI", "BÀN", "NẸP")):
        return "02_plate_base_milling"

    # Fallback by geometry hint (bbox aspect + diameter dims)
    dims = dossier.get("dimensions", [])
    has_dia = any("Ø" in str(d.get("text", "")) or "DIA" in str(d.get("type", "")).upper() for d in dims)
    bbox = dossier.get("bbox_mm") or [0, 0, 0]
    if len(bbox) == 3:
        s_box = sorted(float(x) for x in bbox)
        if s_box[0] > 0 and s_box[0] <= 3.5 and s_box[2] / s_box[0] > 15:
            return "04_sheet_metal"
        if has_dia and s_box[0] > 0 and abs(s_box[1] - s_box[0]) / max(s_box[1], 1e-6) < 0.15:
            return "01_shaft_bushing_turning"
    return "02_plate_base_milling"


def scaffold_qtcn_plan(dossier: dict[str, Any], parent_product_code: str = "") -> dict[str, Any]:
    """Sinh ban nhap qtcn_plan/1.0 tu dossier.json va quy trinh mau cua 6 ho chi tiet."""
    families = load_all_families()
    machines_cat = load_machine_catalog()["machines"]
    mach_by_name = {m["name"].lower(): m for m in machines_cat}

    fam_id = dossier.get("part_family") or classify_part_family(dossier)
    fam = families[fam_id]
    mat_name = dossier.get("material") or ("Theo bảng kê" if fam_id == "06_mechanical_assembly" else "Thép C45 TCVN 1766-75")
    mat_grp = detect_material_group(mat_name)
    doc_type = "assembly" if fam_id == "06_mechanical_assembly" else (
        "manufacture_subassembly" if fam_id == "03_frame_welded_housing" else "manufacture_part"
    )

    # Filter branch routes for polymer_elastomer
    branch_want = "rubber_sheet_cutting" if mat_grp == "elastomer_rubber" else "polymer_machining"
    defs = fam.get("agency_defaults", {})

    operations = []
    op_counter = 1
    for tmpl in fam.get("typical_route", []):
        if "branch" in tmpl and tmpl["branch"] != branch_want:
            continue
        m_name = tmpl.get("machine", "")
        m_info = mach_by_name.get(m_name.lower(), {})
        steps = [{"step_no": i + 1, "description": s} for i, s in enumerate(tmpl.get("steps_template", []))]
        eq_list = [{"ten": eq, "ky_hieu": "", "so_luong": "1"} for eq in tmpl.get("equipment_defaults", [])]
        if m_info.get("code") and eq_list:
            eq_list[0]["ky_hieu"] = m_info["code"]

        op_obj = {
            "op_no": op_counter,
            "name": tmpl["name"],
            "op_type": tmpl["op_type"],
            "form_type": tmpl.get("form_type", "PLR" if doc_type == "assembly" else "PNC"),
            "workplace": m_info.get("workplace") or defs.get("workplace", "PX Cơ khí"),
            "worker_grade": defs.get("worker_grade", "5/7"),
            "scrap_rate_limit": "0%",
            "cn_inspection": defs.get("cn_inspection", "100%"),
            "kcs_inspection": defs.get("kcs_inspection", "100%"),
            "machine": {
                "id": m_info.get("id", ""),
                "name": m_name,
                "code": m_info.get("code", ""),
            },
            "setup_datum": {
                "description": tmpl.get("steps_template", [""])[0] if tmpl.get("sketch_required") else "",
                "dof_restricted": 4 if tmpl["op_type"] == "turning" else (6 if tmpl["op_type"] == "milling" else 0),
                "fixture_symbols": [
                    {"block": bn, "target_ref": "auto", "rotation_deg": 0.0, "scale": 1.0}
                    for bn in tmpl.get("fixture_symbols", [])
                ],
            },
            "sketch": {
                "required": bool(tmpl.get("sketch_required", False)),
                "source_dxf": dossier.get("dxf_1to1", ""),
                "view_name": "front",
                "machined_feature_ids": [],
                "op_dimensions": [],
            },
            "steps": steps,
            "tech_requirements": list(tmpl.get("tech_requirements_defaults", [
                f"1. Gia công đạt kích thước, dung sai và độ nhám theo bản vẽ {dossier.get('code', '')}.",
                "2. Không để vết xước, ba via hoặc biến dạng bề mặt lắp ghép.",
            ])),
            "materials_list": [],
            "equipment_list": eq_list,
        }
        operations.append(op_obj)
        op_counter += 1

    # Populate assembly BOM items into PLR materials_list if present
    if doc_type == "assembly" and dossier.get("bom_items"):
        bom_mats = [
            {"ten": it.get("name", ""), "ky_hieu": it.get("code", ""), "so_luong": str(it.get("qty", "1"))}
            for it in dossier["bom_items"]
        ]
        for op in operations:
            if op["op_type"] == "assembly":
                op["materials_list"] = bom_mats

    code = dossier.get("code", "UNKNOWN")
    return {
        "schema": "qtcn_plan/1.0",
        "document_type": doc_type,
        "approval_gate_1": {
            "status": "draft",
            "reviewer": "",
            "reviewed_at": "",
            "notes": "Sinh tu dong tu knowledge_qtcn/loader.py - cho ky su duyet tai Cong #1.",
        },
        "metadata": {
            "don_vi": "Trung tâm Công nghệ",
            "bo_phan": "PCN",
            "nam": 2026,
            "ky_hieu_qtcn": f"{code} QT",
            "ky_hieu_sp": parent_product_code or dossier.get("parent_assembly_code", code),
            "nguoi_ky": {"cnnv": "", "an_toan": "", "kiem_tra": "", "cong_nghe": ""},
            "include_cover": True,
            "include_general_rules": True,
            "source_dossier": dossier.get("dossier_path", ""),
            "source_dxf_1to1": dossier.get("dxf_1to1", ""),
        },
        "part_info": {
            "name": dossier.get("name", code),
            "code": code,
            "parent_assembly_code": dossier.get("parent_assembly_code", parent_product_code),
            "quantity_per_product": dossier.get("quantity_per_product", 1),
            "batch_size": dossier.get("batch_size", 1),
            "part_family": fam_id,
            "material": {
                "name": mat_name,
                "group": mat_grp,
                "evidence_level": dossier.get("material_evidence", "known"),
            },
            "mass_kg": dossier.get("mass_kg"),
            "bbox_mm": dossier.get("bbox_mm", [0.0, 0.0, 0.0]),
            "critical_features": dossier.get("critical_features", []),
        },
        "operations": operations,
    }
