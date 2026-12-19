# -*- coding: utf-8 -*-
"""Kiem thu tich hop End-to-End (E2E) toan bo 6 khoang trong QTCN tren mau gia lap Pilot 02.02.01:
1. bridge_inventor (mock DXF 1:1 + dossier.json)
2. knowledge_qtcn.loader (phan ho GT + scaffold qtcn_plan/1.0)
3. capp_engine.pipeline (tinh phoi, che do cat, phan trang, xuat Excel dinh muc + Gate 1 MD)
4. sketch_composer (nap DXF 1:1, to do net dam 0,7 mm, chen block do ga W/S/mam cap)
5. qtcn_frame_builder (bien dich tron bo da-to 10 sheets + lo.txt)
-> Sau do chay validate_spec + chay_lo.py tren AutoCAD 2027 de nghiem thu inspect_dwg = pass!
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bridge_inventor.extract_hierarchy import generate_mock_pilot
from capp_engine.pipeline import run_capp_pipeline
from knowledge_qtcn.loader import scaffold_qtcn_plan
from scripts.qtcn_frame_builder import compile_paginated_booklet
from sketch_composer.composer import compose_operation_sketch


def main():
    base = ROOT / "workspace" / "_verify_6gaps_e2e"
    inv_dir = base / "01_from_inventor"
    plan_dir = base / "02_qtcn_plan"
    dwg_dir = base / "03_dwg_qtcn"

    # 1. Mock Dual-Channel from Inventor
    generate_mock_pilot(inv_dir)
    dossier_path = inv_dir / "parts" / "01_Truc_chinh" / "dossier.json"
    dossier = json.loads(dossier_path.read_text(encoding="utf-8"))

    # 2. Classify & scaffold from 6 part families
    plan = scaffold_qtcn_plan(dossier, parent_product_code="19.TB-MP-HLCTĐK.02.02.01.00")

    # 3. Deterministic CAPP calculations + Excel + Gate 1 MD
    capp_res = run_capp_pipeline(plan, plan_dir)

    # 4. Compose Operation Sketch from DXF 1:1 for Turning OP #2
    dxf_1to1 = Path(dossier["dxf_1to1"])
    sketch = compose_operation_sketch(
        dxf_1to1,
        machined_selectors=[
            {"type": "side", "side": "right"},
            {"type": "norm_bbox", "xmin": 0.35, "xmax": 1.0, "ymin": 0.0, "ymax": 1.0},
        ],
        fixture_placements=[
            {"block": "STV_GA_MAM_CAP_3_CHAU", "anchor": "top_left", "dx": 5.0, "dy": 0.0},
            {"block": "STV_GA_CHOT_TY_CO_DINH", "anchor": "bottom_left", "dx": 5.0, "dy": 0.0},
            {"block": "STV_GA_LUC_KEP_W", "anchor": "top_left", "dx": 13.0, "dy": 0.0},
            {"block": "STV_GA_QUAY_TRUC_CHINH_N", "anchor": "left_mid", "dx": -6.0, "dy": 0.0},
            {"block": "STV_DAO_TIEN_MAT_DAU", "anchor": "bottom_right", "dx": 0.0, "dy": -1.0, "rotation": -90.0, "scale": 0.85},
            {"block": "STV_GA_CHAY_DAO_S", "anchor": "bottom_right", "dx": -12.0, "dy": -10.0},
        ],
        op_dimensions=[
            {"mode": "overall_length"},
            {"mode": "overall_height"},
        ],
        show_stock_allowance_mm=1.5,
    )
    for op in plan["operations"]:
        if op["op_no"] == 2:
            op["_composed_sketch_entities"] = sketch["sketch_entities"]
            op["_composed_sketch_inserts"] = sketch["sketch_inserts"]

    # 5. Compile entire paginated booklet (BIA + QDC + PTT + 7 PNC = 10 sheets side-by-side in 1 DWG!)
    booklet = compile_paginated_booklet(plan, dwg_dir, combined=True)

    print(f"STATUS: OK | family={plan['part_info']['part_family']} | stock={plan['part_info']['stock']['dimensions_mm']} | hours={capp_res['totals']['total_hours_per_unit']}")
    print(f"SKETCH_OP2: scale={sketch['scale']} | prims={sketch['total_primitives']} | red_07mm={sketch['machined_primitives']} | fixtures={len(sketch['sketch_inserts'])}")
    print(f"BOOKLET: sheets={booklet['total_sheets']} (PTT={booklet['ptt_pages']}, PNC={booklet['pnc_pages']}) | spec={booklet['specs'][0]}")
    print(f"EXCEL: {capp_res['excel_xlsx']}")
    print(f"LO_TXT: {booklet['lo_txt']}")


if __name__ == "__main__":
    main()
