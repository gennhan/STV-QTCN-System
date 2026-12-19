# -*- coding: utf-8 -*-
"""Bo unit test offline toan dien Chang 4 (chay tren qtcn_py):
Kiem chung toan bo quy chuan V1 -> V4 da chot tu Pilot 02.02.01:
  1. Trang bia chu thang dung 'To bia QT', QDC co tieu de phu + ten chi tiet, SDQT bat buoc, PTT dinh muc thuan so.
  2. Cot Ngay trong khung ten duoc dien dong bo tu khung ten Inventor ('12/2026').
  3. Tinh dong sketch_zone / steps_zone de toi da hoa ty le hinh ve va giu khoang ho duoi 'HINH VE'.
  4. Thu gon khoang trong hinh chieu truc giao, sinh day du duong tam TCVN ('Duong tam'), bo goc bo R2.
  5. Tu dong gan tien to Ø + dung sai truc/lo (fit H7/g6 & sai lech upper/lower) khi co trong dossier Inventor.
  6. Bo phan loai 3 cap QTCN cho toan du an (Cap 1 Tong lap, Cap 2 Cum .00, Cap 3 Chi tiet).
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import ezdxf

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.qtcn_frame_builder import (
    compile_paginated_booklet,
    compute_pnc_zones,
    load_configs,
)
from scripts.build_project_3tier_map import classify_tier, parse_sheet_code_and_name
from sketch_composer.composer import compose_operation_sketch


def _make_two_view_shaft_dxf(path: Path) -> Path:
    """Tao DXF 1:1 co 2 hinh chieu truc (hinh tron Ø20 + lo Ø8,1 va hinh chieu canh 20x35 co bac 16, cach xa 60 mm)."""
    doc = ezdxf.new("R2018")
    doc.header["$INSUNITS"] = 4
    msp = doc.modelspace()
    # Top-left view: circular boss Ø20 + inner hole Ø8.1 + tiny R2 corner fillet
    msp.add_circle((20.0, 100.0), radius=10.0, dxfattribs={"layer": "Net dam"})
    msp.add_circle((20.0, 100.0), radius=4.05, dxfattribs={"layer": "Net dam"})
    msp.add_arc((28.0, 108.0), radius=2.0, start_angle=0.0, end_angle=90.0, dxfattribs={"layer": "Net dam"})
    # Bottom-left view: vertically aligned shaft 20x35 separated by HUGE 55 mm empty gap!
    # x: 10..30 (center x=20), y: 0..35, with horizontal step at y=16
    msp.add_lwpolyline([(10.0, 0.0), (30.0, 0.0), (30.0, 35.0), (10.0, 35.0)], close=True, dxfattribs={"layer": "Net dam"})
    msp.add_line((10.0, 16.0), (30.0, 16.0), dxfattribs={"layer": "Net dam"})
    doc.saveas(str(path))
    return path


def test_bia_qdc_sdqt_ptt_and_footer_dates(tmp_path: Path):
    plan = {
        "schema": "qtcn_plan/1.0",
        "document_type": "manufacture_part",
        "metadata": {
            "don_vi": "Trung tâm Công nghệ",
            "bo_phan": "PCN",
            "nam": 2026,
            "ngay_ky": "12/2026",
            "ky_hieu_qtcn": "TEST.01.01 QT",
            "ky_hieu_sp": "TEST.01.00",
            "include_cover": True,
            "include_general_rules": True,
        },
        "part_info": {
            "name": "Trục kiểm thử",
            "code": "TEST.01.01",
            "parent_assembly_code": "TEST.01.00",
            "material": {"name": "Nhôm 6061 TCVN 5910-1995", "group": "aluminum"},
        },
        "operations": [
            {
                "op_no": 1, "name": "Tiện tinh", "op_type": "turning", "form_type": "PNC",
                "machine": {"name": "Máy tiện", "code": "T616"},
                "time_norm": {"total_hours_per_unit": 0.25, "display_text": "0,25 giờ/sp"},
                "steps": [{"step_no": 1, "description": "Tiện trụ ngoài Ø20."}],
                "tech_requirements": ["1. Đạt Ø20 g6."],
                "materials_list": [], "equipment_list": [],
            },
            {
                "op_no": 2, "name": "Kiểm tra sản phẩm", "op_type": "inspection", "form_type": "PNC",
                "machine": {"name": "Thước cặp", "code": "1/20"},
                "time_norm": {"total_hours_per_unit": 0.12, "display_text": "0,12 giờ/sp"},
                "steps": [{"step_no": 1, "description": "Kiểm tra 100%."}],
                "tech_requirements": ["1. Đạt bản vẽ."],
                "materials_list": [], "equipment_list": [],
            },
        ],
    }
    res = compile_paginated_booklet(plan, tmp_path, combined=True)
    # V6: BIA (sheet 0, excluded from So to) + 1 BVCN (01) + 1 QDC (02) + 1 SDQT (03) + 1 PTT (04) + 2 PNC (05-06)
    assert res["total_sheets"] == 6
    assert res["physical_pages"] == 7
    spec = json.loads(Path(res["specs"][0]).read_text(encoding="utf-8"))
    texts = [e for e in spec["entities"] if e.get("type") == "text"]
    mtexts = [e for e in spec["entities"] if e.get("type") == "mtext"]

    # 1) BIA uses upright 'To bia QT' style and shows So to: 06 (excluding BIA)
    bia_texts = [e for e in texts if e.get("text_style") == "To bia QT"]
    assert len(bia_texts) >= 6
    assert any(e.get("text") == "Số tờ: 06" for e in bia_texts)

    # 1b) BVCN sits right after BIA at x=[297..594] with To so: 01
    bvcn_texts = [e["text"] for e in texts if 297.0 <= e["point"][0] < 594.0]
    assert "BẢN VẼ CÔNG NGHỆ" in bvcn_texts
    assert "Tờ số: 01" in bvcn_texts

    # 2) QDC has sub-header & dynamic part name (To so: 02)
    assert any(e.get("text") == "QUY ĐỊNH CHUNG VỀ KỸ THUẬT VÀ AN TOÀN" for e in texts)
    assert any("Trục kiểm thử" in e.get("text", "") for e in mtexts)

    # 3) SDQT exists with flowchart title & solid arrow hatches (To so: 03)
    assert any(e.get("text") == "SƠ ĐỒ QUÁ TRÌNH CÔNG NGHỆ" for e in texts)
    assert any(e.get("type") == "hatch" for e in spec["entities"])

    # 4) PTT Dinh muc shows pure numeric '0,25' / '0,12' (no 'giờ/sp'), at index 4 (x = 4*297..5*297)
    ptt_x0, ptt_x1 = 4 * 297.0, 5 * 297.0
    ptt_texts = [e["text"] for e in texts if ptt_x0 <= e["point"][0] < ptt_x1]
    assert "0,25" in ptt_texts and "0,12" in ptt_texts
    assert not any("giờ/sp" in t for t in ptt_texts)

    # 5) Footer Ngay column filled with '12/2026' on all 6 non-cover sheets * 4 rows = 24
    date_entries = [e for e in texts if e.get("text") == "12/2026"]
    assert len(date_entries) == 24


def test_dynamic_pnc_zones_and_top_clearance():
    khung, _ = load_configs()
    sk_short, st_short = compute_pnc_zones(["Bước 1: Kiểm tra 100%."], khung)
    sk_long, st_long = compute_pnc_zones([f"Bước {i}: Nội dung rất dài " + "abc " * 25 for i in range(1, 5)], khung)
    assert sk_short[3] <= 163.5  # Breathing room below HINH VE at y=168.5
    assert (sk_short[3] - sk_short[1]) > (sk_long[3] - sk_long[1])
    assert st_short[3] >= 50.0 and st_long[3] <= 76.5


def test_composer_compaction_centerlines_and_iso_tolerances(tmp_path: Path):
    dxf_p = _make_two_view_shaft_dxf(tmp_path / "shaft_2view.dxf")
    dossier_dims = [
        {"text": "Ø20", "formatted_text": "Ø<DimensionValue/>", "model_value_mm": 20.0, "shaft_tolerance": "g6"},
        {"text": "Ø8,1", "formatted_text": "Ø<DimensionValue/>", "model_value_mm": 8.1, "hole_tolerance": "H7"},
        {"text": "35", "formatted_text": "<DimensionValue/>", "model_value_mm": 35.0},
        {"text": "16", "formatted_text": "<DimensionValue/>", "model_value_mm": 16.0, "tol_upper_mm": 0.05, "tol_lower_mm": -0.02},
    ]
    sk_compact = compose_operation_sketch(
        dxf_p,
        auto_overall_dims=True,
        compact_views=True,
        auto_centerlines=True,
        auto_feature_dims=True,
        max_feature_dims=2,
        dossier_dims=dossier_dims,
    )
    sk_raw = compose_operation_sketch(
        dxf_p,
        auto_overall_dims=True,
        compact_views=False,
        auto_centerlines=False,
        auto_feature_dims=False,
    )
    # Compaction dramatically enlarges drawing scale (eliminating 55mm empty gap)
    assert sk_compact["scale"] > sk_raw["scale"] * 1.4

    ents = sk_compact["sketch_entities"]
    # Must generate centerlines: circle crosshair (H+V) + projected vertical shaft axis
    cl_lines = [e for e in ents if e.get("layer") == "Duong tam"]
    assert len(cl_lines) >= 2

    # Must emit diameter_dimension with ISO fit 'H7' on hole Ø8.1
    diam_dims = [e for e in ents if e.get("type") == "diameter_dimension"]
    assert len(diam_dims) == 1
    assert diam_dims[0].get("fit") == "H7"

    # Must propagate shaft fit 'g6' on Ø20 and numeric tolerance on step 16
    lin_dims = [e for e in ents if e.get("type") == "linear_dimension"]
    assert any(d.get("fit") == "g6" and "Ø" in str(d.get("text", "")) for d in lin_dims)
    assert any(d.get("tolerance") == {"upper": 0.05, "lower": -0.02} for d in lin_dims)


def test_3tier_classifier():
    c1, _ = parse_sheet_code_and_name("25.TB-MP-HLCTĐK.00.00.00.00 BL - Thiết bị MP:3")
    t1, _, _ = classify_tier(c1, "BL", "BVL-3D.iam")
    assert t1 == 1

    c2, _ = parse_sheet_code_and_name("19.TB-MP-HLCTĐK.02.02.01.00 - Cụm cố định máy tính:42")
    t2, _, _ = classify_tier(c2, "BL", "Cum.iam")
    assert t2 == 2

    c3, _ = parse_sheet_code_and_name("19.TB-MP-HLCTĐK.02.02.01.01 - Trục chính:43")
    t3, _, _ = classify_tier(c3, "BVCT", "Truc.ipt")
    assert t3 == 3


def test_agency_profile_cascade_and_cover_header(tmp_path: Path):
    from scripts.agency_profile import apply_agency_to_plan, parse_name_txt, resolve_agency_profile

    # 1) Plain 2-line Name.txt auto-derives header cells
    p_plain = tmp_path / "plain"
    p_plain.mkdir()
    (p_plain / "Name.txt").write_text("HỌC VIỆN KỸ THUẬT QUÂN SỰ\nTRUNG TÂM CÔNG NGHỆ\n", encoding="utf-8")
    parsed = parse_name_txt(p_plain / "Name.txt")
    assert parsed["don_vi_line_1"] == "HỌC VIỆN KỸ THUẬT QUÂN SỰ"
    assert parsed["don_vi_line_2"] == "TRUNG TÂM CÔNG NGHỆ"
    assert parsed["don_vi"] == "Học viện KTQS"
    assert parsed["bo_phan"] == "TTCN"

    # 2) Key=value Name.txt in project folder overrides global agency.local.json
    p_kv = tmp_path / "kv"
    p_kv.mkdir()
    (p_kv / "Name.txt").write_text(
        "# Ho so don vi du an\n"
        "BIA_DONG_1 = TỔNG CÔNG TY CÔNG NGHIỆP QUỐC PHÒNG\n"
        "BIA_DONG_2 = NHÀ MÁY CƠ KHÍ Z111\n"
        "DON_VI = Nhà máy Z111\n"
        "BO_PHAN = Phòng Công nghệ\n",
        encoding="utf-8-sig",
    )
    prof_kv = resolve_agency_profile(project_dir=p_kv)
    assert prof_kv["don_vi_line_1"] == "TỔNG CÔNG TY CÔNG NGHIỆP QUỐC PHÒNG"
    assert prof_kv["don_vi_line_2"] == "NHÀ MÁY CƠ KHÍ Z111"
    assert prof_kv["don_vi"] == "Nhà máy Z111"
    assert prof_kv["bo_phan"] == "Phòng Công nghệ"
    assert prof_kv["source_trace"]["don_vi"] == "project:Name.txt"

    # 3) inventor_first mode reads 1-line KTM org and combines with global sub-unit
    prof_inv = resolve_agency_profile(inventor_org=["HỌC VIỆN KỸ THUẬT QUÂN SỰ"], mode="inventor_first")
    assert prof_inv["don_vi_line_1"] == "HỌC VIỆN KỸ THUẬT QUÂN SỰ"
    assert prof_inv["don_vi_line_2"] == "TRUNG TÂM CÔNG NGHỆ"
    assert prof_inv["don_vi"] == "Học viện KTQS"
    assert prof_inv["bo_phan"] == "TTCN"
    assert prof_inv["source_trace"]["don_vi_line_1"] == "inventor_titleblock"

    # 4) End-to-end compile_paginated_booklet writes resolved unit to BIA and every header
    plan = {
        "schema": "qtcn_plan/1.0",
        "document_type": "manufacture_part",
        "metadata": {"nam": "2026", "ngay_ky": "12/2026", "include_cover": True, "include_general_rules": True, "include_process_diagram": True},
        "part_info": {"code": "TEST.ORG.01", "name": "Trục thử", "material": {"name": "Thép 45"}},
        "operations": [{"op_no": 1, "name": "Tiện tinh", "form_type": "PNC", "steps": [{"step_no": 1, "description": "Tiện Ø20."}], "time_norm": {"total_hours_per_unit": 0.2}}],
    }
    apply_agency_to_plan(plan, project_dir=p_kv)
    out = compile_paginated_booklet(plan, tmp_path / "out", combined=True)
    spec = json.loads(Path(out["specs"][0]).read_text(encoding="utf-8"))
    txts = [e["text"] for e in spec["entities"] if e.get("type") == "text"]
    assert "TỔNG CÔNG TY CÔNG NGHIỆP QUỐC PHÒNG" in txts
    assert "NHÀ MÁY CƠ KHÍ Z111" in txts
    assert txts.count("Đơn vị: Nhà máy Z111") == 5  # BVCN + QDC + SDQT + PTT + 1 PNC
    assert txts.count("Bộ phận: Phòng Công nghệ") == 5

    # 5) Multi-profile [SECTION] Name.txt (default MAC_DINH + explicit profile_name selection)
    p_sec = tmp_path / "sec"
    p_sec.mkdir()
    (p_sec / "Name.txt").write_text(
        "MAC_DINH = HVKTQS\n\n"
        "[TTCN]\n"
        "BIA_DONG_1 = TRUNG TÂM CÔNG NGHỆ\n"
        "BIA_DONG_2 = PHÒNG CÔNG NGHỆ\n"
        "DON_VI = Trung tâm Công nghệ\n"
        "BO_PHAN = PCN\n\n"
        "[HVKTQS]\n"
        "BIA_DONG_1 = HỌC VIỆN KỸ THUẬT QUÂN SỰ\n"
        "BIA_DONG_2 = TRUNG TÂM CÔNG NGHỆ\n"
        "DON_VI = Học viện KTQS\n"
        "BO_PHAN = TTCN\n",
        encoding="utf-8",
    )
    prof_def = resolve_agency_profile(project_dir=p_sec)
    assert prof_def["don_vi"] == "Học viện KTQS" and prof_def["bo_phan"] == "TTCN"
    assert "Name.txt[HVKTQS]" in prof_def["source_trace"]["don_vi"]
    prof_pick = resolve_agency_profile(project_dir=p_sec, profile_name="ttcn")
    assert prof_pick["don_vi"] == "Trung tâm Công nghệ" and prof_pick["bo_phan"] == "PCN"
    # Verify root Name.txt [Z111] selection works end-to-end via compile_paginated_booklet(..., agency_profile="Z111")
    plan2 = {
        "schema": "qtcn_plan/1.0",
        "document_type": "assembly",
        "metadata": {"nam": "2026", "ngay_ky": "12/2026", "ky_hieu_qtcn": "25.TEST.00 QTLR"},
        "part_info": {"code": "25.TEST.00", "name": "Cụm thử", "material": {"name": "Theo bảng kê"}},
        "operations": [{"op_no": 1, "name": "Lắp ráp", "form_type": "PLR", "steps": [{"step_no": 1, "description": "Bước A."}, {"step_no": 2, "description": "Bước B."}], "time_norm": {"total_hours_per_unit": 0.5}}],
    }
    out2 = compile_paginated_booklet(plan2, tmp_path / "out2", combined=True, agency_profile="Z111")
    sp2 = json.loads(Path(out2["specs"][0]).read_text(encoding="utf-8"))
    txts2 = [e["text"] for e in sp2["entities"] if e.get("type") == "text"]
    assert "NHÀ MÁY CƠ KHÍ Z111" in txts2
    assert "Ký hiệu: 25.TEST.00 QT" in txts2  # QTLR normalized -> QT
    assert "TÊN SẢN PHẨM: CỤM THỬ" in txts2  # Tier 1 assembly cover prefix
    assert any("Đơn vị: Nhà máy Z111" == t for t in txts2)
