# -*- coding: utf-8 -*-
"""Chang 3: Lap phuong an cong nghe (qtcn_plan/1.0) cho TRON BO 7 ho so Cum Pilot 02.02.01
bam sat 100% trinh tu, thuat ngu, thiet bi va cach tach NC cua Mau QTCN 1.dwg:
- Nhom 6061 tien/phay: hoc theo mau 09TL.B72-VTD9C415.010.001 / 030.001 / 000.001
- Nhua POM: hoc theo mau 09TL.B72-VTD9C415.040.001 (Nhua POM den - khong son)
- Cao su: hoc theo mau 09TL.B72-VTD9C415.000.006 (khong son)
- Lap rap: hoc theo mau 19.TBCVD-V04.00.00 (4 NC: Chuan bi -> Lap rap -> Kiem tra -> Bao quan)
Chay tren agy_py de tinh phoi, che do cat, phan trang va xuat Excel dinh muc.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from capp_engine.pipeline import run_capp_pipeline

INV_DIR = ROOT / "workspace" / "02.02.01" / "01_from_inventor"
PLAN_DIR = ROOT / "workspace" / "02.02.01" / "02_qtcn_plan"
PARENT_CODE = "19.TB-MP-HLCTĐK.02.02.01.00"
PRODUCT_CODE = "25.TB-MP-HLCTĐK.00.00.00.00"


def _load_dossier(slug: str) -> dict[str, Any]:
    p = INV_DIR / "parts" / slug / "dossier.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["dossier_path"] = str(p.relative_to(ROOT))
    return d


def _op(op_no: int, name: str, op_type: str, machine_name: str, machine_code: str,
        steps: list[str], equipment: list[tuple[str, str, str]],
        tech_reqs: list[str], workplace: str = "PX Cơ khí",
        form_type: str = "PNC", sketch_req: bool = False,
        materials: list[tuple[str, str, str]] | None = None,
        dof: int = 0, fixture_blocks: list[str] | None = None) -> dict[str, Any]:
    return {
        "op_no": op_no,
        "name": name,
        "op_type": op_type,
        "form_type": form_type,
        "workplace": workplace,
        "worker_grade": "5/7",
        "scrap_rate_limit": "0%",
        "cn_inspection": "100%",
        "kcs_inspection": "100%",
        "machine": {"name": machine_name, "code": machine_code},
        "setup_datum": {
            "description": steps[0] if sketch_req and steps else "",
            "dof_restricted": dof,
            "fixture_symbols": [{"block": b, "target_ref": "auto", "rotation_deg": 0.0, "scale": 1.0} for b in (fixture_blocks or [])],
        },
        "sketch": {"required": sketch_req, "view_name": "front", "machined_feature_ids": [], "op_dimensions": []},
        "steps": [{"step_no": i + 1, "description": s} for i, s in enumerate(steps)],
        "tech_requirements": tech_reqs,
        "materials_list": [{"ten": a, "ky_hieu": b, "so_luong": c} for a, b, c in (materials or [])],
        "equipment_list": [{"ten": a, "ky_hieu": b, "so_luong": c} for a, b, c in equipment],
    }


def _op_inspect(op_no: int, code: str, extra_desc: str = "", workplace: str = "KCS", form_type: str = "PNC") -> dict[str, Any]:
    return _op(
        op_no, "Kiểm tra sản phẩm", "inspection", "Thước cặp", "1/20",
        [f"Kiểm tra 100% kích thước, độ nhám và ngoại quan theo bản vẽ {code}." + (f" {extra_desc}" if extra_desc else "")],
        [("Thước cặp", "1/20", "1"), ("Dưỡng kiểm tra", "", "1")],
        [f"1. 100% sản phẩm đạt yêu cầu kỹ thuật bản vẽ {code}."],
        workplace=workplace, form_type=form_type, sketch_req=True,
    )


def _op_pack(op_no: int, form_type: str = "PNC") -> dict[str, Any]:
    return _op(
        op_no, "Bảo quản, nhập kho", "packing_storage", "Nilong bọc sản phẩm", "",
        ["Vệ sinh sạch bề mặt, bọc nilon bảo vệ chống xước, dán nhãn ký hiệu và nhập kho."],
        [("Nilong bọc sản phẩm", "", "Đủ")],
        ["1. Sản phẩm được bao gói sạch sẽ, không trầy xước, ghi đủ ký hiệu."],
        workplace="Kho", form_type=form_type,
    )


def build_truc_chinh_plan() -> dict[str, Any]:
    """Hoc theo mau 09TL.B72-VTD9C415.030.001 (Nhom 6061 tien + phay tinh)."""
    d = _load_dossier("043_19.TB-MP-HLCTĐK.02.02.01.01")
    return {
        "schema": "qtcn_plan/1.0", "document_type": "manufacture_part",
        "approval_gate_1": {"status": "approved", "notes": "Ap dung chuan Mau QTCN 1; vat lieu Nhom 6061; giu cong doan son xanh quan su."},
        "metadata": {
            "don_vi": "Trung tâm Công nghệ", "bo_phan": "PCN", "nam": 2026, "ngay_ky": "12/2026",
            "ky_hieu_qtcn": f"{d['code']} QT", "ky_hieu_sp": PARENT_CODE,
            "include_cover": True, "include_general_rules": True,
            "source_dossier": d["dossier_path"], "source_dxf_1to1": d["dxf_1to1"],
        },
        "part_info": {
            "name": "Trục chính", "code": d["code"], "parent_assembly_code": PARENT_CODE,
            "quantity_per_product": 1, "batch_size": 10,
            "part_family": "01_shaft_bushing_turning",
            "material": {"name": "Nhôm 6061 TCVN 5910-1995", "group": "aluminum", "evidence_level": "known"},
            "mass_kg": d["mass_kg"], "bbox_mm": d["bbox_mm"],
            "stock": {
                "form": "round_bar", "dimensions_mm": "Ø20×40", "d_stock_mm": 20.0, "l_stock_mm": 40.0,
                "gross_mass_kg": 0.0339, "utilization_ratio": 0.081,
                "allowance_note": "[KN] Phôi tròn Nhôm 6061 Ø20×40 (đủ bao tai nhô 14,8 mm + lượng dư kẹp và khỏa mặt).",
                "evidence_level": "inferred",
            },
        },
        "operations": [
            _op(1, "Chuẩn bị phôi", "stock_prep", "Thước cặp", "1/20",
                ["Kiểm tra mác vật liệu Nhôm 6061, bề mặt phôi không rỗ nứt.",
                 "Cắt phôi tròn kích thước Ø20×40 mm, làm sạch ba via đầu cắt."],
                [("Thước cặp", "1/20", "1"), ("Máy cưa vòng", "", "1")],
                ["1. Đảm bảo đúng mác Nhôm 6061 và kích thước phôi Ø20×40 mm."],
                materials=[("Phôi nhôm tròn 6061", "Ø20×40", "1")]),
            _op(2, "Tiện khỏa mặt", "turning", "Máy tiện", "T616",
                ["Gá kẹp phôi trên mâm cặp 3 chấu tự định tâm (khử 4 bậc tự do), rà đồng tâm <= 0,05 mm.",
                 "Tiện khỏa mặt đầu làm mặt chuẩn dài."],
                [("Máy tiện", "T616", "1"), ("Mâm cặp 3 chấu", "Ø160", "1"), ("Dao tiện mặt đầu", "", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Tiện mặt đầu phẳng, vuông góc đường tâm, nhám Rz 20."],
                sketch_req=True, dof=4),
            _op(3, "Tiện tinh", "turning", "Máy tiện", "T616",
                ["Giữ nguyên gá kẹp trên mâm cặp 3 chấu, tiện thô và tiện tinh đoạn trụ ngoài Ø12 dài 16 mm, vát mép cạnh sắc.",
                 "Khoan mồi và khoan lỗ tâm Ø4,1 suốt (hoặc theo chiều sâu bản vẽ)."],
                [("Máy tiện", "T616", "1"), ("Mâm cặp 3 chấu", "Ø160", "1"), ("Dao tiện ngoài", "", "1"), ("Mũi khoan", "Ø4,1", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Tiện đạt đường kính Ø12, dài 16 mm, lỗ Ø4,1; nhám Rz 20.",
                 "2. Dung sai các kích thước còn lại cấp 12 theo TCVN 2263-1:2007-mk."],
                sketch_req=True, dof=4),
            _op(4, "Tiện cắt đứt", "turning", "Máy tiện", "T616",
                ["Tiện cắt đứt phôi đạt chiều dài dự phòng 36 mm (để dư 1 mm khỏa tinh trên máy phay)."],
                [("Máy tiện", "T616", "1"), ("Dao cắt đứt", "", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Cắt đứt gọn, không gãy lẹm vào phần thân trụ."],
                sketch_req=True, dof=4),
            _op(5, "Phay tinh", "milling", "Máy phay", "VMC-850",
                ["Gá định vị phần trụ Ø12 trên khối V / đồ gá chuyên dùng, kẹp chặt bằng lực kẹp W (khử 6 bậc tự do).",
                 "Phay mặt đầu trên đạt tổng chiều dài 35 mm và bậc vát 10 mm.",
                 "Phay thô và phay tinh biên dạng tai nhô 2,8 mm (tổng 14,8 mm, vị trí cao 28 đến 33 mm)."],
                [("Máy phay", "VMC-850", "1"), ("Ê tô chính xác + Khối V", "", "1"), ("Dao phay ngón", "Ø6", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đạt kích thước 14,8 mm, dài 35 mm, bậc 10 mm, tai 2,8 mm (28..33 mm), nhám Rz 20."],
                sketch_req=True, dof=6),
            _op(6, "Nguội sửa bavia", "deburring", "Dụng cụ nguội", "",
                ["Làm cùn cạnh sắc, nguội sửa sạch ba via biên dạng tai nhô và miệng lỗ Ø4,1."],
                [("Dụng cụ nguội", "", "1"), ("Súng hơi xịt", "", "1")],
                ["1. Không còn cạnh sắc, ba via gây kẹt khi lắp với bạc nhựa POM."]),
            _op(7, "Sơn sản phẩm", "surface_treatment", "Thiết bị phun sơn", "",
                ["Tẩy dầu mỡ, che chắn kỹ mặt trụ dẫn hướng Ø12 và lỗ Ø4,1.",
                 "Phun sơn 2 lớp 2 thành phần màu xanh quân sự, sấy khô đạt độ bám dính."],
                [("Thiết bị phun sơn", "", "1")],
                ["1. Lớp sơn đều màu xanh quân sự, không chảy giọt, không phủ lên mặt trượt Ø12."],
                workplace="PX Sơn", materials=[("Sơn 2 thành phần", "Xanh quân sự", "Đủ")]),
            _op_inspect(8, d["code"], "Kiểm tra Ø12, 14,8, 35, Ø4,1 và lớp sơn."),
            _op_pack(9),
        ],
    }


def build_de_nhom_plan() -> dict[str, Any]:
    """Hoc theo mau 09TL.B72-VTD9C415.000.001 (Nhom 6061 tam: Chuan bi -> Phay bao -> Phay ranh/lo -> Bavia -> Son -> Kiem tra -> Nhap kho)."""
    d = _load_dossier("044_19.TB-MP-HLCTĐK.02.02.01.02")
    return {
        "schema": "qtcn_plan/1.0", "document_type": "manufacture_part",
        "approval_gate_1": {"status": "approved", "notes": "Ap dung chuan Mau QTCN 1; vat lieu Hop kim nhom 6061-T651."},
        "metadata": {
            "don_vi": "Trung tâm Công nghệ", "bo_phan": "PCN", "nam": 2026, "ngay_ky": "12/2026",
            "ky_hieu_qtcn": f"{d['code']} QT", "ky_hieu_sp": PARENT_CODE,
            "include_cover": True, "include_general_rules": True,
            "source_dossier": d["dossier_path"], "source_dxf_1to1": d["dxf_1to1"],
        },
        "part_info": {
            "name": "Đế nhôm", "code": d["code"], "parent_assembly_code": PARENT_CODE,
            "quantity_per_product": 1, "batch_size": 10,
            "part_family": "02_plate_base_milling",
            "material": {"name": "Hợp kim nhôm 6061-T651", "group": "aluminum", "evidence_level": "known"},
            "mass_kg": d["mass_kg"], "bbox_mm": d["bbox_mm"],
            "stock": {
                "form": "plate_sheet", "dimensions_mm": "49×30×4",
                "gross_mass_kg": 0.0159, "utilization_ratio": 0.708,
                "allowance_note": "[KN] Phôi tấm Hợp kim nhôm 6061-T651 dày chuẩn 4 mm (kích thước theo phôi *), dư cắt bao +4 mm.",
                "evidence_level": "inferred",
            },
        },
        "operations": [
            _op(1, "Chuẩn bị phôi", "stock_prep", "Thước cặp", "1/20",
                ["Kiểm tra tấm Hợp kim nhôm 6061-T651 dày chuẩn 4 mm, phẳng không cong vênh.",
                 "Cắt phôi tấm kích thước 49×30×4 mm, tẩy sạch ba via mép cắt."],
                [("Thước cặp", "1/20", "1"), ("Máy cưa vòng", "", "1")],
                ["1. Đảm bảo chiều dày tấm 4 mm (* kích thước theo phôi)."],
                materials=[("Tấm nhôm 6061-T651", "49×30×4", "1")]),
            _op(2, "Phay bao", "milling", "Máy phay", "VMC-850",
                ["Gá định vị mặt đáy (chuẩn A) lên phiến tỳ phẳng, kẹp chặt bằng lực kẹp W (khử 6 bậc tự do).",
                 "Phay thô và phay tinh biên dạng ngoài đạt 26×45 mm, bo 4 góc 4×R2 và vát bậc 24×43 mm."],
                [("Máy phay", "VMC-850", "1"), ("Ê tô chính xác", "", "1"), ("Dao phay ngón", "Ø6", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đạt biên dạng 26×45 mm, 4×R2, nhám Rz 20."],
                sketch_req=True, dof=6),
            _op(3, "Phay rãnh, khoan lỗ", "milling", "Máy phay", "VMC-850",
                ["Gá định vị chuẩn mặt đáy A và 2 cạnh biên chuẩn trên đồ gá phay CNC (khử 6 bậc tự do).",
                 "Khoan mồi, khoan lỗ tâm Ø4,5 đảm bảo độ vuông góc ⊥ 0,02 A.",
                 "Phay 2 rãnh ô van đối xứng và mặt bậc định vị theo tọa độ bản vẽ."],
                [("Máy phay", "VMC-850", "1"), ("Đồ gá phay", "", "1"), ("Mũi khoan", "Ø4,5", "1"), ("Dao phay ngón", "Ø4", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đảm bảo lỗ tâm Ø4,5 vuông góc mặt A trong phạm vi ⊥ 0,02 A.",
                 "2. Đạt đúng tọa độ tâm 13, 22,5 và 2 rãnh ô van, nhám Rz 20."],
                sketch_req=True, dof=6),
            _op(4, "Làm sạch bavia", "deburring", "Dụng cụ nguội", "",
                ["Làm cùn cạnh sắc, cạo sạch ba via chu vi ngoài, 2 rãnh ô van và miệng lỗ Ø4,5."],
                [("Dụng cụ nguội", "", "1"), ("Súng hơi xịt", "", "1")],
                ["1. Không còn cạnh sắc và ba via."]),
            _op(5, "Sơn sản phẩm", "surface_treatment", "Thiết bị phun sơn", "",
                ["Tẩy dầu mỡ, che chắn lỗ tâm Ø4,5; phun sơn 2 lớp 2 thành phần màu xanh quân sự."],
                [("Thiết bị phun sơn", "", "1")],
                ["1. Lớp sơn đều màu xanh quân sự, bám dính tốt."],
                workplace="PX Sơn", materials=[("Sơn 2 thành phần", "Xanh quân sự", "Đủ")]),
            _op_inspect(6, d["code"], "Kiểm tra 26×45×4, lỗ Ø4,5, độ vuông góc 0,02 A."),
            _op_pack(7),
        ],
    }


def build_nap_chan_plan() -> dict[str, Any]:
    """Hoc theo mau 09TL.B72-VTD9C415.030.001 (Nhom 6061 tien tron xoay: Phoi -> Tien khoa mat -> Tien tinh -> Tien cat dut -> Bavia -> Son -> Kiem tra -> Nhap kho)."""
    d = _load_dossier("045_19.TB-MP-HLCTĐK.02.02.01.03")
    return {
        "schema": "qtcn_plan/1.0", "document_type": "manufacture_part",
        "approval_gate_1": {"status": "approved", "notes": "Ap dung chuan Mau QTCN 1; vat lieu Nhom 6061."},
        "metadata": {
            "don_vi": "Trung tâm Công nghệ", "bo_phan": "PCN", "nam": 2026, "ngay_ky": "12/2026",
            "ky_hieu_qtcn": f"{d['code']} QT", "ky_hieu_sp": PARENT_CODE,
            "include_cover": True, "include_general_rules": True,
            "source_dossier": d["dossier_path"], "source_dxf_1to1": d["dxf_1to1"],
        },
        "part_info": {
            "name": "Nắp chặn", "code": d["code"], "parent_assembly_code": PARENT_CODE,
            "quantity_per_product": 1, "batch_size": 10,
            "part_family": "01_shaft_bushing_turning",
            "material": {"name": "Nhôm 6061 TCVN 5910-1995", "group": "aluminum", "evidence_level": "known"},
            "mass_kg": d["mass_kg"], "bbox_mm": d["bbox_mm"],
            "stock": {
                "form": "round_bar", "dimensions_mm": "Ø20×15", "d_stock_mm": 20.0, "l_stock_mm": 15.0,
                "gross_mass_kg": 0.0127, "utilization_ratio": 0.043,
                "allowance_note": "[KN] Phôi tròn Nhôm 6061 Ø20×15 (hoặc tiện liên hoàn từ thanh Ø20).",
                "evidence_level": "inferred",
            },
        },
        "operations": [
            _op(1, "Chuẩn bị phôi", "stock_prep", "Thước cặp", "1/20",
                ["Kiểm tra thanh tròn Nhôm 6061 Ø20, cắt phôi Ø20×15 mm."],
                [("Thước cặp", "1/20", "1"), ("Máy cưa vòng", "", "1")],
                ["1. Đúng mác Nhôm 6061."], materials=[("Phôi nhôm tròn 6061", "Ø20×15", "1")]),
            _op(2, "Tiện khỏa mặt", "turning", "Máy tiện", "T616",
                ["Gá kẹp phôi trên mâm cặp 3 chấu (khử 4 bậc tự do), tiện khỏa mặt đầu làm mặt chuẩn."],
                [("Máy tiện", "T616", "1"), ("Mâm cặp 3 chấu", "Ø160", "1"), ("Dao tiện mặt đầu", "", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Mặt đầu phẳng, vuông góc đường tâm, nhám Rz 20."], sketch_req=True, dof=4),
            _op(3, "Tiện tinh", "turning", "Máy tiện", "T616",
                ["Tiện thô và tinh trụ ngoài Ø16, tiện bậc kích thước 13,2 và 2,8 mm, vát mép.",
                 "Khoan mồi và khoan lỗ tâm Ø5,3 đảm bảo độ đồng tâm 0,02 A."],
                [("Máy tiện", "T616", "1"), ("Dao tiện ngoài", "", "1"), ("Mũi khoan", "Ø5,3", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đạt Ø16, bậc 13,2, lỗ Ø5,3, độ đồng tâm 0,02 A, nhám Rz 20."], sketch_req=True, dof=4),
            _op(4, "Tiện cắt đứt", "turning", "Máy tiện", "T616",
                ["Tiện cắt đứt đạt chiều dài 9,5 mm, vát mép nhẹ cạnh sau."],
                [("Máy tiện", "T616", "1"), ("Dao cắt đứt", "", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đạt tổng dài 9,5 mm theo bản vẽ."], sketch_req=True, dof=4),
            _op(5, "Nguội sửa bavia", "deburring", "Dụng cụ nguội", "",
                ["Làm cùn cạnh sắc, nguội sửa ba via miệng lỗ Ø5,3 và mặt cắt đứt."],
                [("Dụng cụ nguội", "", "1")], ["1. Sạch ba via."]),
            _op(6, "Sơn sản phẩm", "surface_treatment", "Thiết bị phun sơn", "",
                ["Che chắn lỗ Ø5,3; phun sơn 2 lớp 2 thành phần màu xanh quân sự."],
                [("Thiết bị phun sơn", "", "1")], ["1. Lớp sơn đều màu xanh quân sự."],
                workplace="PX Sơn", materials=[("Sơn 2 thành phần", "Xanh quân sự", "Đủ")]),
            _op_inspect(7, d["code"], "Kiểm tra Ø16, Ø5,3, dài 9,5 và độ đồng tâm 0,02 A."),
            _op_pack(8),
        ],
    }


def build_tru_ngoai_plan() -> dict[str, Any]:
    """Hoc theo mau 09TL.B72-VTD9C415.040.001 / 030.001 (Phay thô, phay tinh lan 1 & 2)."""
    d = _load_dossier("046_19.TB-MP-HLCTĐK.02.02.01.04")
    return {
        "schema": "qtcn_plan/1.0", "document_type": "manufacture_part",
        "approval_gate_1": {"status": "approved", "notes": "Ap dung chuan Mau QTCN 1; vat lieu Nhom 6061."},
        "metadata": {
            "don_vi": "Trung tâm Công nghệ", "bo_phan": "PCN", "nam": 2026, "ngay_ky": "12/2026",
            "ky_hieu_qtcn": f"{d['code']} QT", "ky_hieu_sp": PARENT_CODE,
            "include_cover": True, "include_general_rules": True,
            "source_dossier": d["dossier_path"], "source_dxf_1to1": d["dxf_1to1"],
        },
        "part_info": {
            "name": "Trụ ngoài", "code": d["code"], "parent_assembly_code": PARENT_CODE,
            "quantity_per_product": 1, "batch_size": 10,
            "part_family": "02_plate_base_milling",
            "material": {"name": "Nhôm 6061 TCVN 5910-1995", "group": "aluminum", "evidence_level": "known"},
            "mass_kg": d["mass_kg"], "bbox_mm": d["bbox_mm"],
            "stock": {
                "form": "plate_sheet", "dimensions_mm": "40×24×25",
                "gross_mass_kg": 0.0648, "utilization_ratio": 0.063,
                "allowance_note": "[KN] Phôi khối Nhôm 6061 40×24×25 mm (dư phay biên dạng và kẹp gá 2 mặt).",
                "evidence_level": "inferred",
            },
        },
        "operations": [
            _op(1, "Chuẩn bị phôi", "stock_prep", "Thước cặp", "1/20",
                ["Kiểm tra phôi khối Nhôm 6061, cắt phôi kích thước 40×24×25 mm."],
                [("Thước cặp", "1/20", "1"), ("Máy cưa vòng", "", "1")],
                ["1. Đúng mác Nhôm 6061, kích thước 40×24×25 mm."],
                materials=[("Phôi khối nhôm 6061", "40×24×25", "1")]),
            _op(2, "Phay thô, phay tinh lần 1", "milling", "Máy phay", "VMC-850",
                ["Gá kẹp phôi trên ê tô chính xác (khử 6 bậc tự do), lấy gốc phôi G54.",
                 "Phay mặt phẳng đầu, phay thô và tinh biên dạng trụ Ø20 liền tay kẹp dài 36 mm, bo 2×R2.",
                 "Khoan và phay tinh lỗ Ø12, lỗ bậc Ø8,1 và rãnh khuyết 4,3 mm theo bản vẽ."],
                [("Máy phay", "VMC-850", "1"), ("Ê tô chính xác", "", "1"), ("Dao phay ngón", "Ø8", "1"), ("Dao phay ngón", "Ø4", "1"), ("Mũi khoan", "Ø8,1", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đạt Ø20, dài 36 mm, lỗ Ø12 lắp bạc POM và lỗ Ø8,1; nhám Rz 20."], sketch_req=True, dof=6),
            _op(3, "Phay thô, phay tinh lần 2", "milling", "Máy phay", "VMC-850",
                ["Trở mặt gá kẹp trên má mềm ê tô chính xác (khử 6 bậc tự do).",
                 "Phay tinh mặt đáy đạt chiều cao tổng 19 mm, mặt bậc tay kẹp 7 mm và vát mép."],
                [("Máy phay", "VMC-850", "1"), ("Ê tô má mềm", "", "1"), ("Dao phay ngón", "Ø10", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đạt chiều cao 19 mm, độ song song 0,02 mm, nhám Rz 20."], sketch_req=True, dof=6),
            _op(4, "Nguội sửa bavia", "deburring", "Dụng cụ nguội", "",
                ["Làm cùn cạnh sắc, nguội sửa ba via rãnh khuyết 4,3 mm và lỗ Ø12 / Ø8,1."],
                [("Dụng cụ nguội", "", "1"), ("Súng hơi xịt", "", "1")], ["1. Sạch ba via."]),
            _op(5, "Sơn sản phẩm", "surface_treatment", "Thiết bị phun sơn", "",
                ["Tẩy dầu mỡ, che chắn lỗ lắp bạc Ø12 và lỗ Ø8,1; phun sơn 2 lớp màu xanh quân sự."],
                [("Thiết bị phun sơn", "", "1")], ["1. Lớp sơn đều, không phủ vào lỗ lắp bạc."],
                workplace="PX Sơn", materials=[("Sơn 2 thành phần", "Xanh quân sự", "Đủ")]),
            _op_inspect(6, d["code"], "Kiểm tra Ø20, dài 36, cao 19, lỗ Ø12 & Ø8,1."),
            _op_pack(7),
        ],
    }


def build_bac_pom_plan() -> dict[str, Any]:
    """Hoc chinh xac mau 09TL.B72-VTD9C415.040.001 (Nhua POM den - 8 NC, KHONG SON!)."""
    d = _load_dossier("047_19.TB-MP-HLCTĐK.02.02.01.05")
    return {
        "schema": "qtcn_plan/1.0", "document_type": "manufacture_part",
        "approval_gate_1": {"status": "approved", "notes": "Hoc theo mau Nhua POM 09TL.B72-VTD9C415.040.001; DA LOAI BO SON."},
        "metadata": {
            "don_vi": "Trung tâm Công nghệ", "bo_phan": "PCN", "nam": 2026, "ngay_ky": "12/2026",
            "ky_hieu_qtcn": f"{d['code']} QT", "ky_hieu_sp": PARENT_CODE,
            "include_cover": True, "include_general_rules": True,
            "source_dossier": d["dossier_path"], "source_dxf_1to1": d["dxf_1to1"],
        },
        "part_info": {
            "name": "Bạc nhựa POM", "code": d["code"], "parent_assembly_code": PARENT_CODE,
            "quantity_per_product": 1, "batch_size": 10,
            "part_family": "05_polymer_elastomer",
            "material": {"name": "Nhựa POM", "group": "polymer_pom", "evidence_level": "known"},
            "mass_kg": d["mass_kg"], "bbox_mm": d["bbox_mm"],
            "stock": {
                "form": "round_bar", "dimensions_mm": "Ø18×22", "d_stock_mm": 18.0, "l_stock_mm": 22.0,
                "gross_mass_kg": 0.0079, "utilization_ratio": 0.06,
                "allowance_note": "[KN] Phôi thanh tròn Nhựa POM Ø18×22 mm (đủ dư tiện Ø13,6 và cắt đứt dài 17 mm).",
                "evidence_level": "inferred",
            },
        },
        "operations": [
            _op(1, "Chuẩn bị phôi", "stock_prep", "Thước cặp", "1/20",
                ["Kiểm tra thanh tròn Nhựa POM Ø18 không rỗ khí, nứt tế vi; cắt phôi Ø18×22 mm."],
                [("Thước cặp", "1/20", "1"), ("Máy cưa vòng", "", "1")],
                ["1. Đúng vật liệu Nhựa POM, kích thước phôi Ø18×22 mm."],
                materials=[("Thanh nhựa POM", "Ø18×22", "1")]),
            _op(2, "Tiện khỏa mặt", "turning", "Máy tiện", "T616",
                ["Gá kẹp phôi trên mâm cặp 3 chấu với lực kẹp vừa phải tránh biến dạng méo nhựa (khử 4 bậc tự do).",
                 "Dùng dao mài sắc góc trước dương, tiện khỏa mặt đầu làm chuẩn."],
                [("Máy tiện", "T616", "1"), ("Mâm cặp 3 chấu", "Ø160", "1"), ("Dao tiện mặt đầu", "HSS", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Mặt đầu nhẵn phẳng, không chảy nhựa."], sketch_req=True, dof=4),
            _op(3, "Tiện tinh", "turning", "Máy tiện", "T616",
                ["Khoan và tiện tinh lỗ trong lắp trượt êm với trục chính Ø12.",
                 "Tiện tinh đường kính ngoài đạt Ø13,6 mm, vát mép nhẹ (làm mát khí nén)."],
                [("Máy tiện", "T616", "1"), ("Dao tiện ngoài", "HSS", "1"), ("Dao tiện lỗ", "HSS", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đạt Ø13,6 mm, lỗ lắp trượt trục Ø12, nhám Rz 20, không méo ô van."], sketch_req=True, dof=4),
            _op(4, "Tiện cắt đứt", "turning", "Máy tiện", "T616",
                ["Tiện cắt đứt đạt tổng chiều dài 17 mm theo bản vẽ."],
                [("Máy tiện", "T616", "1"), ("Dao cắt đứt", "HSS", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đạt chiều dài 17 mm, mặt cắt phẳng không xơ nhựa."], sketch_req=True, dof=4),
            _op(5, "Phay tinh", "milling", "Máy phay", "VMC-850",
                ["Gá định vị bạc nhựa trên khối V / trục gá kẹp nhẹ (khử 6 bậc tự do).",
                 "Phay bậc biên dạng 13,3 mm và xẻ rãnh dọc trên đoạn dài 6,5 mm (từ cao độ 10,5 đến 17 mm)."],
                [("Máy phay", "VMC-850", "1"), ("Khối V + Đồ gá", "", "1"), ("Dao phay ngón", "Ø3", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đạt cao độ bậc 10,5 mm, kích thước 13,3 mm, mép rãnh sắc nét không xơ nhựa."], sketch_req=True, dof=6),
            _op(6, "Nguội sửa bavia", "deburring", "Dụng cụ nguội", "",
                ["Gọt sạch ba via, xơ nhựa ở miệng lỗ và rãnh dọc; thổi sạch phoi bằng súng hơi (không sơn)."],
                [("Dụng cụ nguội", "", "1"), ("Súng hơi xịt", "", "1")],
                ["1. Bề mặt nhẵn sạch, lắp trượt êm lên Trục chính Ø12 (đã bỏ công đoạn sơn)."]),
            _op_inspect(7, d["code"], "Đo nhẹ tay Ø13,6, dài 17, bậc 10,5; kiểm thử lắp với trục Ø12."),
            _op_pack(8),
        ],
    }


def build_dem_cao_su_plan() -> dict[str, Any]:
    """Hoc theo mau cao su 09TL.B72-VTD9C415.000.006 (KHONG SON!)."""
    d = _load_dossier("048_19.TB-MP-HLCTĐK.02.02.01.06")
    return {
        "schema": "qtcn_plan/1.0", "document_type": "manufacture_part",
        "approval_gate_1": {"status": "approved", "notes": "Vat lieu Cao su tam day 1,5 mm, tron Ø10; DA LOAI BO SON."},
        "metadata": {
            "don_vi": "Trung tâm Công nghệ", "bo_phan": "PCN", "nam": 2026, "ngay_ky": "12/2026",
            "ky_hieu_qtcn": f"{d['code']} QT", "ky_hieu_sp": PARENT_CODE,
            "include_cover": True, "include_general_rules": True,
            "source_dossier": d["dossier_path"], "source_dxf_1to1": d["dxf_1to1"],
        },
        "part_info": {
            "name": "Đệm cao su", "code": d["code"], "parent_assembly_code": PARENT_CODE,
            "quantity_per_product": 1, "batch_size": 10,
            "part_family": "05_polymer_elastomer",
            "material": {"name": "Cao su tấm dày 1,5 mm", "group": "elastomer_rubber", "evidence_level": "known"},
            "mass_kg": d["mass_kg"], "bbox_mm": d["bbox_mm"],
            "stock": {
                "form": "plate_sheet", "dimensions_mm": "14×14×1,5",
                "gross_mass_kg": 0.0004, "utilization_ratio": 0.3,
                "allowance_note": "[KN] Tấm cao su dày chuẩn 1,5 mm, cắt/đột tròn Ø10 mm.",
                "evidence_level": "inferred",
            },
        },
        "operations": [
            _op(1, "Chuẩn bị phôi", "stock_prep", "Thước cặp", "1/20",
                ["Kiểm tra tấm cao su dày 1,5 mm đồng đều, bề mặt không nứt rách, sạch bụi bẩn."],
                [("Thước cặp", "1/20", "1"), ("Kéo cắt cao su", "", "1")],
                ["1. Đảm bảo chiều dày tấm cao su 1,5 mm."],
                workplace="PX Cao su", materials=[("Tấm cao su", "Dày 1,5 mm", "Đủ")]),
            _op(2, "Đột dập tạo hình", "other", "Máy ép tay và chày đột Ø10", "",
                ["Đặt tấm cao su lên thớt phẳng, định vị chày đột tròn Ø10 vuông góc mặt tấm.",
                 "Đột dập tạo đệm cao su tròn Ø10×1,5 mm (không sơn)."],
                [("Chày đột tròn", "Ø10", "1"), ("Máy ép tay", "", "1"), ("Thước cặp", "1/20", "1")],
                ["1. Đạt đường kính Ø10 mm, dày 1,5 mm, mép cắt tròn đều không rách."],
                workplace="PX Cao su", sketch_req=True),
            _op(3, "Làm sạch bavia", "deburring", "Dao gọt bavia, kéo, súng hơi xịt", "",
                ["Gọt sạch xơ mép cao su, thổi sạch bụi bằng súng hơi (không sơn)."],
                [("Dao gọt bavia, kéo, súng hơi xịt", "", "1")],
                ["1. Mép đệm gọn sạch, không ba via."], workplace="PX Cao su"),
            _op_inspect(4, d["code"], "Kiểm tra đường kính Ø10 và chiều dày 1,5 mm bằng dưỡng/thước cặp."),
            _op_pack(5),
        ],
    }


def build_assembly_blr_plan() -> dict[str, Any]:
    """Hoc chinh xac mau lap rap 19.TBCVD-V04.00.00 (4 NC: Chuan bi -> Lap rap -> Kiem tra -> Bao quan)."""
    d_bl = _load_dossier("042_19.TB-MP-HLCTĐK.02.02.01.00")
    d_bk = _load_dossier("041_19.TB-MP-HLCTĐK.02.02.01.00")
    bom_rows = []
    for r in d_bk["parts_lists"][0]["rows"]:
        pos = r.get("Vị trí", "").strip()
        if pos.isdigit():
            bom_rows.append((r.get("Tên gọi", ""), r.get("Ký hiệu", "") or "TC", r.get("Số lượng", "1")))

    return {
        "schema": "qtcn_plan/1.0", "document_type": "assembly",
        "approval_gate_1": {"status": "approved", "notes": "Hoc theo mau 19.TBCVD-V04.00.00 (4 NC) + 9 muc BK #41 + 4 YCKT BL #42."},
        "metadata": {
            "don_vi": "Trung tâm Công nghệ", "bo_phan": "PCN", "nam": 2026, "ngay_ky": "12/2026",
            "ky_hieu_qtcn": f"{PARENT_CODE} QTLR", "ky_hieu_sp": PRODUCT_CODE,
            "include_cover": True, "include_general_rules": True,
            "source_dossier": d_bl["dossier_path"], "source_dxf_1to1": d_bl["dxf_1to1"],
        },
        "part_info": {
            "name": "Cụm cố định máy tính", "code": PARENT_CODE, "parent_assembly_code": PRODUCT_CODE,
            "quantity_per_product": 1, "batch_size": 10,
            "part_family": "06_mechanical_assembly",
            "material": {"name": "Theo bảng kê", "group": "assembly", "evidence_level": "known"},
            "mass_kg": d_bl["mass_kg"], "bbox_mm": d_bl["bbox_mm"],
        },
        "operations": [
            _op(1, "Chuẩn bị chi tiết, bán thành phẩm", "inspection", "Thước cặp, thước dây", "1/20",
                ["Kiểm tra đầy đủ 9 mục chi tiết (vị trí 1 ÷ 9) theo Bảng kê 02.02.01.",
                 "Vệ sinh sạch ba via, dầu bảo quản trước khi lắp ráp."],
                [("Thước cặp, thước dây", "1/20", "1"), ("Giẻ lau sạch", "", "Đủ")],
                ["1. Các chi tiết (vị trí 1 ÷ 9) sạch ba via, đạt yêu cầu bản vẽ chi tiết và đủ theo bảng kê."],
                workplace="PX Lắp ráp", form_type="PLR", materials=bom_rows[:6]),
            _op(2, "Lắp ráp cụm cố định máy tính", "assembly", "Bộ dụng cụ tháo lắp", "",
                ["Lắp bạc nhựa POM (vị trí 5) vào trụ ngoài (vị trí 4) đúng chiều rãnh dẫn hướng.",
                 "Lồng lò xo ép (vị trí 7) và lắp trụ ngoài (4) trượt lên trục chính (vị trí 1), lắp nắp chặn (3) bằng bu lông chìm M4×15 (vị trí 9).",
                 "Dán đệm cao su (vị trí 6) đúng chiều và cố định cụm trục lên đế nhôm (vị trí 2) bằng bu lông chìm M5×15 (vị trí 8), xiết chặt đều."],
                [("Bộ dụng cụ tháo lắp", "M3-M8", "1"), ("Tô vít lực", "1-6 Nm", "1"), ("Keo dán cao su", "", "Đủ"), ("Thước cặp", "1/20", "1")],
                ["1. Lắp bạc POM (5), lò xo ép (7) và đệm cao su (6) đúng chiều.",
                 "2. Trụ ngoài (4) trượt êm trên trục chính (1), không kẹt; bu lông (8, 9) xiết chặt đều.",
                 "3. Đạt kích thước lắp ghép tổng 39 × 45 × 41,5 mm theo bản vẽ lắp BL."],
                workplace="PX Lắp ráp", form_type="PLR", sketch_req=True, materials=bom_rows),
            _op_inspect(3, PARENT_CODE, "Kiểm tra lực ép đàn hồi, thao tác kẹp – nhả êm nhẹ và kích thước 39×45×41,5 mm.", form_type="PLR"),
            _op_pack(4, form_type="PLR"),
        ],
    }


def write_master_excel(results: list[tuple[str, dict[str, Any], dict[str, Any]]], out_xlsx: Path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Tong_hop_Cum_02_02_01"
    headers = ["STT", "Mã chi tiết / Cụm", "Tên gọi", "Họ (GT)", "Vật liệu", "Phôi chuẩn", "KL tinh (kg)", "KL phôi (kg)", "Số NC", "Số tờ QTCN", "Định mức (giờ/sp)", "Ghi chú"]
    ws.append(headers)
    fill = PatternFill("solid", fgColor="1F4E78")
    font_h = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    thin = Side(style="thin", color="BFBFBF")
    bdr = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(1, c)
        cell.fill = fill; cell.font = font_h; cell.border = bdr
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    tot_sheets = 0
    tot_hours = 0.0
    for idx, (tag, plan, res) in enumerate(results, 1):
        p = plan["part_info"]
        st = p.get("stock", {})
        t = res["totals"]
        tot_sheets += t["total_sheets"]
        tot_hours += t["total_hours_per_unit"]
        ws.append([
            idx, p["code"], p["name"], p["part_family"], p["material"]["name"],
            st.get("dimensions_mm", ""), p.get("mass_kg"), st.get("gross_mass_kg"),
            len(plan["operations"]), t["total_sheets"], t["total_hours_per_unit"], "Theo chuẩn Mau QTCN 1",
        ])
    ws.append(["", "", "TỔNG CỘNG CỤM 02.02.01", "", "", "", "", "", "", tot_sheets, round(tot_hours, 2), ""])
    for r in range(2, len(results) + 3):
        for c in range(1, len(headers) + 1):
            ws.cell(r, c).border = bdr
            ws.cell(r, c).font = Font(name="Arial", size=10, bold=(r == len(results) + 2))
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = min(max(len(str(c.value or "")) + 3 for c in col), 42)
    wb.save(str(out_xlsx))


def main():
    PLAN_DIR.mkdir(parents=True, exist_ok=True)
    builders = [
        ("01_Truc_chinh", build_truc_chinh_plan),
        ("02_De_nhom", build_de_nhom_plan),
        ("03_Nap_chan", build_nap_chan_plan),
        ("04_Tru_ngoai", build_tru_ngoai_plan),
        ("05_Bac_nhua_POM", build_bac_pom_plan),
        ("06_Dem_cao_su", build_dem_cao_su_plan),
        ("00_BL_Lap_rap_Cum", build_assembly_blr_plan),
    ]

    results = []
    for tag, fn in builders:
        plan = fn()
        res = run_capp_pipeline(plan, PLAN_DIR / tag)
        results.append((tag, plan, res))

    master_xlsx = PLAN_DIR / "02.02.01_TONG_HOP_DINH_MUC.xlsx"
    write_master_excel(results, master_xlsx)

    md = [
        "# TỔNG HỢP PHƯƠNG ÁN CÔNG NGHỆ CỤM PILOT `02.02.01` (THEO CHUẨN `Mau QTCN 1.dwg`)",
        "",
        "| STT | Mã & Tên | Vật liệu | Phôi chuẩn `[KN]` | Trình tự nguyên công | Số tờ | Định mức `[KN]` |",
        "|---:|---|---|---|---|---:|---:|",
    ]
    total_sheets = 0
    total_hrs = 0.0
    for idx, (tag, plan, res) in enumerate(results, 1):
        p = plan["part_info"]
        ops_str = " → ".join(f"NC{o['op_no']}: {o['name']}" for o in plan["operations"])
        t = res["totals"]
        total_sheets += t["total_sheets"]
        total_hrs += t["total_hours_per_unit"]
        md.append(f"| {idx} | `{p['code']}` — **{p['name']}** | {p['material']['name']} | `{p['stock']['dimensions_mm']}` | {ops_str} | {t['total_sheets']} | {t['total_hours_per_unit']:.2f} h |")
    md += [
        "",
        f"- **Tổng toàn cụm (7 bộ hồ sơ QTCN):** **{total_sheets} tờ A4 ngang** | Tổng định mức thời gian `[KN]`: **{total_hrs:.2f} giờ/cụm**.",
    ]
    master_md = PLAN_DIR / "GATE1_MASTER_REVIEW.md"
    master_md.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"STATUS: OK | parts_planned={len(results)} | total_sheets={total_sheets} | total_hours={total_hrs:.2f}")
    print(f"MASTER_MD: {master_md}")
    print(f"MASTER_XLSX: {master_xlsx}")


if __name__ == "__main__":
    main()
