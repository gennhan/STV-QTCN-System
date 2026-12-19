# -*- coding: utf-8 -*-
"""Kiem chung chat luong xuat 2 kenh (dossier.json + geometry_1to1.dxf) cua bridge_inventor:
- Kiem tra INSUNITS, so luong entity ModelSpace/PaperSpace, cac duong tron/duong thang,
- Doi chieu kich thuoc hinh hoc trong DXF voi bao hinh 3D (RangeBox) de xac nhan dung ty le 1:1 mm.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import ezdxf


def inspect_part_dir(part_dir: Path) -> dict:
    dossier_p = part_dir / "dossier.json"
    if not dossier_p.is_file():
        return {"dir": part_dir.name, "error": "missing dossier.json"}
    d = json.loads(dossier_p.read_text(encoding="utf-8"))
    info = {
        "sheet": d.get("sheet_index"),
        "type": d.get("sheet_type"),
        "code": d.get("code"),
        "name": d.get("name"),
        "material": d.get("material"),
        "bbox_3d_mm": d.get("bbox_mm"),
        "views_scale": [v.get("scale_string") for v in d.get("views", [])],
        "dims_count": len(d.get("dimensions", [])),
        "dims_sample": [x.get("text") for x in d.get("dimensions", [])[:8]],
        "roughness": d.get("roughness", []),
        "dxf_err": d.get("dxf_export_error", ""),
        "dxf_ok": False,
    }
    dxf_p = Path(d["dxf_1to1"]) if d.get("dxf_1to1") else None
    if dxf_p and dxf_p.is_file():
        doc = ezdxf.readfile(str(dxf_p))
        msp = doc.modelspace()
        psp = doc.paperspace()
        msp_cnt = Counter(e.dxftype() for e in msp)
        psp_cnt = Counter(e.dxftype() for e in psp)
        xs, ys = [], []
        circles = []
        layers = Counter()
        for e in msp:
            et = e.dxftype()
            layers[getattr(e.dxf, "layer", "0")] += 1
            if et == "LINE":
                xs += [e.dxf.start.x, e.dxf.end.x]
                ys += [e.dxf.start.y, e.dxf.end.y]
            elif et in ("CIRCLE", "ARC"):
                cx, cy, r = e.dxf.center.x, e.dxf.center.y, e.dxf.radius
                xs += [cx - r, cx + r]
                ys += [cy - r, cy + r]
                if et == "CIRCLE":
                    circles.append(round(2.0 * r, 3))
            elif et == "LWPOLYLINE":
                for p in e.get_points("xy"):
                    xs.append(p[0]); ys.append(p[1])
        # Also inspect circles/lines inside blocks if MSP has INSERTs
        blk_circles = []
        if msp_cnt.get("INSERT", 0) > 0:
            for e in msp:
                if e.dxftype() == "INSERT":
                    sx = abs(float(getattr(e.dxf, "xscale", 1.0)))
                    bn = e.dxf.name
                    if bn in doc.blocks:
                        for be in doc.blocks[bn]:
                            if be.dxftype() == "CIRCLE":
                                blk_circles.append(round(2.0 * be.dxf.radius * sx, 3))
        info.update({
            "dxf_ok": True,
            "dxf_bytes": dxf_p.stat().st_size,
            "insunits": doc.header.get("$INSUNITS"),
            "msp_entities": dict(msp_cnt),
            "psp_entities_total": sum(psp_cnt.values()),
            "msp_layers": dict(layers.most_common(8)),
            "msp_bbox_wh": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2)] if xs else None,
            "circles_dia_mm": sorted(set(circles + blk_circles))[:12],
        })
    return info


def main():
    ap = argparse.ArgumentParser(description="Verify extracted DXF 1:1 and dossiers")
    ap.add_argument("--inv-dir", required=True)
    ap.add_argument("--only-sheet", type=int, default=0)
    a = ap.parse_args()

    inv_dir = Path(a.inv_dir)
    parts_dir = inv_dir / "parts"
    results = []
    for p in sorted(parts_dir.iterdir()):
        if not p.is_dir():
            continue
        r = inspect_part_dir(p)
        if a.only_sheet and r.get("sheet") != a.only_sheet:
            continue
        results.append(r)

    out_p = inv_dir / "dxf_verification_report.json"
    out_p.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    # Compact stdout (<= 15 lines)
    for r in results[:10]:
        print(
            f"#{r.get('sheet')} [{r.get('type')}] {r.get('name')} | mat={r.get('material')} | 3D={r.get('bbox_3d_mm')} | "
            f"scale={r.get('views_scale')} | dxf_ok={r.get('dxf_ok')} | insunits={r.get('insunits')} | "
            f"wh={r.get('msp_bbox_wh')} | dias={r.get('circles_dia_mm')} | err={r.get('dxf_err')}"
        )
    print(f"REPORT: {out_p}")


if __name__ == "__main__":
    main()
