# -*- coding: utf-8 -*-
"""Khoang trong #5a: Tinh kich thuoc phoi chuan, luong du gia cong, khoi luong phoi
va he so su dung vat lieu K_sd (tat ca gan nhan evidence_level = inferred [KN]).
"""
from __future__ import annotations

import math
from typing import Any

from knowledge_qtcn.loader import detect_material_group, load_cutting_data

STD_ROUND_BAR_MM = [6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 30, 32, 35, 38, 40, 45, 50, 55, 60, 65, 70, 75, 80, 90, 100, 110, 120, 140, 160, 180, 200]
STD_PLATE_THICK_MM = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0, 25.0, 30.0, 35.0, 40.0, 50.0]


def _ceil_standard(val: float, table: list[float]) -> float:
    for x in table:
        if x >= val - 1e-6:
            return float(x)
    return float(math.ceil(val / 5.0) * 5.0)


def compute_stock_and_allowance(part_info: dict[str, Any]) -> dict[str, Any]:
    """Tinh thong so phoi xac dinh tu bbox_mm, material va part_family."""
    fam = part_info.get("part_family", "02_plate_base_milling")
    mat_obj = part_info.get("material", {})
    mat_name = mat_obj.get("name", "") if isinstance(mat_obj, dict) else str(mat_obj)
    mat_grp = (mat_obj.get("group") if isinstance(mat_obj, dict) else None) or detect_material_group(mat_name)

    cutting = load_cutting_data()["materials"]
    density = float(cutting.get(mat_grp, {}).get("density_g_cm3", 7.85))  # g/cm3 = kg/dm3

    if fam == "06_mechanical_assembly":
        return {
            "form": "assembly_kit",
            "dimensions_mm": "Đồng bộ theo bảng kê (BK)",
            "gross_mass_kg": part_info.get("mass_kg"),
            "utilization_ratio": 1.0,
            "allowance_note": "Cụm lắp ráp không cắt gọt phôi trực tiếp.",
            "evidence_level": "known",
        }

    bbox = [abs(float(x)) for x in (part_info.get("bbox_mm") or [0.0, 0.0, 0.0])]
    if len(bbox) != 3 or max(bbox) <= 0:
        return {
            "form": "round_bar" if fam == "01_shaft_bushing_turning" else "plate_sheet",
            "dimensions_mm": "Chưa có BBox 3D — cần bổ sung",
            "gross_mass_kg": None,
            "utilization_ratio": None,
            "allowance_note": "[KN] Thiếu kích thước bao 3D từ dossier.",
            "evidence_level": "inferred",
        }

    s_dims = sorted(bbox)  # [min, mid, max]
    net_mass = part_info.get("mass_kg")

    if fam == "01_shaft_bushing_turning" or (fam == "05_polymer_elastomer" and mat_grp == "polymer_pom"):
        # Turning part: diameter ~ mid (or similar to min/mid), length ~ max (or third axis)
        # Heuristic: if two dims are close, they are diameter; third is length
        if abs(s_dims[0] - s_dims[1]) <= max(1.0, 0.12 * s_dims[1]):
            d_nom, l_nom = s_dims[1], s_dims[2]
        elif abs(s_dims[1] - s_dims[2]) <= max(1.0, 0.12 * s_dims[2]):
            d_nom, l_nom = s_dims[2], s_dims[0]
        else:
            d_nom, l_nom = s_dims[1], s_dims[2]

        d_allow = 3.0 if mat_grp == "polymer_pom" else (3.0 if d_nom <= 20 else 4.0)
        l_allow = 5.0  # +2.5 mm moi dau (khoa mat + cat dut)
        d_stock = _ceil_standard(d_nom + d_allow, STD_ROUND_BAR_MM)
        l_stock = round(math.ceil((l_nom + l_allow) / 1.0) * 1.0, 1)
        vol_cm3 = (math.pi * (d_stock / 2.0) ** 2 * l_stock) / 1000.0
        gross_kg = round(vol_cm3 * density / 1000.0, 4)
        ksd = round(min(1.0, float(net_mass) / gross_kg), 3) if (net_mass and gross_kg > 0) else None
        return {
            "form": "round_bar",
            "dimensions_mm": f"Ø{d_stock:g}×{l_stock:g}",
            "d_stock_mm": d_stock,
            "l_stock_mm": l_stock,
            "gross_mass_kg": gross_kg,
            "utilization_ratio": ksd,
            "allowance_note": f"[KN] Phôi tròn chuẩn gần nhất: dư đường kính {d_stock - d_nom:.1f} mm, dư dài {l_stock - l_nom:.1f} mm (khỏa mặt + cắt đứt).",
            "evidence_level": "inferred",
        }

    if fam == "04_sheet_metal" or mat_grp == "elastomer_rubber":
        t_nom, w_nom, l_nom = s_dims[0], s_dims[1], s_dims[2]
        t_stock = _ceil_standard(t_nom, STD_PLATE_THICK_MM)
        margin = 5.0 if fam == "04_sheet_metal" else 2.0
        w_stock = round(math.ceil(w_nom + 2 * margin), 1)
        l_stock = round(math.ceil(l_nom + 2 * margin), 1)
        vol_cm3 = (t_stock * w_stock * l_stock) / 1000.0
        gross_kg = round(vol_cm3 * density / 1000.0, 4)
        ksd = round(min(1.0, float(net_mass) / gross_kg), 3) if (net_mass and gross_kg > 0) else None
        return {
            "form": "plate_sheet",
            "dimensions_mm": f"{l_stock:g}×{w_stock:g}×{t_stock:g}",
            "gross_mass_kg": gross_kg,
            "utilization_ratio": ksd,
            "allowance_note": f"[KN] Phôi tấm chiều dày chuẩn {t_stock:g} mm, lề cắt +{margin:g} mm/cạnh.",
            "evidence_level": "inferred",
        }

    # Plate / base / milled block (02_plate_base_milling or 03_frame_welded_housing)
    t_nom, w_nom, l_nom = s_dims[0], s_dims[1], s_dims[2]
    # Keep standard thickness if exact standard sheet/plate and thin (<= 5 mm), else +2 mm
    t_stock = _ceil_standard(t_nom + (0.0 if t_nom <= 4.0 and any(abs(t_nom - x) < 0.05 for x in STD_PLATE_THICK_MM) else 2.0), STD_PLATE_THICK_MM)
    w_stock = round(math.ceil(w_nom + 4.0), 1)
    l_stock = round(math.ceil(l_nom + 4.0), 1)
    vol_cm3 = (t_stock * w_stock * l_stock) / 1000.0
    gross_kg = round(vol_cm3 * density / 1000.0, 4)
    ksd = round(min(1.0, float(net_mass) / gross_kg), 3) if (net_mass and gross_kg > 0) else None
    return {
        "form": "plate_sheet",
        "dimensions_mm": f"{l_stock:g}×{w_stock:g}×{t_stock:g}",
        "gross_mass_kg": gross_kg,
        "utilization_ratio": ksd,
        "allowance_note": f"[KN] Phôi tấm phay: dư L/W +4 mm (+2 mm/mặt), chiều dày phôi {t_stock:g} mm (tinh {t_nom:g} mm).",
        "evidence_level": "inferred",
    }
