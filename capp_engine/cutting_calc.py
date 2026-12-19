# -*- coding: utf-8 -*-
"""Khoang trong #5b: Tinh che do cat xac dinh (Vc, n, f/Vf, ap, so lat cat i)
va thoi gian gia cong (Tm, T_phu, T_cb -> dinh muc gio/sp).
"""
from __future__ import annotations

import math
from typing import Any

from knowledge_qtcn.loader import detect_material_group, load_cutting_data, load_machine_catalog


def _vn_num(val: float, decimals: int = 2) -> str:
    return f"{val:.{decimals}f}".replace(".", ",")


def compute_turning_step(diameter_mm: float, length_mm: float, allowance_radial_mm: float,
                         mat_grp: str, is_finish: bool, max_rpm: int = 1600) -> dict[str, Any]:
    cutting = load_cutting_data()["materials"]
    m = cutting.get(mat_grp, cutting["carbon_steel"])
    key = "turning_finish" if is_finish else "turning_rough"
    c = m.get(key) or cutting["carbon_steel"][key]

    d = max(float(diameter_mm), 4.0)
    vc = float(c["vc_m_min"])
    n_calc = (1000.0 * vc) / (math.pi * d)
    n_rpm = min(float(max_rpm), round(n_calc / 10.0) * 10.0)
    vc_eff = round((math.pi * d * n_rpm) / 1000.0, 1)
    f_rev = float(c["f_mm_rev"])
    ap = float(c["ap_mm"])
    passes = max(1, int(math.ceil(max(allowance_radial_mm, ap) / ap)))
    ap_eff = round(max(allowance_radial_mm, 0.2) / passes, 2)
    l_cut = float(length_mm) + 4.0  # luong an dao + thoat dao
    tm = round((l_cut * passes) / max(f_rev * n_rpm, 1e-6), 2)
    return {
        "vc_m_min": vc_eff,
        "n_rpm": int(n_rpm),
        "f_mm_rev_or_min": f_rev,
        "ap_mm": ap_eff,
        "passes": passes,
        "tm_min": tm,
        "evidence_level": "inferred",
    }


def compute_milling_step(tool_dia_mm: float, cut_length_mm: float, depth_total_mm: float,
                         mat_grp: str, is_finish: bool, flutes: int = 4, max_rpm: int = 8000) -> dict[str, Any]:
    cutting = load_cutting_data()["materials"]
    m = cutting.get(mat_grp, cutting["carbon_steel"])
    key = "milling_finish" if is_finish else "milling_rough"
    c = m.get(key) or cutting["carbon_steel"][key]

    d = max(float(tool_dia_mm), 3.0)
    vc = float(c["vc_m_min"])
    n_calc = (1000.0 * vc) / (math.pi * d)
    n_rpm = min(float(max_rpm), round(n_calc / 50.0) * 50.0)
    vc_eff = round((math.pi * d * n_rpm) / 1000.0, 1)
    fz = float(c["fz_mm_tooth"])
    vf = round(fz * flutes * n_rpm, 1)  # mm/ph
    ap = float(c["ap_mm"])
    passes = max(1, int(math.ceil(max(depth_total_mm, ap) / ap)))
    ap_eff = round(max(depth_total_mm, 0.2) / passes, 2)
    l_cut = float(cut_length_mm) + d
    tm = round((l_cut * passes) / max(vf, 1e-6), 2)
    return {
        "vc_m_min": vc_eff,
        "n_rpm": int(n_rpm),
        "f_mm_rev_or_min": vf,
        "ap_mm": ap_eff,
        "passes": passes,
        "tm_min": tm,
        "evidence_level": "inferred",
    }


def compute_operation_cutting_and_time(op: dict[str, Any], part_info: dict[str, Any]) -> dict[str, Any]:
    """Tinh bo sung cutting_params cho tung step (neu thieu) va time_norm cho 1 nguyen cong."""
    mat_obj = part_info.get("material", {})
    mat_name = mat_obj.get("name", "") if isinstance(mat_obj, dict) else str(mat_obj)
    mat_grp = (mat_obj.get("group") if isinstance(mat_obj, dict) else None) or detect_material_group(mat_name)
    bbox = [abs(float(x)) for x in (part_info.get("bbox_mm") or [20.0, 20.0, 40.0])]
    s_dims = sorted(bbox) if len(bbox) == 3 and max(bbox) > 0 else [10.0, 20.0, 40.0]

    machines = {m["name"].lower(): m for m in load_machine_catalog()["machines"]}
    m_info = machines.get(str(op.get("machine", {}).get("name", "")).lower(), {})
    max_rpm = int(m_info.get("max_rpm", 1600 if op.get("op_type") == "turning" else 8000))

    op_type = op.get("op_type", "other")
    tm_total = 0.0

    for st in op.get("steps", []):
        desc_up = str(st.get("description", "")).upper()
        cp = st.get("cutting_params")
        if cp and cp.get("tm_min") is not None:
            tm_total += float(cp["tm_min"])
            continue
        # Only compute metal/polymer cutting params on actual cutting steps
        if op_type == "turning" and any(k in desc_up for k in ("TIỆN", "KHOẢ", "KHỎA", "KHOAN", "CẮT ĐỨT", "REN")):
            is_fin = "TINH" in desc_up or "VÁT" in desc_up or "REN" in desc_up
            dia = s_dims[1]
            length = s_dims[2] if "TRỤ" in desc_up else s_dims[1] / 2.0
            allow = float(st.get("allowance_mm") or (0.4 if is_fin else 2.0))
            cp_calc = compute_turning_step(dia, length, allow, mat_grp, is_fin, max_rpm=max_rpm)
            st["cutting_params"] = cp_calc
            tm_total += cp_calc["tm_min"]
        elif op_type in ("milling", "drilling_tapping") and any(k in desc_up for k in ("PHAY", "KHOAN", "TARO", "VÁT")):
            is_fin = "TINH" in desc_up or "VÁT" in desc_up
            cut_l = s_dims[2] * 2.0
            depth = float(st.get("allowance_mm") or (0.4 if is_fin else 2.0))
            cp_calc = compute_milling_step(10.0, cut_l, depth, mat_grp, is_fin, max_rpm=max_rpm)
            st["cutting_params"] = cp_calc
            tm_total += cp_calc["tm_min"]

    # Deterministic standard time defaults [KN] when not explicitly provided
    if op.get("time_norm") and op["time_norm"].get("total_hours_per_unit") is not None:
        return op["time_norm"]

    defaults_min = {
        "stock_prep": (5.0, 2.0, 3.0),
        "turning": (10.0, max(tm_total, 8.0), 6.0),
        "milling": (15.0, max(tm_total, 10.0), 6.0),
        "drilling_tapping": (8.0, max(tm_total, 5.0), 4.0),
        "laser_cutting": (8.0, 3.0, 3.0),
        "bending": (10.0, 4.0, 4.0),
        "welding": (10.0, 15.0, 8.0),
        "deburring": (2.0, 4.0, 2.0),
        "surface_treatment": (5.0, 15.0, 5.0),
        "assembly": (10.0, 20.0, 8.0),
        "inspection": (2.0, 5.0, 2.0),
        "packing_storage": (1.0, 3.0, 2.0),
        "other": (5.0, 5.0, 4.0),
    }
    setup_m, mach_m, aux_m = defaults_min.get(op_type, (5.0, 5.0, 4.0))
    batch = max(1, int(part_info.get("batch_size", 1)))
    t_unit_min = (setup_m / batch) + mach_m + aux_m
    hours = round(t_unit_min / 60.0, 2)
    unit_lbl = "giờ/cụm" if op.get("form_type") == "PLR" else "giờ/sp"
    return {
        "setup_min": round(setup_m, 1),
        "machining_min": round(mach_m, 2),
        "auxiliary_min": round(aux_m, 1),
        "total_hours_per_unit": hours,
        "display_text": f"{_vn_num(hours, 2)} {unit_lbl}",
        "evidence_level": "inferred",
    }
