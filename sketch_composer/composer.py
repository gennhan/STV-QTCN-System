# -*- coding: utf-8 -*-
"""Khoang trong #3: Operation Sketch Composer (chay tren qtcn_py / cad_py voi ezdxf).

Chuc nang:
1. Nap hinh chieu sach geometry_1to1.dxf (LINE, LWPOLYLINE, POLYLINE, CIRCLE, ARC).
2. Tinh bao hinh va tu dong scale + can giua vao vung sketch_zone cua khung PNC
   ([22.0, 74.0, 154.5, 166.0] trong khung_qtcn.json).
3. Chuyen toan bo net khong gia cong sang layer "Net manh" (duong tam giu "Duong tam").
4. To do net dam 0,70 mm (layer "Be mat gia cong", ACI=1, lw=70) cho cac be mat
   trung khop bo chon machined_selectors (theo phia, vung bbox, ban kinh lo, layer).
5. Ve duong bao luong du phoi (tuy chon) va chen cac Block dinh vi / luc kep W /
   chay dao S / chieu quay n / dao cat tu fixture_blocks.json theo diem neo tuong doi.
6. Gan kich thuoc nguyen cong voi measure_factor = 1/k de AutoCAD hien thi dung tri so that 1:1.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any
import ezdxf

ROOT = Path(__file__).resolve().parents[1]
KHUNG_JSON = ROOT / "templates_cad" / "dwt_generated" / "khung_qtcn.json"
DEFAULT_SKETCH_ZONE = [22.0, 74.0, 154.5, 166.0]


def _load_sketch_zone() -> list[float]:
    if KHUNG_JSON.is_file():
        cfg = json.loads(KHUNG_JSON.read_text(encoding="utf-8"))
        return list(cfg["forms"]["PNC"]["left_panel"]["sketch_zone"])
    return list(DEFAULT_SKETCH_ZONE)


def _is_center_layer(layer_name: str, linetype: str) -> bool:
    ln = (layer_name or "").upper()
    lt = (linetype or "").upper()
    return any(k in ln for k in ("TAM", "CENTER", "AXIS", "AM_7")) or "CENTER" in lt or "DASH_DOT" in lt


def _extract_primitives(dxf_path: Path, skip_layers: set[str] | None = None) -> list[dict[str, Any]]:
    """Doc cac doi tuong hinh hoc sach tu ModelSpace cua DXF 1:1."""
    doc = ezdxf.readfile(str(dxf_path))
    msp = doc.modelspace()
    skip = {s.upper() for s in (skip_layers or {"KHUNG TEN", "BORDER", "DEFPOINTS", "CHU", "KICH THUOC"})}
    prims: list[dict[str, Any]] = []

    for e in msp:
        et = e.dxftype()
        lay = str(getattr(e.dxf, "layer", "0"))
        lt = str(getattr(e.dxf, "linetype", "ByLayer"))
        if lay.upper() in skip:
            continue
        is_ctr = _is_center_layer(lay, lt)

        if et == "LINE":
            p1 = (float(e.dxf.start.x), float(e.dxf.start.y))
            p2 = (float(e.dxf.end.x), float(e.dxf.end.y))
            if math.dist(p1, p2) < 1e-4:
                continue
            prims.append({"kind": "line", "p1": p1, "p2": p2, "layer": lay, "is_center": is_ctr})
        elif et in ("LWPOLYLINE", "POLYLINE"):
            pts = [(float(p[0]), float(p[1])) for p in e.get_points("xy")] if et == "LWPOLYLINE" else [
                (float(v.dxf.location.x), float(v.dxf.location.y)) for v in e.vertices
            ]
            closed = bool(e.closed) if et == "LWPOLYLINE" else bool(e.is_closed)
            n = len(pts)
            for i in range(n - 1):
                if math.dist(pts[i], pts[i + 1]) >= 1e-4:
                    prims.append({"kind": "line", "p1": pts[i], "p2": pts[i + 1], "layer": lay, "is_center": is_ctr})
            if closed and n >= 3 and math.dist(pts[-1], pts[0]) >= 1e-4:
                prims.append({"kind": "line", "p1": pts[-1], "p2": pts[0], "layer": lay, "is_center": is_ctr})
        elif et == "CIRCLE":
            prims.append({
                "kind": "circle",
                "center": (float(e.dxf.center.x), float(e.dxf.center.y)),
                "radius": float(e.dxf.radius),
                "layer": lay,
                "is_center": is_ctr,
            })
        elif et == "ARC":
            prims.append({
                "kind": "arc",
                "center": (float(e.dxf.center.x), float(e.dxf.center.y)),
                "radius": float(e.dxf.radius),
                "start_angle": float(e.dxf.start_angle),
                "end_angle": float(e.dxf.end_angle),
                "layer": lay,
                "is_center": is_ctr,
            })
    return prims


def _prim_bbox(prims: list[dict[str, Any]]) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for p in prims:
        if p["kind"] == "line":
            xs += [p["p1"][0], p["p2"][0]]
            ys += [p["p1"][1], p["p2"][1]]
        else:
            cx, cy = p["center"]
            r = p["radius"]
            xs += [cx - r, cx + r]
            ys += [cy - r, cy + r]
    if not xs:
        raise ValueError("DXF dau vao khong co doi tuong hinh hoc hop le.")
    return (min(xs), min(ys), max(xs), max(ys))


def _matches_machined(prim: dict[str, Any], bbox: tuple[float, float, float, float],
                      selectors: list[dict[str, Any]]) -> bool:
    if prim["is_center"] or not selectors:
        return False
    xmin, ymin, xmax, ymax = bbox
    gw = max(xmax - xmin, 1e-6)
    gh = max(ymax - ymin, 1e-6)

    if prim["kind"] == "line":
        x1, y1 = prim["p1"]
        x2, y2 = prim["p2"]
        mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        nx1, ny1 = (x1 - xmin) / gw, (y1 - ymin) / gh
        nx2, ny2 = (x2 - xmin) / gw, (y2 - ymin) / gh
        nmx, nmy = (mx - xmin) / gw, (my - ymin) / gh
        is_horiz = abs(y2 - y1) <= 0.02 * gh
        is_vert = abs(x2 - x1) <= 0.02 * gw
    else:
        cx, cy = prim["center"]
        nmx, nmy = (cx - xmin) / gw, (cy - ymin) / gh
        nx1 = nx2 = nmx
        ny1 = ny2 = nmy
        is_horiz = is_vert = False

    for sel in selectors:
        st = sel.get("type", "")
        if st == "layer":
            if prim["layer"].lower() in {n.lower() for n in sel.get("names", [])}:
                return True
        elif st == "side":
            side = sel.get("side", "")
            tol = float(sel.get("tol_ratio", 0.06))
            if side == "right" and is_vert and abs(nmx - 1.0) <= tol:
                return True
            if side == "left" and is_vert and abs(nmx - 0.0) <= tol:
                return True
            if side == "top" and is_horiz and abs(nmy - 1.0) <= tol:
                return True
            if side == "bottom" and is_horiz and abs(nmy - 0.0) <= tol:
                return True
        elif st == "norm_bbox":
            bx0, by0 = float(sel.get("xmin", 0.0)), float(sel.get("ymin", 0.0))
            bx1, by1 = float(sel.get("xmax", 1.0)), float(sel.get("ymax", 1.0))
            eps = 1e-4
            if (bx0 - eps <= nx1 <= bx1 + eps and bx0 - eps <= nx2 <= bx1 + eps and
                    by0 - eps <= ny1 <= by1 + eps and by0 - eps <= ny2 <= by1 + eps):
                return True
        elif st == "circle_radius" and prim["kind"] in ("circle", "arc"):
            r = prim["radius"]
            if float(sel.get("r_min", 0.0)) <= r <= float(sel.get("r_max", 1e9)):
                return True
    return False


def _anchor_point(box: tuple[float, float, float, float], anchor: str, dx: float = 0.0, dy: float = 0.0) -> list[float]:
    x0, y0, x1, y1 = box
    xm, ym = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    table = {
        "bottom_left": (x0, y0),
        "bottom_mid": (xm, y0),
        "bottom_right": (x1, y0),
        "top_left": (x0, y1),
        "top_mid": (xm, y1),
        "top_right": (x1, y1),
        "left_mid": (x0, ym),
        "right_mid": (x1, ym),
        "center": (xm, ym),
    }
    ax, ay = table.get(anchor, (xm, ym))
    return [round(ax + dx, 3), round(ay + dy, 3)]


def _single_prim_bbox(p: dict[str, Any]) -> tuple[float, float, float, float]:
    if p["kind"] == "line":
        return (min(p["p1"][0], p["p2"][0]), min(p["p1"][1], p["p2"][1]),
                max(p["p1"][0], p["p2"][0]), max(p["p1"][1], p["p2"][1]))
    cx, cy = p["center"]
    r = p["radius"]
    return (cx - r, cy - r, cx + r, cy + r)


def _cluster_view_bboxes(prims: list[dict[str, Any]], gap_mm: float = 2.0) -> list[tuple[float, float, float, float]]:
    """Tach cac hinh chieu doc lap trong DXF 1:1 tu Inventor bang gom cum bounding-box."""
    boxes = [_single_prim_bbox(p) for p in prims if not p["is_center"]]
    if not boxes:
        boxes = [_single_prim_bbox(p) for p in prims]
    merged = list(boxes)
    changed = True
    while changed:
        changed = False
        out: list[tuple[float, float, float, float]] = []
        used = [False] * len(merged)
        for i in range(len(merged)):
            if used[i]:
                continue
            a = merged[i]
            used[i] = True
            for j in range(i + 1, len(merged)):
                if used[j]:
                    continue
                b = merged[j]
                if not (a[2] + gap_mm < b[0] or b[2] + gap_mm < a[0] or a[3] + gap_mm < b[1] or b[3] + gap_mm < a[1]):
                    a = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
                    used[j] = True
                    changed = True
            out.append(a)
        merged = out
    # Sort by area descending (largest = primary orthographic view)
    merged.sort(key=lambda b: -((b[2] - b[0]) * (b[3] - b[1])))
    return merged


def _compact_orthographic_views(
    prims: list[dict[str, Any]],
    max_gap_ratio: float = 0.22,
) -> list[dict[str, Any]]:
    """Thu gon khoang trang du thua giua cac hinh chieu truc giao (giu nguyen 100% kich thuoc that va thang hang chieu)."""
    if not prims:
        return prims
    bb = _prim_bbox(prims)
    gw, gh = max(bb[2] - bb[0], 1e-3), max(bb[3] - bb[1], 1e-3)
    v_clusters = _cluster_view_bboxes(prims, gap_mm=max(1.5, min(gw, gh) * 0.04))
    if len(v_clusters) <= 1:
        return prims

    def _merge_1d(intervals: list[tuple[float, float]], tol: float = 0.5) -> list[tuple[float, float]]:
        intervals = sorted(intervals)
        out = [intervals[0]]
        for a, b in intervals[1:]:
            if a <= out[-1][1] + tol:
                out[-1] = (out[-1][0], max(out[-1][1], b))
            else:
                out.append((a, b))
        return out

    x_bands = _merge_1d([(b[0], b[2]) for b in v_clusters])
    y_bands = _merge_1d([(b[1], b[3]) for b in v_clusters])
    ref_span = max(
        max((b[1] - b[0]) for b in x_bands),
        max((b[1] - b[0]) for b in y_bands),
    )

    def _compute_shifts(bands: list[tuple[float, float]]) -> list[float]:
        shifts = [0.0] * len(bands)
        cum = 0.0
        for i in range(1, len(bands)):
            actual_gap = bands[i][0] - bands[i - 1][1]
            target_gap = min(actual_gap, max(2.5, max_gap_ratio * ref_span))
            if actual_gap > target_gap:
                cum -= (actual_gap - target_gap)
            shifts[i] = cum
        return shifts

    x_shifts = _compute_shifts(x_bands)
    y_shifts = _compute_shifts(y_bands)
    if all(abs(s) < 1e-3 for s in x_shifts) and all(abs(s) < 1e-3 for s in y_shifts):
        return prims

    def _band_index(val: float, bands: list[tuple[float, float]]) -> int:
        best_i, best_d = 0, float("inf")
        for i, (a, b) in enumerate(bands):
            d = 0.0 if a <= val <= b else min(abs(val - a), abs(val - b))
            if d < best_d:
                best_d, best_i = d, i
        return best_i

    shifted: list[dict[str, Any]] = []
    for p in prims:
        pb = _single_prim_bbox(p)
        mx, my = (pb[0] + pb[2]) / 2.0, (pb[1] + pb[3]) / 2.0
        dx = x_shifts[_band_index(mx, x_bands)]
        dy = y_shifts[_band_index(my, y_bands)]
        np = dict(p)
        if p["kind"] == "line":
            np["p1"] = (p["p1"][0] + dx, p["p1"][1] + dy)
            np["p2"] = (p["p2"][0] + dx, p["p2"][1] + dy)
        else:
            np["center"] = (p["center"][0] + dx, p["center"][1] + dy)
        shifted.append(np)
    return shifted


def _has_view_on_side(
    v: tuple[float, float, float, float],
    others: list[tuple[float, float, float, float]],
    side: str,
) -> bool:
    vx0, vy0, vx1, vy1 = v
    for o in others:
        ox0, oy0, ox1, oy1 = o
        h_ov = not (ox1 < vx0 - 0.5 or ox0 > vx1 + 0.5)
        v_ov = not (oy1 < vy0 - 0.5 or oy0 > vy1 + 0.5)
        if side == "left" and v_ov and ox1 <= vx0 + 0.5:
            return True
        if side == "right" and v_ov and ox0 >= vx1 - 0.5:
            return True
        if side == "top" and h_ov and oy0 >= vy1 - 0.5:
            return True
        if side == "bottom" and h_ov and oy1 <= vy0 + 0.5:
            return True
    return False


def _arc_sweep_deg(start_deg: float, end_deg: float) -> float:
    return (end_deg - start_deg) % 360.0 or 360.0


def _group_circular_features(prims: list[dict[str, Any]], tol: float = 0.20) -> list[dict[str, Any]]:
    """Gom tat ca circle/arc dong tam thanh cac nhom dac trung tron (lo, truc, bac tru)."""
    groups: list[dict[str, Any]] = []
    for p in prims:
        if p["kind"] not in ("circle", "arc"):
            continue
        cx, cy = p["center"]
        r = float(p["radius"])
        sweep = 360.0 if p["kind"] == "circle" else _arc_sweep_deg(p["start_angle"], p["end_angle"])
        matched = None
        for g in groups:
            if math.hypot(cx - g["cx"], cy - g["cy"]) <= tol:
                matched = g
                break
        if matched is None:
            groups.append({
                "cx": cx,
                "cy": cy,
                "radii": [r],
                "circle_radii": [r] if p["kind"] == "circle" else [],
                "arc_sweeps": [(r, sweep, p.get("start_angle", 0.0), p.get("end_angle", 360.0))] if p["kind"] == "arc" else [],
                "has_circle": p["kind"] == "circle",
            })
        else:
            matched["radii"].append(r)
            if p["kind"] == "circle":
                matched["circle_radii"].append(r)
                matched["has_circle"] = True
            else:
                matched["arc_sweeps"].append((r, sweep, p.get("start_angle", 0.0), p.get("end_angle", 360.0)))

    for g in groups:
        # Compute total angular sweep per radius bucket
        r_sweeps: dict[float, float] = {}
        for r in g["circle_radii"]:
            r_sweeps[round(r, 2)] = 360.0
        for r, sw, _, _ in g["arc_sweeps"]:
            rk = round(r, 2)
            r_sweeps[rk] = min(360.0, r_sweeps.get(rk, 0.0) + sw)
        g["max_sweep"] = max(r_sweeps.values()) if r_sweeps else 0.0
        g["r_max"] = max(g["radii"])
        g["r_min"] = min(g["radii"])
        g["unique_radii"] = sorted({round(r, 2) for r in g["radii"]})
    return groups


def _generate_centerlines(
    prims: list[dict[str, Any]],
    v_clusters: list[tuple[float, float, float, float]],
    k: float,
    tx,
    ty,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Sinh day du duong tam TCVN (layer 'Duong tam') cho:
    1) Tam hinh tron / lo / bac tru dong tam (chu thap vuot bao 2,6 mm tren giay).
    2) Ranh o van (obround slots).
    3) Truc doi xung hinh tru chieu sang cac hinh chieu ke can (chieu truc giao & doi xung canh).
    Tra ve (centerline_entities, major_circle_groups)."""
    ext = 2.6 / max(k, 1e-4)  # Always ~2.6 mm overhang on paper
    groups = _group_circular_features(prims)
    raw_lines: list[tuple[str, float, float, float]] = []  # (orient 'H'|'V', fixed_coord, span0, span1)

    # 1. Detect obround / oval slots (pairs of ~180 deg semicircles of equal radius)
    semi_indices = [
        i for i, g in enumerate(groups)
        if not g["has_circle"] and len(g["arc_sweeps"]) == 1 and 165.0 <= g["arc_sweeps"][0][1] <= 195.0
    ]
    used_semi: set[int] = set()
    slot_centers: list[tuple[float, float]] = []
    for idx_a in range(len(semi_indices)):
        ia = semi_indices[idx_a]
        if ia in used_semi:
            continue
        ga = groups[ia]
        for idx_b in range(idx_a + 1, len(semi_indices)):
            ib = semi_indices[idx_b]
            if ib in used_semi:
                continue
            gb = groups[ib]
            if abs(ga["r_max"] - gb["r_max"]) > 0.25:
                continue
            dist = math.hypot(ga["cx"] - gb["cx"], ga["cy"] - gb["cy"])
            if dist > 6.0 * ga["r_max"] + 1.0:
                continue
            if abs(ga["cy"] - gb["cy"]) <= 0.25:  # Horizontal oval slot
                y0 = (ga["cy"] + gb["cy"]) / 2.0
                x_lo = min(ga["cx"], gb["cx"]) - ga["r_max"] - ext
                x_hi = max(ga["cx"], gb["cx"]) + ga["r_max"] + ext
                xm = (ga["cx"] + gb["cx"]) / 2.0
                raw_lines.append(("H", y0, x_lo, x_hi))
                raw_lines.append(("V", xm, y0 - ga["r_max"] - ext, y0 + ga["r_max"] + ext))
                slot_centers.append((xm, y0))
                used_semi.add(ia)
                used_semi.add(ib)
                break
            if abs(ga["cx"] - gb["cx"]) <= 0.25:  # Vertical oval slot
                x0 = (ga["cx"] + gb["cx"]) / 2.0
                y_lo = min(ga["cy"], gb["cy"]) - ga["r_max"] - ext
                y_hi = max(ga["cy"], gb["cy"]) + ga["r_max"] + ext
                ym = (ga["cy"] + gb["cy"]) / 2.0
                raw_lines.append(("V", x0, y_lo, y_hi))
                raw_lines.append(("H", ym, x0 - ga["r_max"] - ext, x0 + ga["r_max"] + ext))
                slot_centers.append((x0, ym))
                used_semi.add(ia)
                used_semi.add(ib)
                break

    # 2. Crosshairs on true circular features (full circles or >= 170 deg bosses/bores; skip 90 deg fillets)
    major_circles: list[dict[str, Any]] = []
    for i, g in enumerate(groups):
        if i in used_semi:
            continue
        if not (g["has_circle"] or g["max_sweep"] >= 170.0):
            continue
        major_circles.append(g)

    # On complex multi-part assemblies (>6 circular features), keep ONLY prominent circles (r_paper >= 2.5mm, top 4)
    # so tiny fastener holes/pins never create a "barcode" of overlapping centerlines!
    if len(major_circles) > 6:
        major_circles = sorted(
            [g for g in major_circles if g["r_max"] * k >= 2.5],
            key=lambda g: -g["r_max"],
        )[:4]
        slot_centers = slot_centers[:4]
        # Drop excess raw slot lines if assembly is huge
        if len(raw_lines) > 8:
            raw_lines = raw_lines[:8]

    for g in major_circles:
        cx, cy, r = g["cx"], g["cy"], g["r_max"]
        raw_lines.append(("H", cy, cx - r - ext, cx + r + ext))
        raw_lines.append(("V", cx, cy - r - ext, cy + r + ext))

    def _find_view(x: float, y: float) -> int:
        for vi, vb in enumerate(v_clusters):
            if vb[0] - 0.5 <= x <= vb[2] + 0.5 and vb[1] - 0.5 <= y <= vb[3] + 0.5:
                return vi
        return -1

    views_with_cl: set[int] = set()
    for g in major_circles:
        vi = _find_view(g["cx"], g["cy"])
        if vi >= 0:
            views_with_cl.add(vi)

    # 3. Project cylinder/hole axis centerlines into orthogonally aligned views
    proj_points = [(g["cx"], g["cy"]) for g in major_circles] + slot_centers
    for px, py in proj_points:
        src_vi = _find_view(px, py)
        for vi, vb in enumerate(v_clusters):
            if vi == src_vi:
                continue
            vx0, vy0, vx1, vy1 = vb
            # Vertically aligned view -> vertical axis centerline
            if vx0 + 0.4 < px < vx1 - 0.4 and (src_vi < 0 or vy1 < v_clusters[src_vi][1] - 0.5 or vy0 > v_clusters[src_vi][3] + 0.5):
                raw_lines.append(("V", px, vy0 - ext, vy1 + ext))
                views_with_cl.add(vi)
            # Horizontally aligned view -> horizontal axis centerline
            if vy0 + 0.4 < py < vy1 - 0.4 and (src_vi < 0 or vx1 < v_clusters[src_vi][0] - 0.5 or vx0 > v_clusters[src_vi][2] + 0.5):
                raw_lines.append(("H", py, vx0 - ext, vx1 + ext))
                views_with_cl.add(vi)

    # 4. Cylindrical side-view symmetry rule (e.g. shaft side view whose width or height == 2*R)
    known_diams = sorted({round(2.0 * r, 2) for g in major_circles for r in g["unique_radii"]})
    for vi, vb in enumerate(v_clusters):
        if vi in views_with_cl:
            continue
        vx0, vy0, vx1, vy1 = vb
        vw, vh = vx1 - vx0, vy1 - vy0
        if any(abs(vw - d) <= 0.30 for d in known_diams):
            raw_lines.append(("V", (vx0 + vx1) / 2.0, vy0 - ext, vy1 + ext))
            views_with_cl.add(vi)
        elif any(abs(vh - d) <= 0.30 for d in known_diams):
            raw_lines.append(("H", (vy0 + vy1) / 2.0, vx0 - ext, vx1 + ext))
            views_with_cl.add(vi)

    # 5. Merge overlapping collinear centerlines (within 0.4 mm on paper)
    tol_m = 0.4 / max(k, 1e-4)
    merged: list[tuple[str, float, float, float]] = []
    for orient, fc, s0, s1 in raw_lines:
        if s0 > s1:
            s0, s1 = s1, s0
        placed = False
        for idx, (mo, mfc, ms0, ms1) in enumerate(merged):
            if mo == orient and abs(mfc - fc) <= tol_m and not (s1 < ms0 - tol_m or s0 > ms1 + tol_m):
                merged[idx] = (mo, (mfc + fc) / 2.0, min(ms0, s0), max(ms1, s1))
                placed = True
                break
        if not placed:
            merged.append((orient, fc, s0, s1))

    cl_entities: list[dict[str, Any]] = []
    for orient, fc, s0, s1 in merged:
        if orient == "H":
            cl_entities.append({
                "type": "line",
                "layer": "Duong tam",
                "start": [tx(s0), ty(fc)],
                "end": [tx(s1), ty(fc)],
            })
        else:
            cl_entities.append({
                "type": "line",
                "layer": "Duong tam",
                "start": [tx(fc), ty(s0)],
                "end": [tx(fc), ty(s1)],
            })
    return cl_entities, major_circles


def _match_dossier_dim(
    val_mm: float,
    dossier_dims: list[dict[str, Any]] | None,
    prefer_diam: bool = False,
) -> dict[str, Any] | None:
    """Tim kich thuoc tuong ung trong dossier Inventor (kem ky hieu Ø va dung sai neu co)."""
    if not dossier_dims:
        return None
    cands = []
    for d in dossier_dims:
        mv = d.get("model_value_mm")
        if mv is None:
            continue
        if abs(float(mv) - val_mm) <= 0.15:
            txt = str(d.get("text", "") or "")
            ftxt = str(d.get("formatted_text", "") or "")
            is_d = ("Ø" in txt) or ("Ø" in ftxt) or txt.startswith("n")
            cands.append((0 if (is_d == prefer_diam) else 1, is_d, d))
    if not cands:
        return None
    cands.sort(key=lambda x: x[0])
    _, is_d, best = cands[0]
    out: dict[str, Any] = {"is_diam": is_d, "raw": best}
    fit = str(best.get("hole_tolerance") or best.get("shaft_tolerance") or best.get("fit") or "").strip()
    if fit:
        out["fit"] = fit
    up, lo = best.get("tol_upper_mm"), best.get("tol_lower_mm")
    if up is not None and lo is not None and (abs(float(up)) > 1e-6 or abs(float(lo)) > 1e-6):
        out["tolerance"] = {"upper": float(up), "lower": float(lo)}
    return out


def _apply_diam_and_tol(
    dim_entity: dict[str, Any],
    val_mm: float,
    dossier_dims: list[dict[str, Any]] | None,
    known_diams: set[float],
    force_diam: bool = False,
) -> dict[str, Any]:
    """Tu dong gan tien to Ø (neu la truc/lo tron) va dung sai truc/lo (neu co trong Inventor)."""
    is_cyl = force_diam or any(abs(val_mm - d) <= 0.20 for d in known_diams)
    info = _match_dossier_dim(val_mm, dossier_dims, prefer_diam=is_cyl)
    use_diam = force_diam or (info["is_diam"] if info else False)
    if use_diam and dim_entity["type"] == "linear_dimension":
        dim_entity["text"] = f"Ø{val_mm:.1f}".replace(".", ",")
    if info:
        if info.get("fit"):
            dim_entity["fit"] = info["fit"]
        elif info.get("tolerance"):
            dim_entity["tolerance"] = info["tolerance"]
    return dim_entity


def compose_operation_sketch(
    dxf_path: Path | str,
    machined_selectors: list[dict[str, Any]] | None = None,
    fixture_placements: list[dict[str, Any]] | None = None,
    op_dimensions: list[dict[str, Any]] | None = None,
    sketch_zone: list[float] | None = None,
    pad_xy: tuple[float, float] = (10.5, 9.5),
    show_stock_allowance_mm: float = 0.0,
    auto_overall_dims: bool = False,
    compact_views: bool = True,
    base_layer: str = "Net manh",
    auto_centerlines: bool = True,
    auto_feature_dims: bool = True,
    max_feature_dims: int = 2,
    dossier_dims: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Bien dich DXF 1:1 thanh sketch_entities + sketch_inserts chuan stv.dwg/1.0."""
    prims = _extract_primitives(Path(dxf_path))
    if compact_views:
        prims = _compact_orthographic_views(prims)
    bbox = _prim_bbox(prims)
    xmin, ymin, xmax, ymax = bbox
    gw = max(xmax - xmin, 1e-3)
    gh = max(ymax - ymin, 1e-3)

    zone = sketch_zone or _load_sketch_zone()
    zx0, zy0, zx1, zy1 = zone
    avail_w = max((zx1 - zx0) - 2 * pad_xy[0], 20.0)
    avail_h = max((zy1 - zy0) - 2 * pad_xy[1], 20.0)

    k = min(avail_w / gw, avail_h / gh)
    # Round scale cleanly to 4 decimals (prevent tiny floating drift)
    k = round(k, 4)
    sw, sh = gw * k, gh * k
    ox = (zx0 + zx1) / 2.0 - sw / 2.0
    oy = (zy0 + zy1) / 2.0 - sh / 2.0

    def tx(x: float) -> float:
        return round(ox + (x - xmin) * k, 3)

    def ty(y: float) -> float:
        return round(oy + (y - ymin) * k, 3)

    part_box = (round(ox, 3), round(oy, 3), round(ox + sw, 3), round(oy + sh, 3))
    entities: list[dict[str, Any]] = []
    machined_count = 0

    # Optional rough stock outline (dashed/thin around part)
    if show_stock_allowance_mm > 0:
        d_s = round(show_stock_allowance_mm * k, 3)
        entities.append({
            "type": "rectangle",
            "layer": "Phu tro",
            "p1": [round(part_box[0] - d_s, 3), round(part_box[1] - d_s, 3)],
            "p2": [round(part_box[2] + d_s, 3), round(part_box[3] + d_s, 3)],
        })

    # Emit part geometry: thin/bold base contour vs bold red 0.7mm machined surfaces
    # On massive multi-part assembly DXFs (>1500 prims), filter invisible sub-0.25mm micro-segments on paper
    # (e.g. SMD PCB pins/bolt threads) for 8x faster AutoCAD compilation and cleaner PDF rendering.
    filter_micro = len(prims) > 1500
    sels = machined_selectors or []
    for p in prims:
        if filter_micro:
            if p["kind"] == "line" and math.dist(p["p1"], p["p2"]) * k < 0.28:
                continue
            if p["kind"] in ("circle", "arc") and p["radius"] * k < 0.18:
                continue
        is_mach = _matches_machined(p, bbox, sels)
        if is_mach:
            layer = "Be mat gia cong"
            machined_count += 1
        elif p["is_center"]:
            layer = "Duong tam"
        else:
            layer = base_layer

        if p["kind"] == "line":
            entities.append({
                "type": "line",
                "layer": layer,
                "start": [tx(p["p1"][0]), ty(p["p1"][1])],
                "end": [tx(p["p2"][0]), ty(p["p2"][1])],
            })
        elif p["kind"] == "circle":
            entities.append({
                "type": "circle",
                "layer": layer,
                "center": [tx(p["center"][0]), ty(p["center"][1])],
                "radius": round(p["radius"] * k, 3),
            })
        elif p["kind"] == "arc":
            entities.append({
                "type": "arc",
                "layer": layer,
                "center": [tx(p["center"][0]), ty(p["center"][1])],
                "radius": round(p["radius"] * k, 3),
                "start_angle": round(p["start_angle"], 2),
                "end_angle": round(p["end_angle"], 2),
            })

    # Emit operational dimensions with true 1:1 measure_factor = 1/k
    inv_k = round(1.0 / k, 6)
    for dim in (op_dimensions or []):
        mode = dim.get("mode", "custom")
        if mode == "overall_length":
            entities.append({
                "type": "linear_dimension",
                "layer": "Kich thuoc",
                "p1": [part_box[0], part_box[3]],
                "p2": [part_box[2], part_box[3]],
                "dimline": [(part_box[0] + part_box[2]) / 2.0, round(part_box[3] + 9.0, 3)],
                "measure_factor": inv_k,
                "decimals": int(dim.get("decimals", 1)),
                **({"text": dim["text"]} if dim.get("text") else {}),
            })
        elif mode == "overall_height":
            entities.append({
                "type": "linear_dimension",
                "layer": "Kich thuoc",
                "p1": [part_box[2], part_box[1]],
                "p2": [part_box[2], part_box[3]],
                "dimline": [round(part_box[2] + 9.0, 3), (part_box[1] + part_box[3]) / 2.0],
                "angle": 90,
                "measure_factor": inv_k,
                "decimals": int(dim.get("decimals", 1)),
                **({"text": dim["text"]} if dim.get("text") else {}),
            })
        elif mode == "norm_linear":
            p1n = dim["p1_norm"]
            p2n = dim["p2_norm"]
            p1 = [round(part_box[0] + p1n[0] * sw, 3), round(part_box[1] + p1n[1] * sh, 3)]
            p2 = [round(part_box[0] + p2n[0] * sw, 3), round(part_box[1] + p2n[1] * sh, 3)]
            ang = float(dim.get("angle", 0))
            off = float(dim.get("offset", 9.0))
            if abs(ang - 90) < 1e-3:
                dl = [round(max(p1[0], p2[0]) + off, 3), round((p1[1] + p2[1]) / 2.0, 3)]
            else:
                dl = [round((p1[0] + p2[0]) / 2.0, 3), round(max(p1[1], p2[1]) + off, 3)]
            entities.append({
                "type": "linear_dimension",
                "layer": "Kich thuoc",
                "p1": p1,
                "p2": p2,
                "dimline": dl,
                "angle": ang,
                "measure_factor": inv_k,
                "decimals": int(dim.get("decimals", 1)),
                **({"text": dim["text"]} if dim.get("text") else {}),
            })

    # Generate full TCVN centerlines (circles, slots, projected cylinder axes)
    v_clusters = _cluster_view_bboxes(prims, gap_mm=max(1.5, min(gw, gh) * 0.04))
    major_circles: list[dict[str, Any]] = []
    if auto_centerlines:
        cl_ents, major_circles = _generate_centerlines(prims, v_clusters, k, tx, ty)
        entities.extend(cl_ents)
    else:
        major_circles = [g for g in _group_circular_features(prims) if g["has_circle"] or g["max_sweep"] >= 170.0]

    known_diams = {round(2.0 * r, 2) for g in major_circles for r in g["unique_radii"]}

    # Track occupied outer dim sides so feature dims use clean two-tier TCVN parallel layout without overlap
    step_dim_used = False
    added_feat_dims = 0
    outer_dim_vals: list[float] = []

    def _find_best_step_in_view(
        v_box: tuple[float, float, float, float],
        axis: str,
        total_span: float,
    ) -> tuple[float, float] | None:
        """Tim bac/vai kich thuoc noi bat trong hinh chieu khop voi dossier Inventor (15%..82% bao)."""
        vx0, vy0, vx1, vy1 = v_box
        cands: list[tuple[int, float, float]] = []
        # Collect internal horizontal (for Y step) or vertical (for X step) line coordinates
        coords: list[float] = []
        for p in prims:
            if p["kind"] != "line" or p["is_center"]:
                continue
            x1, y1 = p["p1"]
            x2, y2 = p["p2"]
            if not (vx0 - 0.3 <= min(x1, x2) and max(x1, x2) <= vx1 + 0.3 and vy0 - 0.3 <= min(y1, y2) and max(y1, y2) <= vy1 + 0.3):
                continue
            if axis == "Y" and abs(y2 - y1) <= 0.15 and abs(x2 - x1) >= 0.18 * (vx1 - vx0):
                coords.append((y1 + y2) / 2.0)
            elif axis == "X" and abs(x2 - x1) <= 0.15 and abs(y2 - y1) >= 0.18 * (vy1 - vy0):
                coords.append((x1 + x2) / 2.0)
        # Also include circle center Y/X (e.g. hole center coordinate 22.5 or 13.0 on plate)
        for g in major_circles:
            if vx0 + 0.5 < g["cx"] < vx1 - 0.5 and vy0 + 0.5 < g["cy"] < vy1 - 0.5:
                coords.append(g["cy"] if axis == "Y" else g["cx"])

        lo_bound = vy0 if axis == "Y" else vx0
        hi_bound = vy1 if axis == "Y" else vx1
        seen: list[float] = []
        for c in coords:
            if any(abs(c - s) <= 0.25 for s in seen):
                continue
            seen.append(c)
            d_from_lo = c - lo_bound
            d_from_hi = hi_bound - c
            for dist, p_start, p_end in ((d_from_lo, lo_bound, c), (d_from_hi, c, hi_bound)):
                if not (0.16 * total_span <= dist <= 0.80 * total_span) or dist < 2.2:
                    continue
                if any(abs(dist - ov) <= 0.4 for ov in outer_dim_vals):
                    continue
                m = _match_dossier_dim(dist, dossier_dims, prefer_diam=False)
                if m is not None and not m["is_diam"]:
                    # Prefer step cleanly closer to ~35-55% of total span
                    prio = abs(dist / total_span - 0.45)
                    cands.append((prio, p_start, p_end))
        if not cands:
            return None
        cands.sort(key=lambda x: x[0])
        return (cands[0][1], cands[0][2])

    def _view_contour_points(v_box: tuple[float, float, float, float]) -> list[tuple[float, float]]:
        """Thu thap tap diem that tren bien dang hinh hoc (dinh LINE + diem cuc CIRCLE/ARC) cua hinh chieu."""
        vx0, vy0, vx1, vy1 = v_box
        pts: list[tuple[float, float]] = []
        for p in prims:
            if p["is_center"]:
                continue
            pb = _single_prim_bbox(p)
            if pb[2] < vx0 - 0.5 or pb[0] > vx1 + 0.5 or pb[3] < vy0 - 0.5 or pb[1] > vy1 + 0.5:
                continue
            if p["kind"] == "line":
                pts.append(p["p1"])
                pts.append(p["p2"])
            elif p["kind"] == "circle":
                cx, cy = p["center"]
                r = p["radius"]
                pts.extend([(cx - r, cy), (cx + r, cy), (cx, cy - r), (cx, cy + r)])
            elif p["kind"] == "arc":
                cx, cy = p["center"]
                r = p["radius"]
                sa, ea = float(p["start_angle"]) % 360.0, float(p["end_angle"]) % 360.0
                for ang in (sa, ea):
                    rad = math.radians(ang)
                    pts.append((cx + r * math.cos(rad), cy + r * math.sin(rad)))
                sw = _arc_sweep_deg(sa, ea)
                for card in (0.0, 90.0, 180.0, 270.0):
                    if ((card - sa) % 360.0) <= sw + 1e-3:
                        rad = math.radians(card)
                        pts.append((cx + r * math.cos(rad), cy + r * math.sin(rad)))
        return pts

    def _snap_edge_pt(
        v_box: tuple[float, float, float, float],
        axis: str,
        target_val: float,
        prefer: str,
    ) -> list[float]:
        """Giong sat diem p1/p2 vao dung dinh/tiep diem bien dang that (khong dat lo lung o goc bbox!).
        axis='X': tim diem co x ~ target_val, chon y lon nhat ('top') hoac nho nhat ('bottom').
        axis='Y': tim diem co y ~ target_val, chon x nho nhat ('left') hoac lon nhat ('right')."""
        vx0, vy0, vx1, vy1 = v_box
        pts = _view_contour_points(v_box)
        tol = max(0.25, 0.008 * max(vx1 - vx0, vy1 - vy0))
        if axis == "X":
            near = [pt for pt in pts if abs(pt[0] - target_val) <= tol]
            if near:
                best = max(near, key=lambda q: q[1]) if prefer == "top" else min(near, key=lambda q: q[1])
                return [tx(target_val), ty(best[1])]
            return [tx(target_val), ty(vy1 if prefer == "top" else vy0)]
        else:
            near = [pt for pt in pts if abs(pt[1] - target_val) <= tol]
            if near:
                best = min(near, key=lambda q: q[0]) if prefer == "left" else max(near, key=lambda q: q[0])
                return [tx(best[0]), ty(target_val)]
            return [tx(vx0 if prefer == "left" else vx1), ty(target_val)]

    # Auto overall bounding dimensions snapped strictly to REAL contour vertices (with DIMEXO=0!)
    if auto_overall_dims and v_clusters:
        v0 = v_clusters[0]
        others0 = v_clusters[1:]
        vx0, vy0, vx1, vy1 = v0
        sx0, sy0, sx1, sy1 = tx(vx0), ty(vy0), tx(vx1), ty(vy1)
        w_true, h_true = vx1 - vx0, vy1 - vy0
        outer_dim_vals.extend([w_true, h_true])

        w_was_diam = False
        if w_true >= 1.0:
            if not _has_view_on_side(v0, others0, "top"):
                de = {
                    "type": "linear_dimension",
                    "layer": "Kich thuoc",
                    "p1": _snap_edge_pt(v0, "X", vx0, "top"),
                    "p2": _snap_edge_pt(v0, "X", vx1, "top"),
                    "dimline": [round((sx0 + sx1) / 2.0, 3), round(min(zy1 - 1.5, sy1 + 5.5), 3)],
                    "measure_factor": inv_k,
                    "decimals": 1,
                }
            else:
                de = {
                    "type": "linear_dimension",
                    "layer": "Kich thuoc",
                    "p1": _snap_edge_pt(v0, "X", vx0, "bottom"),
                    "p2": _snap_edge_pt(v0, "X", vx1, "bottom"),
                    "dimline": [round((sx0 + sx1) / 2.0, 3), round(max(zy0 + 1.5, sy0 - 5.5), 3)],
                    "measure_factor": inv_k,
                    "decimals": 1,
                }
            de = _apply_diam_and_tol(de, w_true, dossier_dims, known_diams)
            w_was_diam = "Ø" in str(de.get("text", ""))
            entities.append(de)

        if h_true >= 1.0 and not (w_was_diam and abs(h_true - w_true) <= 0.25):
            # Check if we can pair a clean inner-tier Y-step dim ONLY when outer dim has >= 4.5mm clearance from panel edge
            can_left_tier = (not _has_view_on_side(v0, others0, "left")) and (sx0 - 10.0 >= zx0 + 4.5)
            can_right_tier = _has_view_on_side(v0, others0, "left") and (not _has_view_on_side(v0, others0, "right")) and (sx1 + 10.0 <= zx1 - 4.5)
            y_step = _find_best_step_in_view(v0, "Y", h_true) if (auto_feature_dims and max_feature_dims > added_feat_dims and (can_left_tier or can_right_tier)) else None
            outer_off = 9.5 if y_step else 6.0
            if not _has_view_on_side(v0, others0, "left"):
                if y_step:
                    st_e = {
                        "type": "linear_dimension",
                        "layer": "Kich thuoc",
                        "p1": _snap_edge_pt(v0, "Y", y_step[0], "left"),
                        "p2": _snap_edge_pt(v0, "Y", y_step[1], "left"),
                        "dimline": [round(max(zx0 + 2.0, sx0 - 4.8), 3), round((ty(y_step[0]) + ty(y_step[1])) / 2.0, 3)],
                        "angle": 90,
                        "measure_factor": inv_k,
                        "decimals": 1,
                    }
                    entities.append(_apply_diam_and_tol(st_e, abs(y_step[1] - y_step[0]), dossier_dims, set()))
                    added_feat_dims += 1
                    step_dim_used = True
                de = {
                    "type": "linear_dimension",
                    "layer": "Kich thuoc",
                    "p1": _snap_edge_pt(v0, "Y", vy0, "left"),
                    "p2": _snap_edge_pt(v0, "Y", vy1, "left"),
                    "dimline": [round(max(zx0 + 2.0, sx0 - outer_off), 3), round((sy0 + sy1) / 2.0, 3)],
                    "angle": 90,
                    "measure_factor": inv_k,
                    "decimals": 1,
                }
            elif not _has_view_on_side(v0, others0, "right"):
                if y_step:
                    st_e = {
                        "type": "linear_dimension",
                        "layer": "Kich thuoc",
                        "p1": _snap_edge_pt(v0, "Y", y_step[0], "right"),
                        "p2": _snap_edge_pt(v0, "Y", y_step[1], "right"),
                        "dimline": [round(min(zx1 - 2.0, sx1 + 4.8), 3), round((ty(y_step[0]) + ty(y_step[1])) / 2.0, 3)],
                        "angle": 90,
                        "measure_factor": inv_k,
                        "decimals": 1,
                    }
                    entities.append(_apply_diam_and_tol(st_e, abs(y_step[1] - y_step[0]), dossier_dims, set()))
                    added_feat_dims += 1
                    step_dim_used = True
                de = {
                    "type": "linear_dimension",
                    "layer": "Kich thuoc",
                    "p1": _snap_edge_pt(v0, "Y", vy0, "right"),
                    "p2": _snap_edge_pt(v0, "Y", vy1, "right"),
                    "dimline": [round(min(zx1 - 2.0, sx1 + outer_off), 3), round((sy0 + sy1) / 2.0, 3)],
                    "angle": 90,
                    "measure_factor": inv_k,
                    "decimals": 1,
                }
            else:
                de = {
                    "type": "linear_dimension",
                    "layer": "Kich thuoc",
                    "p1": _snap_edge_pt(v0, "Y", vy0, "left"),
                    "p2": _snap_edge_pt(v0, "Y", vy1, "left"),
                    "dimline": [round(max(zx0 + 2.0, part_box[0] - 6.5), 3), round((sy0 + sy1) / 2.0, 3)],
                    "angle": 90,
                    "measure_factor": inv_k,
                    "decimals": 1,
                }
            entities.append(_apply_diam_and_tol(de, h_true, dossier_dims, known_diams))

        # Dimension a distinct 3rd overall dimension from a secondary view snapped to its REAL contour vertices
        for idx_u in range(1, len(v_clusters)):
            vu = v_clusters[idx_u]
            others_u = [v_clusters[j] for j in range(len(v_clusters)) if j != idx_u]
            ux0, uy0, ux1, uy1 = vu
            uw_true, uh_true = ux1 - ux0, uy1 - uy0
            s2x0, s2y0, s2x1, s2y1 = tx(ux0), ty(uy0), tx(ux1), ty(uy1)
            if uw_true >= 1.0 and abs(uw_true - w_true) > 0.4 and abs(uw_true - h_true) > 0.4:
                outer_dim_vals.append(uw_true)
                if not _has_view_on_side(vu, others_u, "top"):
                    de = {
                        "type": "linear_dimension",
                        "layer": "Kich thuoc",
                        "p1": _snap_edge_pt(vu, "X", ux0, "top"),
                        "p2": _snap_edge_pt(vu, "X", ux1, "top"),
                        "dimline": [round((s2x0 + s2x1) / 2.0, 3), round(min(zy1 - 1.5, s2y1 + 5.5), 3)],
                        "measure_factor": inv_k,
                        "decimals": 1,
                    }
                else:
                    de = {
                        "type": "linear_dimension",
                        "layer": "Kich thuoc",
                        "p1": _snap_edge_pt(vu, "X", ux0, "bottom"),
                        "p2": _snap_edge_pt(vu, "X", ux1, "bottom"),
                        "dimline": [round((s2x0 + s2x1) / 2.0, 3), round(max(zy0 + 1.5, s2y0 - 5.5), 3)],
                        "measure_factor": inv_k,
                        "decimals": 1,
                    }
                entities.append(_apply_diam_and_tol(de, uw_true, dossier_dims, known_diams))
                # If no step dim yet, try a clean X-step on the free bottom of vu (e.g. Nắp chặn 2,8 mm)
                if auto_feature_dims and not step_dim_used and added_feat_dims < max_feature_dims and not _has_view_on_side(vu, others_u, "bottom"):
                    x_step = _find_best_step_in_view(vu, "X", uw_true)
                    if x_step:
                        st_e = {
                            "type": "linear_dimension",
                            "layer": "Kich thuoc",
                            "p1": _snap_edge_pt(vu, "X", x_step[0], "bottom"),
                            "p2": _snap_edge_pt(vu, "X", x_step[1], "bottom"),
                            "dimline": [round((tx(x_step[0]) + tx(x_step[1])) / 2.0, 3), round(max(zy0 + 1.5, s2y0 - 5.0), 3)],
                            "measure_factor": inv_k,
                            "decimals": 1,
                        }
                        entities.append(_apply_diam_and_tol(st_e, abs(x_step[1] - x_step[0]), dossier_dims, set()))
                        added_feat_dims += 1
                        step_dim_used = True
                break
            if uh_true >= 1.0 and abs(uh_true - w_true) > 0.4 and abs(uh_true - h_true) > 0.4:
                outer_dim_vals.append(uh_true)
                y_step_u = _find_best_step_in_view(vu, "Y", uh_true) if (auto_feature_dims and not step_dim_used and added_feat_dims < max_feature_dims) else None
                u_off = 9.5 if y_step_u else 6.0
                if not _has_view_on_side(vu, others_u, "right"):
                    if y_step_u:
                        st_e = {
                            "type": "linear_dimension",
                            "layer": "Kich thuoc",
                            "p1": _snap_edge_pt(vu, "Y", y_step_u[0], "right"),
                            "p2": _snap_edge_pt(vu, "Y", y_step_u[1], "right"),
                            "dimline": [round(min(zx1 - 2.0, s2x1 + 4.8), 3), round((ty(y_step_u[0]) + ty(y_step_u[1])) / 2.0, 3)],
                            "angle": 90,
                            "measure_factor": inv_k,
                            "decimals": 1,
                        }
                        entities.append(_apply_diam_and_tol(st_e, abs(y_step_u[1] - y_step_u[0]), dossier_dims, set()))
                        added_feat_dims += 1
                        step_dim_used = True
                    de = {
                        "type": "linear_dimension",
                        "layer": "Kich thuoc",
                        "p1": _snap_edge_pt(vu, "Y", uy0, "right"),
                        "p2": _snap_edge_pt(vu, "Y", uy1, "right"),
                        "dimline": [round(min(zx1 - 2.0, s2x1 + u_off), 3), round((s2y0 + s2y1) / 2.0, 3)],
                        "angle": 90,
                        "measure_factor": inv_k,
                        "decimals": 1,
                    }
                elif not _has_view_on_side(vu, others_u, "left"):
                    de = {
                        "type": "linear_dimension",
                        "layer": "Kich thuoc",
                        "p1": _snap_edge_pt(vu, "Y", uy0, "left"),
                        "p2": _snap_edge_pt(vu, "Y", uy1, "left"),
                        "dimline": [round(max(zx0 + 2.0, s2x0 - 6.0), 3), round((s2y0 + s2y1) / 2.0, 3)],
                        "angle": 90,
                        "measure_factor": inv_k,
                        "decimals": 1,
                    }
                entities.append(_apply_diam_and_tol(de, uh_true, dossier_dims, known_diams))
                break

    # Selective internal hole/bore diameter_dimension (max 1 primary hole so drawing stays clean & uncluttered)
    if auto_feature_dims and max_feature_dims > 0 and added_feat_dims < max_feature_dims and major_circles:
        hole_cands = []
        for g in major_circles:
            for r in g["unique_radii"]:
                d_val = 2.0 * r
                # Prefer internal bore/hole smaller than overall outer dim (skip duplicates of overall dims)
                if d_val < 2.0 or any(abs(d_val - ov) <= 0.35 for ov in outer_dim_vals):
                    continue
                is_full_c = any(abs(cr - r) <= 0.15 for cr in g["circle_radii"])
                m = _match_dossier_dim(d_val, dossier_dims, prefer_diam=True)
                score = (0 if (is_full_c and m) else (1 if is_full_c else 2), -d_val)
                hole_cands.append((score, g, r, d_val))
        if hole_cands:
            hole_cands.sort(key=lambda x: x[0])
            _, g_h, r_h, d_val = hole_cands[0]
            cx_p, cy_p = tx(g_h["cx"]), ty(g_h["cy"])
            r_p = r_h * k
            r_out_p = g_h["r_max"] * k
            # Choose clearest 45-deg quadrant inside sketch_zone away from other views
            best_ang, best_clear = -45.0, -1e9
            for ang_deg in (-45.0, -135.0, 45.0, 135.0):
                ar = math.radians(ang_deg)
                dist_out = max(r_out_p + 7.5, r_p + 8.5)
                lx = cx_p + dist_out * math.cos(ar)
                ly = cy_p + dist_out * math.sin(ar)
                if not (zx0 + 6.0 <= lx <= zx1 - 6.0 and zy0 + 4.0 <= ly <= zy1 - 4.0):
                    continue
                # Margin from other view boxes (scaled)
                min_d = 999.0
                for vb in v_clusters:
                    bx0, by0, bx1, by1 = tx(vb[0]), ty(vb[1]), tx(vb[2]), ty(vb[3])
                    if bx0 - 1.0 <= cx_p <= bx1 + 1.0 and by0 - 1.0 <= cy_p <= by1 + 1.0:
                        continue  # skip own view
                    dx_v = max(bx0 - lx, 0.0, lx - bx1)
                    dy_v = max(by0 - ly, 0.0, ly - by1)
                    min_d = min(min_d, math.hypot(dx_v, dy_v))
                if min_d > best_clear:
                    best_clear = min_d
                    best_ang = ang_deg
            ar = math.radians(best_ang)
            dist_out = max(r_out_p + 7.5, r_p + 8.5)
            chord_pt = [round(cx_p + r_p * math.cos(ar), 3), round(cy_p + r_p * math.sin(ar), 3)]
            txt_pt = [
                round(min(zx1 - 5.0, max(zx0 + 5.0, cx_p + dist_out * math.cos(ar))), 3),
                round(min(zy1 - 3.0, max(zy0 + 3.0, cy_p + dist_out * math.sin(ar))), 3),
            ]
            hd = {
                "type": "diameter_dimension",
                "layer": "Kich thuoc",
                "center": [cx_p, cy_p],
                "chord": chord_pt,
                "text_point": txt_pt,
                "measure_factor": inv_k,
                "decimals": 1,
            }
            entities.append(_apply_diam_and_tol(hd, d_val, dossier_dims, known_diams, force_diam=True))
            added_feat_dims += 1

    # Emit fixture & tool block inserts anchored to scaled part_box (keep W upright when rotated!)
    inserts: list[dict[str, Any]] = []
    for fp in (fixture_placements or []):
        pt = _anchor_point(part_box, fp.get("anchor", "center"), float(fp.get("dx", 0.0)), float(fp.get("dy", 0.0)))
        bname = fp["block"]
        rot = float(fp.get("rotation", 0.0))
        sc = float(fp.get("scale", 1.0))
        if bname == "STV_GA_LUC_KEP_W" and abs(rot % 360.0) > 1.0:
            # Use arrow-only block rotated + separate upright 'W' text so 'W' is never sideways
            inserts.append({
                "type": "insert",
                "layer": "Ky hieu ga dat",
                "name": "STV_GA_LUC_KEP_ARROW",
                "point": pt,
                "scale": sc,
                "rotation": rot,
            })
            rad = math.radians(rot + 90.0)
            wx = round(pt[0] + math.cos(rad) * 6.5 * sc, 3)
            wy = round(pt[1] + math.sin(rad) * 6.5 * sc + 3.2, 3)
            entities.append({
                "type": "text",
                "layer": "Chu",
                "point": [wx, wy],
                "text": "W",
                "height": 2.8,
                "align": "giua",
            })
        else:
            inserts.append({
                "type": "insert",
                "layer": "Ky hieu ga dat",
                "name": bname,
                "point": pt,
                "scale": sc,
                "rotation": rot,
            })

    return {
        "scale": k,
        "measure_factor": inv_k,
        "source_bbox_mm": [round(v, 3) for v in bbox],
        "part_box_on_sheet": list(part_box),
        "total_primitives": len(prims),
        "machined_primitives": machined_count,
        "sketch_entities": entities,
        "sketch_inserts": inserts,
    }


def main():
    ap = argparse.ArgumentParser(description="STV Operation Sketch Composer (DXF 1:1 -> stv.dwg/1.0 sketch)")
    ap.add_argument("--dxf", required=True, help="Duong dan DXF 1:1")
    ap.add_argument("--config", help="File JSON cau hinh selectors/fixtures/dimensions")
    ap.add_argument("--out", required=True, help="File JSON ket qua sketch")
    a = ap.parse_args()

    cfg = json.loads(Path(a.config).read_text(encoding="utf-8")) if a.config else {}
    res = compose_operation_sketch(
        Path(a.dxf),
        machined_selectors=cfg.get("machined_selectors"),
        fixture_placements=cfg.get("fixture_placements"),
        op_dimensions=cfg.get("op_dimensions"),
        show_stock_allowance_mm=float(cfg.get("show_stock_allowance_mm", 0.0)),
    )
    out_p = Path(a.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"STATUS: OK | scale={res['scale']} | prims={res['total_primitives']} | machined_red={res['machined_primitives']} | fixtures={len(res['sketch_inserts'])}")
    print(f"OUT: {out_p}")


if __name__ == "__main__":
    main()
