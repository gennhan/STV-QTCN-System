# -*- coding: utf-8 -*-
"""Dong goi phat hanh V2 Cum Pilot 02.02.01 vao workspace/02.02.01/04_pdf_release_v2/:
- Copy Excel dinh muc tong hop + 7 Excel chi tiet vao excel_dinh_muc/
- Render 6 trang kiem chung truc quan tu PDF V2 (Bia dung, QDC, SDQT, PTT, PNC co kich thuoc bao, PLR)
- Xuat release_manifest_sha256.json cho toan bo DWG V2, PDF V2, Excel.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "workspace" / "02.02.01"
PLAN_DIR = BASE / "02_qtcn_plan"
DWG_DIR = BASE / "03_dwg_qtcn_v4"
REL_DIR = BASE / "04_pdf_release_v4"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    xlsx_dir = REL_DIR / "excel_dinh_muc"
    xlsx_dir.mkdir(parents=True, exist_ok=True)
    for xp in [PLAN_DIR / "02.02.01_TONG_HOP_DINH_MUC.xlsx", *sorted(PLAN_DIR.glob("*/*_dinh_muc.xlsx"))]:
        if xp.is_file():
            shutil.copy2(xp, xlsx_dir / xp.name)

    qa_dir = REL_DIR / "qa_pdf_previews"
    qa_dir.mkdir(parents=True, exist_ok=True)
    checks = [
        ("04_Tru_ngoai_QTCN.pdf", 7, "QA_V4_01_TruNgoai_NC3_DuongTam_KT.png"),
        ("01_Truc_chinh_QTCN.pdf", 12, "QA_V4_02_TrucChinh_NC8_KiemTra_Tam_KT.png"),
        ("02_De_nhom_QTCN.pdf", 10, "QA_V4_03_DeNhom_NC6_KiemTra_Tam_Lo.png"),
        ("03_Nap_chan_QTCN.pdf", 11, "QA_V4_04_NapChan_NC7_KiemTra_Tam_KT.png"),
        ("05_Bac_nhua_POM_QTCN.pdf", 11, "QA_V4_05_BacPOM_NC7_KiemTra_Tam_KT.png"),
        ("00_BL_Lap_rap_Cum_QTCN.pdf", 6, "QA_V4_06_BL_NC2_Tam_Ngay.png"),
    ]
    for pdf_name, pg, out_name in checks:
        pdf_p = REL_DIR / pdf_name
        if pdf_p.is_file():
            with pymupdf.open(str(pdf_p)) as doc:
                if pg <= len(doc):
                    doc[pg - 1].get_pixmap(dpi=150).save(str(qa_dir / out_name))

    entries = []
    for p in sorted(REL_DIR.glob("*.pdf")):
        entries.append({"kind": "pdf", "path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    for p in sorted(DWG_DIR.glob("*/*_QTCN_full.dwg")):
        entries.append({"kind": "dwg", "path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    for p in sorted(xlsx_dir.glob("*.xlsx")):
        entries.append({"kind": "xlsx", "path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha256_file(p)})

    manifest = {
        "schema": "stv.release_manifest/1.0",
        "revision": "V4",
        "pilot": "02.02.01 - Cụm cố định máy tính",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "pdf": sum(1 for e in entries if e["kind"] == "pdf"),
            "dwg": sum(1 for e in entries if e["kind"] == "dwg"),
            "xlsx": sum(1 for e in entries if e["kind"] == "xlsx"),
        },
        "files": entries,
    }
    m_path = REL_DIR / "release_manifest_sha256.json"
    m_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"STATUS: OK (V4) | pdf={manifest['counts']['pdf']} | dwg={manifest['counts']['dwg']} | xlsx={manifest['counts']['xlsx']}")
    print(f"MANIFEST: {m_path}")


if __name__ == "__main__":
    main()
