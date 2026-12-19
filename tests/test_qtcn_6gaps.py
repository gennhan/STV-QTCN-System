# -*- coding: utf-8 -*-
"""Bo Unit Test cho toan bo 6 khoang trong bo sung QTCN cua STV-QTCN-System."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bridge_inventor.extract_hierarchy import DEFAULT_INI, classify_bom_item, classify_sheet_type, generate_mock_pilot
from capp_engine.cutting_calc import compute_milling_step, compute_turning_step
from capp_engine.paginator import paginate_qtcn_plan
from capp_engine.pipeline import run_capp_pipeline
from capp_engine.stock_allowance import compute_stock_and_allowance
from knowledge_qtcn.loader import classify_part_family, load_all_families, scaffold_qtcn_plan
from scripts.qtcn_frame_builder import compile_paginated_booklet, load_configs
from sketch_composer.composer import compose_operation_sketch


def test_gap1_khung_qtcn_red_07mm():
    khung, fixtures = load_configs()
    red_layers = [l for l in khung["sheet"]["extra_layers"] if l["name"] == "Be mat gia cong"]
    assert len(red_layers) == 1
    assert red_layers[0]["color"] == 1
    assert red_layers[0]["lineweight"] == 70  # 0.70 mm
    assert set(khung["forms"].keys()) >= {"BIA", "BVCN", "QDC", "SDQT", "PTT", "PNC", "PLR"}
    assert len(fixtures["blocks"]) >= 14


def test_gap2_multipage_pagination_ptt_and_pnc():
    # 30 operations -> 2 PTT pages (23 + 7); OP #2 has 12 materials & 10 equipment -> 2 PNC pages
    ops = []
    for i in range(1, 31):
        mats = [{"ten": f"VT {k}", "ky_hieu": f"M{k}", "so_luong": "1"} for k in range(1, 13)] if i == 2 else []
        eqs = [{"ten": f"TB {k}", "ky_hieu": f"E{k}", "so_luong": "1"} for k in range(1, 11)] if i == 2 else [{"ten": "Thước cặp", "ky_hieu": "1/20", "so_luong": "1"}]
        ops.append({
            "op_no": i,
            "name": f"Nguyên công thử {i}",
            "op_type": "turning",
            "form_type": "PNC",
            "machine": {"name": "Máy tiện", "code": "T616"},
            "worker_grade": "5/7",
            "steps": [{"step_no": 1, "description": f"Thực hiện bước {i}"}],
            "materials_list": mats,
            "equipment_list": eqs,
        })
    plan = {
        "schema": "qtcn_plan/1.0",
        "document_type": "manufacture_part",
        "metadata": {"don_vi": "Trung tâm Công nghệ", "bo_phan": "PCN", "nam": 2026, "include_cover": True, "include_general_rules": True},
        "part_info": {"name": "Test 30 NC", "code": "TEST.30", "part_family": "01_shaft_bushing_turning", "material": {"name": "Thép C45"}},
        "operations": ops,
    }
    pag = paginate_qtcn_plan(plan)
    assert pag["ptt_pages"] == 2
    assert pag["pnc_pages"] == 31  # 29 ops x 1 + OP#2 x 2
    # V6 agency rule (Mau QTCN 1.dwg): BIA is sheet 0 (excluded from total_sheets);
    # total_sheets = 1 BVCN + 1 QDC + 1 SDQT + 2 PTT + 31 PNC = 36; physical_pages = 37
    assert pag["total_sheets"] == 1 + 1 + 1 + 2 + 31
    assert pag["physical_pages"] == 37
    assert pag["sheets"][0]["form_type"] == "BIA" and pag["sheets"][0]["sheet_no"] == 0
    assert pag["sheets"][1]["form_type"] == "BVCN" and pag["sheets"][1]["sheet_no"] == 1
    # OP#1 is sheet 06, OP#2 spans sheets 07-08
    assert pag["op_sheet_ref"][1] == "06"
    assert pag["op_sheet_ref"][2] == "07-08"
    ptt_sheets = [s for s in pag["sheets"] if s["form_type"] == "PTT"]
    assert len(ptt_sheets[0]["data"]["rows"]) == 23
    assert len(ptt_sheets[1]["data"]["rows"]) == 7
    assert "(Tờ 2/2)" in ptt_sheets[1]["data"]["tieu_de"]


def test_gap3_sketch_composer_dxf_1to1():
    with tempfile.TemporaryDirectory() as td:
        mock_dir = Path(td) / "mock"
        generate_mock_pilot(mock_dir)
        dxf_shaft = mock_dir / "parts" / "01_Truc_chinh" / "geometry_1to1.dxf"
        res = compose_operation_sketch(
            dxf_shaft,
            machined_selectors=[
                {"type": "side", "side": "right"},
                {"type": "norm_bbox", "xmin": 0.35, "xmax": 1.0, "ymin": 0.0, "ymax": 1.0},
            ],
            fixture_placements=[
                {"block": "STV_GA_MAM_CAP_3_CHAU", "anchor": "top_left", "dx": 4.0, "dy": 0.0},
                {"block": "STV_GA_LUC_KEP_W", "anchor": "top_left", "dx": 10.0, "dy": 0.0},
                {"block": "STV_GA_CHAY_DAO_S", "anchor": "bottom_right", "dx": -6.0, "dy": -8.0},
            ],
            op_dimensions=[
                {"mode": "overall_length"},
                {"mode": "overall_height"},
            ],
            show_stock_allowance_mm=1.5,
        )
        assert res["total_primitives"] >= 5
        assert res["machined_primitives"] >= 3
        assert len(res["sketch_inserts"]) == 3
        # Part box strictly inside sketch_zone [22, 74, 154.5, 166]
        pb = res["part_box_on_sheet"]
        assert 22.0 <= pb[0] < pb[2] <= 154.5
        assert 74.0 <= pb[1] < pb[3] <= 166.0
        assert any(e.get("layer") == "Be mat gia cong" for e in res["sketch_entities"])
        assert any(e.get("type") == "linear_dimension" and e.get("measure_factor") == res["measure_factor"] for e in res["sketch_entities"])


def test_gap4_bridge_inventor_classifiers_and_ini():
    ini_txt = DEFAULT_INI.read_text(encoding="utf-8")
    assert "SPACE=Model" in ini_txt
    assert "SCALING=Base View Scale - Model Space" in ini_txt
    assert "ALL SHEETS=No" in ini_txt
    assert "MODEL GEOMETRY ONLY=Yes" in ini_txt
    assert "UNITS=Millimeter" in ini_txt

    assert classify_sheet_type("Sheet 55 BK - Cum 02.02.01") == "BK"
    assert classify_sheet_type("Sheet 56 BL - Cum 02.02.01") == "BL"
    assert classify_sheet_type("19.TB.02.02.01.01 - Truc chinh") == "BVCT"
    assert classify_sheet_type("Mach dieu khien PCB") == "PCB"
    assert classify_bom_item("19.TB.02.02.01.00", "Cụm cố định") == "BL"
    assert classify_bom_item("TC", "Bu lông chìm M5x15 DIN 7991") == "TC"
    assert classify_bom_item("19.TB.02.02.01.01", "Trục chính") == "BVCT"


def test_gap5_capp_engine_stock_cutting_excel():
    st_shaft = compute_stock_and_allowance({
        "part_family": "01_shaft_bushing_turning",
        "material": {"name": "Thép C45 TCVN 1766-75", "group": "carbon_steel"},
        "bbox_mm": [12.0, 12.0, 42.0],
        "mass_kg": 0.032,
    })
    assert st_shaft["form"] == "round_bar"
    assert st_shaft["d_stock_mm"] == 16.0
    assert st_shaft["gross_mass_kg"] > 0.032
    assert 0.0 < st_shaft["utilization_ratio"] < 1.0

    cp_turn = compute_turning_step(16.0, 42.0, 2.0, "carbon_steel", is_finish=False, max_rpm=1600)
    assert cp_turn["n_rpm"] <= 1600
    assert cp_turn["tm_min"] > 0
    cp_mill = compute_milling_step(10.0, 90.0, 2.0, "aluminum", is_finish=False, max_rpm=8000)
    assert cp_mill["n_rpm"] <= 8000
    assert cp_mill["f_mm_rev_or_min"] > 100

    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        dossier = {
            "code": "19.TB.02.02.01.02",
            "name": "Đế nhôm",
            "material": "Nhôm 6061 TCVN 5910-1995",
            "mass_kg": 0.012,
            "bbox_mm": [4.0, 26.0, 45.0],
        }
        plan = scaffold_qtcn_plan(dossier, parent_product_code="19.TB.02.02.01.00")
        res = run_capp_pipeline(plan, p / "out")
        assert Path(res["excel_xlsx"]).is_file()
        assert Path(res["gate1_md"]).is_file()
        assert Path(res["plan_json"]).is_file()
        assert res["totals"]["total_hours_per_unit"] > 0
        # Also verify multi-sheet booklet compilation
        bk = compile_paginated_booklet(plan, p / "specs", combined=True)
        assert bk["total_sheets"] >= 8
        assert Path(bk["lo_txt"]).is_file()


def test_gap6_knowledge_6_families():
    fams = load_all_families()
    assert len(fams) == 6
    assert classify_part_family({"name": "Trục chính", "material": "Thép C45"}) == "01_shaft_bushing_turning"
    assert classify_part_family({"name": "Đế nhôm", "material": "Nhôm 6061"}) == "02_plate_base_milling"
    assert classify_part_family({"name": "Khung hàn chân đế", "material": "Thép CT38"}) == "03_frame_welded_housing"
    assert classify_part_family({"name": "Thanh u chấn gấp", "material": "SUS 304"}) == "04_sheet_metal"
    assert classify_part_family({"name": "Bạc nhựa POM", "material": "Nhựa POM"}) == "05_polymer_elastomer"
    assert classify_part_family({"name": "Đệm cao su", "material": "Cao su NBR"}) == "05_polymer_elastomer"
    assert classify_part_family({"sheet_type": "BL", "name": "Cụm cố định máy tính"}) == "06_mechanical_assembly"
