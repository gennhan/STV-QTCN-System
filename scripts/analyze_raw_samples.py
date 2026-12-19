# -*- coding: utf-8 -*-
"""Phan tich chuyen sau file DXF cache cua mau QTCN co quan (templates_cad/raw_samples).
Doc Mau_QTCN_1_cache.dxf va Mau_QTCN_1.profile.json, xuat bao cao cau truc block,
khung bieu mau (Bia, PTT, PNC, PLR, ...) va ky hieu ga dat ra thu muc analysis/.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import ezdxf

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "templates_cad" / "raw_samples"
ANALYSIS_DIR = ROOT / "templates_cad" / "dwt_generated" / "analysis"
DWG_PATH = RAW_DIR / "Mau QTCN 1.dwg"
DXF_PATH = ANALYSIS_DIR / "Mau_QTCN_1_cache.dxf"
PROFILE_PATH = ANALYSIS_DIR / "Mau_QTCN_1.profile.json"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_text(s: str) -> str:
    if not s:
        return ""
    # Strip basic MTEXT formatting codes
    s = re.sub(r"\\P", " | ", s)
    s = re.sub(r"\\[A-Za-z][^;]*;", "", s)
    s = s.replace("{", "").replace("}", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def entity_bbox_simple(e):
    t = e.dxftype()
    pts = []
    try:
        if t == "LINE":
            pts = [(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)]
        elif t == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in e.get_points("xy")]
        elif t == "POLYLINE":
            pts = [(v.dxf.location.x, v.dxf.location.y) for v in e.vertices]
        elif t in ("CIRCLE", "ARC"):
            cx, cy = e.dxf.center.x, e.dxf.center.y
            r = e.dxf.radius
            pts = [(cx - r, cy - r), (cx + r, cy + r)]
        elif t in ("TEXT", "MTEXT", "ATTDEF", "ATTRIB", "INSERT", "POINT"):
            loc = e.dxf.insert if hasattr(e.dxf, "insert") else e.dxf.location
            pts = [(loc.x, loc.y)]
        elif t == "SOLID":
            pts = [
                (e.dxf.vtx0.x, e.dxf.vtx0.y),
                (e.dxf.vtx1.x, e.dxf.vtx1.y),
                (e.dxf.vtx2.x, e.dxf.vtx2.y),
                (e.dxf.vtx3.x, e.dxf.vtx3.y),
            ]
    except Exception:
        pass
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def merge_bbox(b1, b2):
    if b1 is None:
        return b2
    if b2 is None:
        return b1
    return (min(b1[0], b2[0]), min(b1[1], b2[1]), max(b1[2], b2[2]), max(b1[3], b2[3]))


def main():
    dwg_sha = sha256_file(DWG_PATH)
    prof = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    prof_sha = prof.get("sha256") or prof.get("dinh_danh", {}).get("sha256", "")
    sha_match = bool(prof_sha and dwg_sha.startswith(prof_sha.rstrip("…")))

    doc = ezdxf.readfile(str(DXF_PATH))
    msp = doc.modelspace()

    # Count inserts in modelspace + scales
    insert_counts = Counter()
    insert_scales = defaultdict(Counter)
    insert_positions = defaultdict(list)
    msp_types = Counter()
    msp_texts = []

    for e in msp:
        et = e.dxftype()
        msp_types[et] += 1
        if et == "INSERT":
            bn = e.dxf.name
            insert_counts[bn] += 1
            sx = round(float(getattr(e.dxf, "xscale", 1.0)), 3)
            sy = round(float(getattr(e.dxf, "yscale", 1.0)), 3)
            rot = round(float(getattr(e.dxf, "rotation", 0.0)), 1)
            insert_scales[bn][(sx, sy, rot)] += 1
            ix, iy = float(e.dxf.insert.x), float(e.dxf.insert.y)
            attribs = {}
            for att in e.attribs:
                attribs[att.dxf.tag] = clean_text(att.dxf.text)
            insert_positions[bn].append({"x": round(ix, 2), "y": round(iy, 2), "sx": sx, "sy": sy, "rot": rot, "attribs": attribs})
        elif et in ("TEXT", "MTEXT"):
            txt = clean_text(e.dxf.text if et == "TEXT" else e.text)
            if txt:
                loc = e.dxf.insert
                h = round(float(getattr(e.dxf, "height", getattr(e.dxf, "char_height", 0.0))), 2)
                msp_texts.append((round(loc.x, 2), round(loc.y, 2), h, txt))

    # Inspect all non-anonymous blocks
    blocks_info = []
    for blk in doc.blocks:
        bn = blk.name
        if bn.startswith("*Model_Space") or bn.startswith("*Paper_Space") or bn.startswith("*D") or bn.startswith("*X"):
            continue
        bb = None
        ec = Counter()
        texts = []
        attdefs = []
        sub_inserts = Counter()
        for e in blk:
            et = e.dxftype()
            ec[et] += 1
            bb = merge_bbox(bb, entity_bbox_simple(e))
            if et == "TEXT":
                t = clean_text(e.dxf.text)
                if t:
                    texts.append(t)
            elif et == "MTEXT":
                t = clean_text(e.text)
                if t:
                    texts.append(t)
            elif et == "ATTDEF":
                attdefs.append(e.dxf.tag)
            elif et == "INSERT":
                sub_inserts[e.dxf.name] += 1
        w = round(bb[2] - bb[0], 2) if bb else 0.0
        h = round(bb[3] - bb[1], 2) if bb else 0.0
        blocks_info.append({
            "name": bn,
            "msp_inserts": insert_counts.get(bn, 0),
            "scales": {f"{k[0]}x{k[1]}@{k[2]}": v for k, v in insert_scales[bn].most_common(5)},
            "entity_count": sum(ec.values()),
            "entity_types": dict(ec),
            "bbox": [round(x, 2) for x in bb] if bb else None,
            "size": [w, h],
            "attdefs": attdefs,
            "sub_inserts": dict(sub_inserts),
            "sample_texts": texts[:25],
        })

    blocks_info.sort(key=lambda x: (-x["msp_inserts"], -x["entity_count"], x["name"]))

    # Find sheet frames in MSP: blocks with scaled size >= 150x100
    sheet_blocks = []
    for bi in blocks_info:
        if bi["msp_inserts"] == 0 or not bi["bbox"]:
            continue
        # compute typical scaled size
        pos_list = insert_positions[bi["name"]]
        sx0 = abs(pos_list[0]["sx"])
        sy0 = abs(pos_list[0]["sy"])
        sw = round(bi["size"][0] * sx0, 1)
        sh = round(bi["size"][1] * sy0, 1)
        if max(sw, sh) >= 180 and min(sw, sh) >= 120:
            sheet_blocks.append((bi["name"], bi["msp_inserts"], sw, sh, bi["bbox"]))

    # Classify each sheet frame instance by nearby/inside texts
    sheet_instances = []
    for bn, _, _, _, b_bbox in sheet_blocks:
        for pos in insert_positions[bn]:
            x0 = pos["x"] + b_bbox[0] * pos["sx"]
            y0 = pos["y"] + b_bbox[1] * pos["sy"]
            x1 = pos["x"] + b_bbox[2] * pos["sx"]
            y1 = pos["y"] + b_bbox[3] * pos["sy"]
            xmin, xmax = min(x0, x1), max(x0, x1)
            ymin, ymax = min(y0, y1), max(y0, y1)
            sheet_instances.append({
                "block": bn,
                "bbox": [round(xmin, 1), round(ymin, 1), round(xmax, 1), round(ymax, 1)],
                "w": round(xmax - xmin, 1),
                "h": round(ymax - ymin, 1),
                "sx": pos["sx"],
                "sy": pos["sy"],
                "texts": [],
                "large_texts": [],
            })

    # Assign MSP texts to sheet instances (fast bounding check)
    for tx, ty, th, txt in msp_texts:
        for si in sheet_instances:
            b = si["bbox"]
            if b[0] - 2 <= tx <= b[2] + 2 and b[1] - 2 <= ty <= b[3] + 2:
                si["texts"].append(txt)
                if th >= 3.0:
                    si["large_texts"].append((th, txt))
                break

    # Detect form type keywords across all sheet instances & standalone large texts
    form_counter = Counter()
    form_examples = defaultdict(list)
    for idx, si in enumerate(sheet_instances):
        joined = " ".join(si["texts"]).upper()
        # Check common QTCN Vietnamese headers
        if "PHIẾU TIẾN TRÌNH" in joined or "PHIEU TIEN TRINH" in joined or "TIẾN TRÌNH CÔNG NGHỆ" in joined:
            ft = "PTT"
        elif "PHIẾU NGUYÊN CÔNG" in joined or "PHIEU NGUYEN CONG" in joined or "NGUYÊN CÔNG" in joined:
            ft = "PNC"
        elif "PHIẾU LẮP RÁP" in joined or "LẮP RÁP" in joined or "CÔNG NGHỆ LẮP" in joined:
            ft = "PLR"
        elif "BÌA" in joined or "QUY TRÌNH CÔNG NGHỆ CHẾ TẠO" in joined or "TRANG BÌA" in joined:
            ft = "BIA"
        elif "MỤC LỤC" in joined or "DANH MỤC" in joined:
            ft = "MUC_LUC"
        elif "PHIẾU KIỂM TRA" in joined or "KIỂM TRA" in joined:
            ft = "KIEM_TRA"
        else:
            ft = f"OTHER({si['block']})"
        form_counter[ft] += 1
        if len(form_examples[ft]) < 3:
            form_examples[ft].append({
                "idx": idx,
                "block": si["block"],
                "size": [si["w"], si["h"]],
                "bbox": si["bbox"],
                "large_texts": [t for _, t in sorted(si["large_texts"], key=lambda z: -z[0])[:8]],
                "sample_texts": si["texts"][:15],
            })

    # Also find large texts NOT inside any sheet block (e.g. exploded cover page / title pages)
    orphan_large = []
    for tx, ty, th, txt in msp_texts:
        if th < 3.5:
            continue
        inside = False
        for si in sheet_instances:
            b = si["bbox"]
            if b[0] - 2 <= tx <= b[2] + 2 and b[1] - 2 <= ty <= b[3] + 2:
                inside = True
                break
        if not inside:
            orphan_large.append({"x": tx, "y": ty, "h": th, "text": txt})

    inventory = {
        "source_dwg": str(DWG_PATH),
        "dwg_sha256": dwg_sha,
        "profile_sha_match": sha_match,
        "msp_entity_types": dict(msp_types),
        "total_non_anon_blocks": len(blocks_info),
        "sheet_blocks": [
            {"name": x[0], "inserts": x[1], "scaled_w": x[2], "scaled_h": x[3], "raw_bbox": x[4]}
            for x in sheet_blocks
        ],
        "sheet_classification": dict(form_counter),
        "form_examples": dict(form_examples),
        "orphan_large_texts_count": len(orphan_large),
        "orphan_large_texts_sample": orphan_large[:40],
        "blocks": blocks_info,
    }

    out_json = ANALYSIS_DIR / "raw_samples_inventory.json"
    out_json.write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")

    # Write concise markdown summary
    md = [
        "# Kiểm kê Cấu trúc Mẫu QTCN (`Mau QTCN 1.dwg`)",
        f"- SHA-256 khớp profile hiện có: `{sha_match}` (`{dwg_sha[:16]}...`)",
        f"- Tổng entity ModelSpace: `{sum(msp_types.values())}` | Tổng block (phi ẩn danh): `{len(blocks_info)}`",
        "",
        "## 1. Block khung tờ giấy (kích thước sau scale >= 180×120 mm)",
        "| Block | Số lần chèn | Kích thước thực (mm) | BBox gốc |",
        "|---|---:|---|---|",
    ]
    for sb in inventory["sheet_blocks"]:
        md.append(f"| `{sb['name']}` | {sb['inserts']} | {sb['scaled_w']} × {sb['scaled_h']} | {sb['raw_bbox']} |")

    md += ["", "## 2. Phân loại sơ bộ các tờ mẫu theo tiêu đề", "| Loại phiếu | Số tờ |", "|---|---:|"]
    for k, v in form_counter.most_common():
        md.append(f"| `{k}` | {v} |")

    md += ["", "## 3. Top 40 Block (theo số lần chèn & độ phức tạp)",
           "| Block | Chèn MSP | Entities | Size gốc (mm) | Attdefs | Chữ mẫu |",
           "|---|---:|---:|---|---|---|"]
    for bi in blocks_info[:40]:
        st = "; ".join(bi["sample_texts"][:4])[:80]
        md.append(f"| `{bi['name']}` | {bi['msp_inserts']} | {bi['entity_count']} | {bi['size'][0]}×{bi['size'][1]} | {len(bi['attdefs'])} | {st} |")

    md += ["", f"## 4. Chữ lớn ngoài block khung ({len(orphan_large)} mục, mẫu 25 mục đầu)"]
    for o in orphan_large[:25]:
        md.append(f"- `({o['x']}, {o['y']})` h={o['h']}: {o['text'][:90]}")

    out_md = ANALYSIS_DIR / "raw_samples_summary.md"
    out_md.write_text("\n".join(md), encoding="utf-8")

    # Stdout hygiene: max 15 lines
    print(f"STATUS: OK | sha_match={sha_match} | msp_entities={sum(msp_types.values())} | blocks={len(blocks_info)}")
    print(f"SHEET_BLOCKS ({len(sheet_blocks)}): " + ", ".join(f"{x[0]}({x[1]}x,{x[2]}x{x[3]})" for x in sheet_blocks[:6]))
    print("FORM_TYPES: " + ", ".join(f"{k}={v}" for k, v in form_counter.most_common()))
    print(f"ORPHAN_LARGE_TEXTS: {len(orphan_large)}")
    print(f"OUT_JSON: {out_json}")
    print(f"OUT_MD: {out_md}")


if __name__ == "__main__":
    main()

