# -*- coding: utf-8 -*-
"""Khoang trong #5d: CLI dieu phoi tron bo capp_engine (chay tren agy_py).

Luong xu ly xac dinh:
1. Doc qtcn_plan.json (hoac tu sinh ban nhap tu dossier.json qua knowledge_qtcn.loader).
2. Kiem tra cau truc bat buoc theo schema qtcn_plan/1.0.
3. Tinh phoi & luong du (stock_allowance.py) + gan phoi vao materials_list NC 1.
4. Tinh che do cat & dinh muc thoi gian (cutting_calc.py).
5. Phan trang da to tu dong (paginator.py) va dong bo totals.
6. Xuat song song: qtcn_plan.computed.json + gate1_review.md + dinh_muc.xlsx.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from capp_engine.cutting_calc import compute_operation_cutting_and_time
from capp_engine.excel_exporter import export_excel_norms, export_gate1_markdown
from capp_engine.paginator import paginate_qtcn_plan
from capp_engine.stock_allowance import compute_stock_and_allowance
from knowledge_qtcn.loader import scaffold_qtcn_plan


def validate_plan_structure(plan: dict[str, Any]) -> list[str]:
    errs = []
    if plan.get("schema") != "qtcn_plan/1.0":
        errs.append(f"schema phai la 'qtcn_plan/1.0', nhan duoc: {plan.get('schema')!r}")
    for key in ("document_type", "metadata", "part_info", "operations"):
        if key not in plan:
            errs.append(f"thieu truong bat buoc: {key}")
    ops = plan.get("operations") or []
    if not isinstance(ops, list) or not ops:
        errs.append("operations phai la danh sach khong rong")
    for idx, op in enumerate(ops, 1):
        for k in ("op_no", "name", "op_type", "machine", "steps"):
            if k not in op:
                errs.append(f"operations[{idx}] thieu {k}")
    return errs


def run_capp_pipeline(plan: dict[str, Any], out_dir: Path) -> dict[str, Any]:
    errs = validate_plan_structure(plan)
    if errs:
        raise ValueError("Loi cau truc qtcn_plan/1.0: " + "; ".join(errs))

    part = plan["part_info"]
    if not part.get("stock") or not part["stock"].get("dimensions_mm"):
        part["stock"] = compute_stock_and_allowance(part)

    # Inject stock item into stock_prep / first machining op materials_list if empty
    stock = part["stock"]
    if stock.get("form") != "assembly_kit" and plan["operations"]:
        first_op = plan["operations"][0]
        if not first_op.get("materials_list"):
            first_op["materials_list"] = [{
                "ten": f"Phôi {part.get('material', {}).get('name', '').split()[0]}",
                "ky_hieu": stock.get("dimensions_mm", ""),
                "so_luong": "1",
            }]

    total_hours = 0.0
    for op in plan["operations"]:
        op["time_norm"] = compute_operation_cutting_and_time(op, part)
        total_hours += float(op["time_norm"].get("total_hours_per_unit", 0.0))

    pagination = paginate_qtcn_plan(plan)
    plan["totals"] = {
        "total_sheets": pagination["total_sheets"],
        "total_hours_per_unit": round(total_hours, 2),
        "total_mass_gross_kg": stock.get("gross_mass_kg"),
        "total_mass_net_kg": part.get("mass_kg"),
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    code = str(part.get("code", "QTCN")).replace("/", "_").replace("\\", "_").replace(" ", "_")
    plan_out = out_dir / f"{code}_qtcn_plan.computed.json"
    md_out = out_dir / f"{code}_gate1_review.md"
    xlsx_out = out_dir / f"{code}_dinh_muc.xlsx"

    plan_out.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    export_gate1_markdown(plan, pagination, md_out)
    export_excel_norms(plan, pagination, xlsx_out)

    return {
        "plan_json": str(plan_out),
        "gate1_md": str(md_out),
        "excel_xlsx": str(xlsx_out),
        "pagination": pagination,
        "totals": plan["totals"],
    }


def main():
    ap = argparse.ArgumentParser(description="Chay STV CAPP Engine tren qtcn_plan.json hoac dossier.json")
    ap.add_argument("--plan", help="Duong dan qtcn_plan.json")
    ap.add_argument("--dossier", help="Duong dan dossier.json (tu dong phan ho + tao ban nhap qtcn_plan)")
    ap.add_argument("--out-dir", required=True, help="Thu muc xuat ket qua")
    a = ap.parse_args()

    if a.plan:
        plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    elif a.dossier:
        dossier = json.loads(Path(a.dossier).read_text(encoding="utf-8"))
        plan = scaffold_qtcn_plan(dossier)
    else:
        raise SystemExit("Can truyen --plan hoac --dossier")

    res = run_capp_pipeline(plan, Path(a.out_dir))
    t = res["totals"]
    p = res["pagination"]
    print(f"STATUS: OK | sheets={t['total_sheets']} (PTT={p['ptt_pages']}, PNC/PLR={p['pnc_pages']}) | hours={t['total_hours_per_unit']}")
    print(f"PLAN_JSON: {res['plan_json']}")
    print(f"GATE1_MD: {res['gate1_md']}")
    print(f"EXCEL_XLSX: {res['excel_xlsx']}")


if __name__ == "__main__":
    main()
