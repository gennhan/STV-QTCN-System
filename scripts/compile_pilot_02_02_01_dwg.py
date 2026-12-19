# -*- coding: utf-8 -*-
"""Chang 3 - Buoc 3.3: Nap 7 qtcn_plan.computed.json + 7 geometry_1to1.dxf that tu Inventor,
dung so do nguyen cong (to do net dam 0,70 mm + block do ga W/S/n/dao) qua sketch_composer,
va bien dich thanh 7 bo spec stv.dwg/1.0 da-to (70 to A4 ngang) + 1 file lo_pilot_02_02_01.txt.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.qtcn_frame_builder import compile_paginated_booklet, compute_pnc_zones, load_configs
from sketch_composer.composer import compose_operation_sketch

PLAN_DIR = ROOT / "workspace" / "02.02.01" / "02_qtcn_plan"
DWG_DIR = ROOT / "workspace" / "02.02.01" / "03_dwg_qtcn_v4"
PDF_DIR = ROOT / "workspace" / "02.02.01" / "04_pdf_release_v4"


def _sketch_recipe_for_op(op: dict[str, Any]) -> dict[str, Any]:
    """Chon bo selector be mat gia cong (to do 0,70 mm) va block do ga phu hop loai nguyen cong."""
    ot = op.get("op_type", "")
    name_up = str(op.get("name", "")).upper()

    if ot == "turning":
        if "KHỎA MẶT" in name_up or "KHOẢ MẶT" in name_up:
            return {
                "selectors": [{"type": "side", "side": "right", "tol_ratio": 0.12}, {"type": "side", "side": "top", "tol_ratio": 0.08}],
                "fixtures": [
                    {"block": "STV_GA_MAM_CAP_3_CHAU", "anchor": "top_left", "dx": 4.0, "dy": 0.0},
                    {"block": "STV_GA_CHOT_TY_CO_DINH", "anchor": "bottom_left", "dx": 4.0, "dy": 0.0},
                    {"block": "STV_GA_LUC_KEP_W", "anchor": "top_left", "dx": 11.0, "dy": 0.0},
                    {"block": "STV_GA_QUAY_TRUC_CHINH_N", "anchor": "left_mid", "dx": -5.0, "dy": 0.0},
                    {"block": "STV_DAO_TIEN_MAT_DAU", "anchor": "bottom_right", "dx": 0.0, "dy": -1.0, "rotation": -90.0, "scale": 0.8},
                    {"block": "STV_GA_CHAY_DAO_S", "anchor": "bottom_right", "dx": -10.0, "dy": -9.0},
                ],
            }
        if "CẮT ĐỨT" in name_up:
            return {
                "selectors": [{"type": "side", "side": "left", "tol_ratio": 0.12}],
                "fixtures": [
                    {"block": "STV_GA_MAM_CAP_3_CHAU", "anchor": "top_left", "dx": 4.0, "dy": 0.0},
                    {"block": "STV_GA_LUC_KEP_W", "anchor": "top_left", "dx": 11.0, "dy": 0.0},
                    {"block": "STV_DAO_TIEN_LO", "anchor": "bottom_mid", "dx": 0.0, "dy": -2.0, "rotation": -90.0, "scale": 0.8},
                    {"block": "STV_GA_CHAY_DAO_S", "anchor": "bottom_mid", "dx": 6.0, "dy": -9.0, "rotation": 90.0},
                ],
            }
        return {
            "selectors": [
                {"type": "side", "side": "top", "tol_ratio": 0.1},
                {"type": "side", "side": "bottom", "tol_ratio": 0.1},
                {"type": "circle_radius", "r_min": 1.0, "r_max": 12.0},
            ],
            "fixtures": [
                {"block": "STV_GA_MAM_CAP_3_CHAU", "anchor": "top_left", "dx": 4.0, "dy": 0.0},
                {"block": "STV_GA_CHOT_TY_CO_DINH", "anchor": "bottom_left", "dx": 4.0, "dy": 0.0},
                {"block": "STV_GA_LUC_KEP_W", "anchor": "top_left", "dx": 11.0, "dy": 0.0},
                {"block": "STV_DAO_TIEN_MAT_DAU", "anchor": "bottom_right", "dx": 0.0, "dy": -1.0, "rotation": -90.0, "scale": 0.8},
                {"block": "STV_DAO_MUI_KHOAN", "anchor": "right_mid", "dx": 2.0, "dy": 0.0, "scale": 0.85},
                {"block": "STV_GA_CHAY_DAO_S", "anchor": "bottom_right", "dx": -10.0, "dy": -9.0},
            ],
        }

    if ot == "milling":
        if "RÃNH" in name_up or "LỖ" in name_up or "LẦN 2" in name_up:
            sels = [{"type": "circle_radius", "r_min": 1.0, "r_max": 15.0}, {"type": "norm_bbox", "xmin": 0.15, "xmax": 0.85, "ymin": 0.15, "ymax": 0.85}]
        else:
            sels = [
                {"type": "side", "side": "top", "tol_ratio": 0.1},
                {"type": "side", "side": "bottom", "tol_ratio": 0.1},
                {"type": "side", "side": "left", "tol_ratio": 0.1},
                {"type": "side", "side": "right", "tol_ratio": 0.1},
            ]
        return {
            "selectors": sels,
            "fixtures": [
                {"block": "STV_GA_PHIEN_TY", "anchor": "bottom_mid", "dx": 0.0, "dy": 0.0},
                {"block": "STV_GA_CHOT_TY_CO_DINH", "anchor": "left_mid", "dx": 0.0, "dy": 0.0, "rotation": -90.0},
                {"block": "STV_GA_LUC_KEP_W", "anchor": "right_mid", "dx": 0.0, "dy": 0.0, "rotation": -90.0},
                {"block": "STV_DAO_PHAY_NGON", "anchor": "top_mid", "dx": 0.0, "dy": 0.5, "scale": 0.68},
                {"block": "STV_GA_CHAY_DAO_S", "anchor": "top_right", "dx": 2.0, "dy": 9.5},
            ],
            "base_layer": "Net manh",
            "pad_xy": (10.5, 11.5),
        }

    if ot == "inspection":
        return {
            "selectors": [],
            "fixtures": [],
            "base_layer": "Net dam",
            "pad_xy": (9.0, 8.5),
        }

    if ot == "assembly":
        return {
            "selectors": [],
            "fixtures": [
                {"block": "STV_GA_PHIEN_TY", "anchor": "bottom_left", "dx": 14.0, "dy": 0.0},
                {"block": "STV_GA_LUC_KEP_W", "anchor": "left_mid", "dx": 0.0, "dy": 16.0, "rotation": 90.0},
            ],
            "base_layer": "Net dam",
            "pad_xy": (10.5, 9.0),
        }

    # Rubber stamping / other
    return {
        "selectors": [{"type": "circle_radius", "r_min": 2.0, "r_max": 12.0}],
        "fixtures": [
            {"block": "STV_GA_PHIEN_TY", "anchor": "bottom_mid", "dx": 0.0, "dy": 0.0},
            {"block": "STV_GA_LUC_KEP_W", "anchor": "top_mid", "dx": 0.0, "dy": 0.0},
        ],
        "base_layer": "Net manh",
        "pad_xy": (11.0, 10.0),
    }


def _format_op_steps(op: dict[str, Any]) -> list[str]:
    out = []
    for st in op.get("steps", []):
        line = f"Bước {st['step_no']}: {st['description']}"
        cp = st.get("cutting_params") or {}
        if cp.get("n_rpm") and cp.get("f_mm_rev_or_min"):
            ap_txt = f", t={cp['ap_mm']} mm" if cp.get("ap_mm") else ""
            line += f" (n={int(round(cp['n_rpm']))} vg/ph, S={cp['f_mm_rev_or_min']}{ap_txt})"
        out.append(line)
    return out


def main():
    DWG_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    khung, _ = load_configs()
    parts_order = [
        "01_Truc_chinh",
        "02_De_nhom",
        "03_Nap_chan",
        "04_Tru_ngoai",
        "05_Bac_nhua_POM",
        "06_Dem_cao_su",
        "00_BL_Lap_rap_Cum",
    ]

    master_lo = ["# Lo AutoCAD 2027 duy nhat cho TRON BO 7 ho so QTCN V4 Cum Pilot 02.02.01 (77 to, 24 hinh ve 2D + duong tam + KT tinh nang + Ngay)"]
    pdf_lo_lines = []
    compiled_summary = []
    total_sheets = 0
    total_sketches = 0

    for tag in parts_order:
        pdir = PLAN_DIR / tag
        plan_files = list(pdir.glob("*_qtcn_plan.computed.json"))
        if not plan_files:
            raise FileNotFoundError(f"Khong thay computed plan trong {pdir}")
        plan = json.loads(plan_files[0].read_text(encoding="utf-8"))

        dxf_rel = plan.get("metadata", {}).get("source_dxf_1to1", "")
        dxf_path = (ROOT / dxf_rel) if dxf_rel else None
        dos_rel = plan.get("metadata", {}).get("source_dossier", "")
        dossier_dims = []
        if dos_rel and (ROOT / dos_rel).is_file():
            dossier_dims = json.loads((ROOT / dos_rel).read_text(encoding="utf-8")).get("dimensions", [])

        sk_count = 0
        for op in plan.get("operations", []):
            if op.get("sketch", {}).get("required") and dxf_path and dxf_path.is_file():
                rec = _sketch_recipe_for_op(op)
                sk_zone, _ = compute_pnc_zones(_format_op_steps(op), khung)
                is_asm = op.get("op_type") == "assembly" or plan.get("document_type") == "assembly"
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
                sk_count += 1
                total_sketches += 1

        # Rename output cleanly using folder tag prefix
        out_sub = DWG_DIR / tag
        bk = compile_paginated_booklet(plan, out_sub, combined=True)
        sp_path = Path(bk["specs"][0])
        rel_sp = sp_path.relative_to(DWG_DIR).as_posix()
        rel_dwg = rel_sp.replace(".spec.json", ".dwg")
        rel_draw_rep = rel_sp.replace(".spec.json", ".draw_report.json")
        rel_insp_rep = rel_sp.replace(".spec.json", ".inspect.json")
        tpl_path = (ROOT / "templates_cad" / "dwt_generated" / "STV_QTCN_Base.dxf").as_posix()

        master_lo.append(f'draw_spec --spec {rel_sp} --out {rel_dwg} --template "{tpl_path}" --ghi-de --report {rel_draw_rep}')
        master_lo.append(f"inspect_dwg --dwg {rel_dwg} --spec {rel_sp} --kho-giay A4 --report {rel_insp_rep}")
        pdf_lo_lines.append(f"stvplot_run --dwg {rel_dwg} --out ../04_pdf_release_v4/{tag}_QTCN.pdf --kho A4 --report ../04_pdf_release_v4/{tag}.plot_report.json")

        total_sheets += bk["total_sheets"]
        compiled_summary.append({
            "tag": tag,
            "code": plan["part_info"]["code"],
            "name": plan["part_info"]["name"],
            "sheets": bk["total_sheets"],
            "sketches": sk_count,
            "spec": str(sp_path),
            "dwg": str(DWG_DIR / rel_dwg),
        })

    lo_path = DWG_DIR / "lo_pilot_02_02_01_v4_release.txt"
    lo_path.write_text("\n".join(master_lo + pdf_lo_lines) + "\n", encoding="utf-8")
    sum_path = DWG_DIR / "pilot_02_02_01_compile_manifest.json"
    sum_path.write_text(json.dumps(compiled_summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"STATUS: OK | booklets={len(compiled_summary)} | total_sheets={total_sheets} | composed_sketches={total_sketches}")
    for c in compiled_summary:
        print(f"  - {c['tag']}: {c['sheets']} sheets, {c['sketches']} sketches")
    print(f"MASTER_LO: {lo_path}")


if __name__ == "__main__":
    main()
