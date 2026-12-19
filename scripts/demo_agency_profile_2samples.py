# -*- coding: utf-8 -*-
"""Demo thuc te 2 mau QTCN cho kien truc phan giai ten don vi (Skill/Plugin-ready):
1. Mau 1 (`01_Bo_sac_pin_TuKhungTenInventor`): che do `inventor_first` -> doc truc tiep tu khung ten KTM Inventor
   ("HỌC VIỆN KỸ THUẬT QUÂN SỰ") + ket hop cap don vi lap QTCN ("TRUNG TÂM CÔNG NGHỆ" -> "Học viện KTQS" / "TTCN").
2. Mau 2 (`02_Tru_ngoai_TuFileNameTxt`): che do `project_or_local` -> doc tu file `Name.txt` 4 dong dat trong thu muc du an
   ("TỔNG CÔNG TY CÔNG NGHIỆP QUỐC PHÒNG" / "NHÀ MÁY CƠ KHÍ Z111" / "Nhà máy Z111" / "Phòng Công nghệ").

Chay qua:
  conda run -n qtcn_py --no-capture-output python scripts/demo_agency_profile_2samples.py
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

from scripts.agency_profile import apply_agency_to_plan
from scripts.compile_pilot_02_02_01_dwg import _format_op_steps, _sketch_recipe_for_op
from scripts.qtcn_frame_builder import compile_paginated_booklet, compute_pnc_zones, load_configs
from sketch_composer.composer import compose_operation_sketch

OUT_ROOT = ROOT / "workspace" / "DEMO_AGENCY_PROFILE_2SAMPLES"
DWG_DIR = OUT_ROOT / "03_dwg"
PDF_DIR = OUT_ROOT / "04_pdf"
QA_DIR = OUT_ROOT / "qa_previews"
TEMPLATE_DXF = (ROOT / "templates_cad" / "dwt_generated" / "STV_QTCN_Base.dxf").as_posix()
CHAY_LO = ROOT / ".agents" / "skills" / "autocad-stv" / "scripts" / "chay_lo.py"
VAL_SPEC = ROOT / ".agents" / "skills" / "autocad-stv" / "scripts" / "validate_spec.py"

SRC_BSP_PLAN = ROOT / "workspace" / "HSDA_FULL" / "WAVE_07_06" / "02_qtcn_plan" / "01_T2_25.TB-MP-HLCTĐK.06.00.00.00_Bo_sac_pin" / "25.TB-MP-HLCTĐK.06.00.00.00_qtcn_plan.computed.json"
SRC_TN_PLAN = ROOT / "workspace" / "02.02.01" / "02_qtcn_plan" / "04_Tru_ngoai" / "19.TB-MP-HLCTĐK.02.02.01.04_qtcn_plan.computed.json"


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

    # Sample 2 project-level Name.txt (4 lines, Notepad-friendly UTF-8)
    proj_txt_dir = OUT_ROOT / "sample2_project_with_NameTxt"
    proj_txt_dir.mkdir(parents=True, exist_ok=True)
    (proj_txt_dir / "Name.txt").write_text(
        "# File cau hinh ten don vi cap du an (sua truc tiep bang Notepad, UTF-8)\n"
        "BIA_DONG_1 = TỔNG CÔNG TY CÔNG NGHIỆP QUỐC PHÒNG\n"
        "BIA_DONG_2 = NHÀ MÁY CƠ KHÍ Z111\n"
        "DON_VI = Nhà máy Z111\n"
        "BO_PHAN = Phòng Công nghệ\n",
        encoding="utf-8",
    )

    samples = [
        {
            "tag": "01_Bo_sac_pin_TuKhungTenInventor",
            "src_plan": SRC_BSP_PLAN,
            "project_dir": None,
            "inventor_org": ["HỌC VIỆN KỸ THUẬT QUÂN SỰ"],
            "mode": "inventor_first",
            "pdf_name": "01_Bo_sac_pin_KhungTenInventor.pdf",
            "qa_pages": [
                (1, "QA_M1_01_BoSacPin_BIA_Inventor.png"),
                (2, "QA_M1_02_BoSacPin_QDC_Inventor.png"),
                (6, "QA_M1_03_BoSacPin_PLR_Inventor.png"),
            ],
        },
        {
            "tag": "02_Tru_ngoai_TuFileNameTxt",
            "src_plan": SRC_TN_PLAN,
            "project_dir": proj_txt_dir,
            "inventor_org": ["HỌC VIỆN KỸ THUẬT QUÂN SỰ"],
            "mode": "project_or_local",
            "pdf_name": "02_Tru_ngoai_NameTxt.pdf",
            "qa_pages": [
                (1, "QA_M2_01_TruNgoai_BIA_NameTxt.png"),
                (2, "QA_M2_02_TruNgoai_QDC_NameTxt.png"),
                (7, "QA_M2_03_TruNgoai_PNC_NameTxt.png"),
            ],
        },
    ]

    lo_draw = ["# Demo 2 mau QTCN phan giai ten don vi (Khung ten Inventor vs Name.txt)"]
    lo_pdf = []
    spec_paths: list[Path] = []
    profiles_log: dict[str, dict] = {}

    for sm in samples:
        plan = json.loads(sm["src_plan"].read_text(encoding="utf-8"))
        prof = apply_agency_to_plan(
            plan,
            project_dir=sm["project_dir"],
            inventor_org=sm["inventor_org"],
            mode=sm["mode"],
        )
        profiles_log[sm["tag"]] = prof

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

        out_sub = DWG_DIR / sm["tag"]
        comp = compile_paginated_booklet(plan, out_sub, combined=True)
        sp = Path(comp["specs"][0])
        spec_paths.append(sp)
        rel_sp = sp.relative_to(DWG_DIR).as_posix()
        rel_dwg = rel_sp.replace(".spec.json", ".dwg")
        rel_draw = rel_sp.replace(".spec.json", ".draw_report.json")
        rel_insp = rel_sp.replace(".spec.json", ".inspect.json")

        lo_draw.append(f'draw_spec --spec {rel_sp} --out {rel_dwg} --template "{TEMPLATE_DXF}" --ghi-de --report {rel_draw}')
        lo_draw.append(f"inspect_dwg --dwg {rel_dwg} --spec {rel_sp} --kho-giay A4 --report {rel_insp}")
        lo_pdf.append(f"stvplot_run --dwg {rel_dwg} --out ../04_pdf/{sm['pdf_name']} --kho A4 --report ../04_pdf/{sm['tag']}.plot_report.json")

    for sp in spec_paths:
        rc = subprocess.run([sys.executable, str(VAL_SPEC), "--spec", str(sp)], capture_output=True, text=True)
        if rc.returncode != 0:
            print(f"validate_spec FAIL on {sp.name}: {rc.stdout}\n{rc.stderr}")
            return 1

    lo_path = DWG_DIR / "lo_demo_agency.txt"
    lo_path.write_text("\n".join(lo_draw + lo_pdf) + "\n", encoding="utf-8")

    res = subprocess.run([sys.executable, "-X", "utf8", str(CHAY_LO), "--lenh", str(lo_path)], capture_output=False)
    if res.returncode != 0:
        print(f"ERROR: chay_lo failed with exit code {res.returncode}")
        return res.returncode

    for sm in samples:
        pdf_p = PDF_DIR / sm["pdf_name"]
        for pno, png_name in sm["qa_pages"]:
            _render_pdf_page(pdf_p, pno, QA_DIR / png_name, dpi=180)

    (OUT_ROOT / "resolved_profiles.json").write_text(json.dumps(profiles_log, ensure_ascii=False, indent=2), encoding="utf-8")
    print("STATUS: OK | Demo 2 samples complete (2 DWG, 2 PDF, 6 QA PNGs)")
    for tag, pf in profiles_log.items():
        print(f"  {tag}: BIA=[{pf['don_vi_line_1']} | {pf['don_vi_line_2']}] HDR=[{pf['don_vi']} | {pf['bo_phan']}] trace={pf['source_trace']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
