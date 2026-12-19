# -*- coding: utf-8 -*-
"""Bien dich nhanh 3 bo QTCN mau dai dien (V5: DIMEXO=0 + bat sat diem bien dang that + co chu chuan Mau QTCN 1 + bia to)
vao workspace/V5_TYPOGRAPHY_DIMEXO_SAMPLES/ de kiem chung truc quan truoc/sau:
  1. 01_Bo_sac_pin (06.00.00.00 — dung bo trong anh 1, 2, 4 cua nguoi dung!)
  2. 02_Truc_chinh (02.02.01.01 — chi tiet tien/phay + bac 16,0 + lo Ø4,1)
  3. 03_Tru_ngoai (02.02.01.04 — chi tiet phay co mat tru tron Ø20 + lo Ø8,1)
Chay tren qtcn_py.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.compile_pilot_02_02_01_dwg import _format_op_steps, _sketch_recipe_for_op
from scripts.qtcn_frame_builder import compile_paginated_booklet, compute_pnc_zones, load_configs
from sketch_composer.composer import compose_operation_sketch

OUT_ROOT = ROOT / "workspace" / "V5_TYPOGRAPHY_DIMEXO_SAMPLES"
DWG_DIR = OUT_ROOT / "03_dwg"
PDF_DIR = OUT_ROOT / "04_pdf"
QA_DIR = OUT_ROOT / "qa_previews"

SAMPLES = [
    ("01_Bo_sac_pin", ROOT / "workspace" / "HSDA_FULL" / "WAVE_07_06" / "02_qtcn_plan" / "01_T2_25.TB-MP-HLCTĐK.06.00.00.00_Bo_sac_pin" / "25.TB-MP-HLCTĐK.06.00.00.00_qtcn_plan.computed.json"),
    ("02_Truc_chinh", ROOT / "workspace" / "02.02.01" / "02_qtcn_plan" / "01_Truc_chinh" / "19.TB-MP-HLCTĐK.02.02.01.01_qtcn_plan.computed.json"),
    ("03_Tru_ngoai", ROOT / "workspace" / "02.02.01" / "02_qtcn_plan" / "04_Tru_ngoai" / "19.TB-MP-HLCTĐK.02.02.01.04_qtcn_plan.computed.json"),
]


def main():
    DWG_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    khung, _ = load_configs()
    tpl_path = (ROOT / "templates_cad" / "dwt_generated" / "STV_QTCN_Base.dxf").as_posix()

    lo_draw = ["# Lo V5 kiem chung 3 bo QTCN mau (DIMEXO=0 + snap diem that + co chu chuan Mau QTCN 1)"]
    lo_pdf = []
    spec_paths = []

    for tag, plan_p in SAMPLES:
        plan = json.loads(plan_p.read_text(encoding="utf-8"))
        dxf_rel = plan.get("metadata", {}).get("source_dxf_1to1", "")
        dxf_path = (ROOT / dxf_rel) if dxf_rel else None
        dos_rel = plan.get("metadata", {}).get("source_dossier", "")
        dossier_dims = json.loads((ROOT / dos_rel).read_text(encoding="utf-8")).get("dimensions", []) if (dos_rel and (ROOT / dos_rel).is_file()) else []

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

        out_sub = DWG_DIR / tag
        bk = compile_paginated_booklet(plan, out_sub, combined=True)
        sp_path = Path(bk["specs"][0])
        spec_paths.append(sp_path)
        rel_sp = sp_path.relative_to(DWG_DIR).as_posix()
        rel_dwg = rel_sp.replace(".spec.json", ".dwg")
        rel_draw = rel_sp.replace(".spec.json", ".draw_report.json")
        rel_insp = rel_sp.replace(".spec.json", ".inspect.json")

        lo_draw.append(f'draw_spec --spec {rel_sp} --out {rel_dwg} --template "{tpl_path}" --ghi-de --report {rel_draw}')
        lo_draw.append(f"inspect_dwg --dwg {rel_dwg} --spec {rel_sp} --kho-giay A4 --report {rel_insp}")
        lo_pdf.append(f"stvplot_run --dwg {rel_dwg} --out ../04_pdf/{tag}_V5_QTCN.pdf --kho A4 --report ../04_pdf/{tag}.plot_report.json")

    lo_path = DWG_DIR / "lo_v5_3samples.txt"
    lo_path.write_text("\n".join(lo_draw + lo_pdf) + "\n", encoding="utf-8")

    # Validate specs
    val_script = ROOT / ".agents" / "skills" / "autocad-stv" / "scripts" / "validate_spec.py"
    for sp in spec_paths:
        rc = subprocess.run([sys.executable, str(val_script), "--spec", str(sp)], capture_output=True, text=True)
        if rc.returncode != 0:
            raise RuntimeError(f"validate_spec FAIL on {sp.name}: {rc.stdout}\n{rc.stderr}")

    # Run AutoCAD 2027 batch
    chay_lo = ROOT / ".agents" / "skills" / "autocad-stv" / "scripts" / "chay_lo.py"
    rc = subprocess.run([sys.executable, str(chay_lo), "--lenh", lo_path.name, "--report", "lo_v5_report.json"], cwd=str(DWG_DIR))
    if rc.returncode != 0:
        raise SystemExit(rc.returncode)

    # Render QA comparison PNGs
    renders = [
        ("01_Bo_sac_pin_V5_QTCN.pdf", 1, "QA_V5_01_BoSacPin_BIA_To.png"),
        ("01_Bo_sac_pin_V5_QTCN.pdf", 2, "QA_V5_02_BoSacPin_QDC_CoChu.png"),
        ("01_Bo_sac_pin_V5_QTCN.pdf", 3, "QA_V5_03_BoSacPin_SDQT_CoChu.png"),
        ("01_Bo_sac_pin_V5_QTCN.pdf", 6, "QA_V5_04_BoSacPin_PLR_DimGiongSat.png"),
        ("02_Truc_chinh_V5_QTCN.pdf", 4, "QA_V5_05_TrucChinh_PTT_CoChu.png"),
        ("03_Tru_ngoai_V5_QTCN.pdf", 7, "QA_V5_06_TruNgoai_NC3_DimGiongSat.png"),
    ]
    for pdf_name, pg, out_png in renders:
        pdf_p = PDF_DIR / pdf_name
        with pymupdf.open(str(pdf_p)) as doc:
            doc[pg - 1].get_pixmap(dpi=150).save(str(QA_DIR / out_png))

    print("STATUS: OK | V5 3-sample verification complete (3 DWG, 3 PDF, 6 QA PNGs)")
    print(f"OUT_DIR: {OUT_ROOT}")


if __name__ == "__main__":
    main()
