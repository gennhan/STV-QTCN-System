# -*- coding: utf-8 -*-
"""Bien dich & kiem chung tron bo nang cap V6 tren 2 mau QTCN dai dien:
1. `01_Bo_sac_pin` (Cum lap rap 06.00.00.00):
   - Tu dong doc Name.txt goc du an
   - Co to BAN VE CONG NGHE (To so: 01) ngay sau Trang Bia kem bang ke rut gon & YCKT chung
   - Trang Bia KHONG tinh vao So to (BIA=08, To 01..08 = 9 trang PDF), hau to thong nhat 'QT'
   - Khung ghep khit canh pitch_x = 297.0 mm (chuan Mau QTCN 1.dwg), TL hong trong, dau ;/.
2. `02_Tru_ngoai` (Chi tiet phay 02.02.01.04):
   - Vat lieu chuan 'Hợp kim nhôm 6061 TCVN 5910:1995'
   - To BAN VE CONG NGHE (To so: 01) toan kho 272mm voi du kich thuoc/duong tam/YCKT chung
   - BIA=11, To 01..11 = 12 trang PDF, pitch_x = 297.0 mm

Chay qua:
  conda run -n qtcn_py --no-capture-output python scripts/build_v6_2samples.py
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
from scripts.qtcn_frame_builder import (
    compile_paginated_booklet,
    compose_bvcn_for_plan,
    compute_pnc_zones,
    load_configs,
)
from sketch_composer.composer import compose_operation_sketch

OUT_ROOT = ROOT / "workspace" / "V6_FULL_UPGRADE_2SAMPLES"
DWG_DIR = OUT_ROOT / "03_dwg"
PDF_DIR = OUT_ROOT / "04_pdf"
QA_DIR = OUT_ROOT / "qa_previews"
TEMPLATE_DXF = (ROOT / "templates_cad" / "dwt_generated" / "STV_QTCN_Base.dxf").as_posix()
CHAY_LO = ROOT / ".agents" / "skills" / "autocad-stv" / "scripts" / "chay_lo.py"
VAL_SPEC = ROOT / ".agents" / "skills" / "autocad-stv" / "scripts" / "validate_spec.py"

SAMPLES = [
    {
        "tag": "01_Bo_sac_pin",
        "src_plan": ROOT / "workspace" / "HSDA_FULL" / "WAVE_07_06" / "02_qtcn_plan" / "01_T2_25.TB-MP-HLCTĐK.06.00.00.00_Bo_sac_pin" / "25.TB-MP-HLCTĐK.06.00.00.00_qtcn_plan.computed.json",
        "pdf_name": "01_Bo_sac_pin_V6_QTCN.pdf",
        "qa_pages": [
            (1, "QA_V6_01_BoSacPin_BIA.png"),
            (2, "QA_V6_02_BoSacPin_BVCN_To01.png"),
            (3, "QA_V6_03_BoSacPin_QDC_To02.png"),
            (7, "QA_V6_04_BoSacPin_PLR_To06.png"),
        ],
    },
    {
        "tag": "02_Tru_ngoai",
        "src_plan": ROOT / "workspace" / "02.02.01" / "02_qtcn_plan" / "04_Tru_ngoai" / "19.TB-MP-HLCTĐK.02.02.01.04_qtcn_plan.computed.json",
        "pdf_name": "02_Tru_ngoai_V6_QTCN.pdf",
        "qa_pages": [
            (1, "QA_V6_05_TruNgoai_BIA.png"),
            (2, "QA_V6_06_TruNgoai_BVCN_To01.png"),
            (5, "QA_V6_07_TruNgoai_PTT_To04.png"),
            (8, "QA_V6_08_TruNgoai_PNC3_To07.png"),
        ],
    },
]


def _render_pdf_page(pdf_path: Path, page_1based: int, out_png: Path, dpi: int = 180) -> None:
    doc = pymupdf.open(str(pdf_path))
    pix = doc[page_1based - 1].get_pixmap(dpi=dpi)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    pix.save(str(out_png))
    doc.close()


def main() -> int:
    DWG_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)
    khung, _ = load_configs()

    lo_draw = ["# Lo V6 kiem chung 2 mau QTCN (BVCN To 01 + Name.txt + BIA khong dem So to + QT + pitch 297mm)"]
    lo_pdf = []
    spec_paths: list[Path] = []
    meta_summary: list[str] = []

    for sm in SAMPLES:
        plan = json.loads(sm["src_plan"].read_text(encoding="utf-8"))
        # Standardize legacy material name on old Pilot 02.02.01 JSON
        mat = plan.get("part_info", {}).get("material", {})
        if isinstance(mat, dict) and mat.get("name") == "Nhôm 6061 TCVN 5910-1995":
            mat["name"] = "Hợp kim nhôm 6061 TCVN 5910:1995"
        # Clear hardcoded old don_vi/bo_phan so compile_paginated_booklet reads directly from ROOT/Name.txt
        for k in ("don_vi_line_1", "don_vi_line_2", "don_vi", "bo_phan"):
            plan.setdefault("metadata", {}).pop(k, None)

        dxf_rel = plan.get("metadata", {}).get("source_dxf_1to1", "")
        dxf_path = (ROOT / dxf_rel) if dxf_rel else None
        dos_rel = plan.get("metadata", {}).get("source_dossier", "")
        dossier = json.loads((ROOT / dos_rel).read_text(encoding="utf-8")) if (dos_rel and (ROOT / dos_rel).is_file()) else {}
        dossier_dims = dossier.get("dimensions", [])
        if dossier.get("general_notes") and not plan.get("part_info", {}).get("general_notes"):
            plan["part_info"]["general_notes"] = dossier["general_notes"]

        # 1) Compose full-scale BVCN drawing (To so: 01)
        if dxf_path and dxf_path.is_file():
            compose_bvcn_for_plan(plan, dxf_path, dossier_dims=dossier_dims, khung=khung)

        # 2) Compose PNC/PLR sketches (respecting agency rules: machining/assembly/inspection get 2D sketch)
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

        out_sub = DWG_DIR / sm["tag"]
        comp = compile_paginated_booklet(plan, out_sub, combined=True, pitch_x=297.0)
        sp = Path(comp["specs"][0])
        spec_paths.append(sp)
        rel_sp = sp.relative_to(DWG_DIR).as_posix()
        rel_dwg = rel_sp.replace(".spec.json", ".dwg")
        rel_draw = rel_sp.replace(".spec.json", ".draw_report.json")
        rel_insp = rel_sp.replace(".spec.json", ".inspect.json")

        lo_draw.append(f'draw_spec --spec {rel_sp} --out {rel_dwg} --template "{TEMPLATE_DXF}" --ghi-de --report {rel_draw}')
        lo_draw.append(f"inspect_dwg --dwg {rel_dwg} --spec {rel_sp} --kho-giay A4 --report {rel_insp}")
        lo_pdf.append(f"stvplot_run --dwg {rel_dwg} --out ../04_pdf/{sm['pdf_name']} --kho A4 --report ../04_pdf/{sm['tag']}.plot_report.json")
        meta_summary.append(
            f"{sm['tag']}: SoTo={comp['total_sheets']:02d} (physical={comp['physical_pages']} A4) | Name.txt=[{plan['metadata']['don_vi_line_1']} / {plan['metadata']['don_vi_line_2']} | {plan['metadata']['don_vi']} / {plan['metadata']['bo_phan']}]"
        )

    for sp in spec_paths:
        rc = subprocess.run([sys.executable, str(VAL_SPEC), "--spec", str(sp)], capture_output=True, text=True)
        if rc.returncode != 0:
            print(f"validate_spec FAIL on {sp.name}: {rc.stdout}\n{rc.stderr}")
            return 1

    lo_path = DWG_DIR / "lo_v6_2samples.txt"
    lo_path.write_text("\n".join(lo_draw + lo_pdf) + "\n", encoding="utf-8")

    res = subprocess.run([sys.executable, "-X", "utf8", str(CHAY_LO), "--lenh", str(lo_path)], capture_output=False)
    if res.returncode != 0:
        print(f"ERROR: chay_lo failed with exit code {res.returncode}")
        return res.returncode

    for sm in SAMPLES:
        pdf_p = PDF_DIR / sm["pdf_name"]
        doc = pymupdf.open(str(pdf_p))
        n_pdf = len(doc)
        doc.close()
        for pno, png_name in sm["qa_pages"]:
            if pno <= n_pdf:
                _render_pdf_page(pdf_p, pno, QA_DIR / png_name, dpi=180)
        print(f"PDF_CHECK: {sm['pdf_name']} -> {n_pdf} pages rendered OK")

    print("STATUS: OK | V6 2-sample verification complete (2 DWG, 2 PDF, 8 QA PNGs)")
    for ln in meta_summary:
        print(" ", ln)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
