# -*- coding: utf-8 -*-
"""Bo phan giai ten don vi & bo phan cho Trang Bia va O goc tren-trai QTCN (Skill/Plugin-ready).

Ho tro 3 dinh dang file `Name.txt` / `don_vi.txt` (100% tuong thich nguoc, sua bang Notepad UTF-8):
1. Da ho so `[SECTION]` (khuyen nghi cho Skill/Plugin):
   ```ini
   MAC_DINH = TTCN
   [TTCN]
   BIA_DONG_1 = TRUNG TÂM CÔNG NGHỆ
   BIA_DONG_2 = PHÒNG CÔNG NGHỆ
   DON_VI = Trung tâm Công nghệ
   BO_PHAN = PCN
   [HVKTQS]
   ...
   ```
   -> Chon ho so qua `profile_name="HVKTQS"` (hoac doi 1 dong `MAC_DINH = ...`) ma khong can ghi de file!
2. Dang `key = value` don gian (khong co `[SECTION]`).
3. Dang 2..4 dong thuan (khong key, khong `[SECTION]`).

Chuoi uu tien phan tang (`project_or_local`, mac dinh):
  1. Tham so ghi de truc tiep (`overrides`)
  2. `project_dir/Name.txt` -> `don_vi.txt` -> `agency.local.json` (ghi de rieng cho du an)
  3. `ROOT/Name.txt` -> `ROOT/config/Name.txt` -> `ROOT/don_vi.txt` (ho so goc nguoi dung)
  4. `config/agency.local.json`
  5. Tu dong doc khung ten Inventor (`annotations.title_block_org`)
  6. Mac dinh `khung_qtcn.json`
"""
from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
GLOBAL_AGENCY_LOCAL = ROOT / "config" / "agency.local.json"
GLOBAL_AGENCY_EXAMPLE = ROOT / "config" / "agency.example.json"
KHUNG_JSON = ROOT / "templates_cad" / "dwt_generated" / "khung_qtcn.json"

SHORT_ORG_MAP: list[tuple[str, str]] = [
    ("HỌC VIỆN KỸ THUẬT QUÂN SỰ", "Học viện KTQS"),
    ("TRUNG TÂM CÔNG NGHỆ", "Trung tâm Công nghệ"),
    ("PHÒNG CÔNG NGHỆ", "PCN"),
    ("PHÒNG KỸ THUẬT CÔNG NGHỆ", "PKTCN"),
    ("PHÒNG KỸ THUẬT", "PKT"),
    ("PHÂN XƯỞNG CƠ KHÍ", "PX Cơ khí"),
    ("TỔNG CÔNG TY CÔNG NGHIỆP QUỐC PHÒNG", "TCT CNQP"),
    ("TỔNG CỤC CÔNG NGHIỆP QUỐC PHÒNG", "TC CNQP"),
]

SHORT_DEPT_MAP: list[tuple[str, str]] = [
    ("TRUNG TÂM CÔNG NGHỆ", "TTCN"),
    ("PHÒNG CÔNG NGHỆ", "PCN"),
    ("PHÒNG KỸ THUẬT CÔNG NGHỆ", "PKTCN"),
    ("PHÒNG KỸ THUẬT", "PKT"),
    ("PHÂN XƯỞNG CƠ KHÍ", "PX Cơ khí"),
]

TXT_KEY_ALIASES: dict[str, str] = {
    "bia_don_vi_1": "don_vi_line_1",
    "bia_dong_1": "don_vi_line_1",
    "don_vi_bia_1": "don_vi_line_1",
    "don_vi_line_1": "don_vi_line_1",
    "co_quan_chu_quan": "don_vi_line_1",
    "dong_1": "don_vi_line_1",
    "line1": "don_vi_line_1",
    "bia_don_vi_2": "don_vi_line_2",
    "bia_dong_2": "don_vi_line_2",
    "don_vi_bia_2": "don_vi_line_2",
    "don_vi_line_2": "don_vi_line_2",
    "dong_2": "don_vi_line_2",
    "line2": "don_vi_line_2",
    "o_don_vi": "don_vi",
    "don_vi": "don_vi",
    "unit": "don_vi",
    "o_bo_phan": "bo_phan",
    "bo_phan": "bo_phan",
    "department": "bo_phan",
    "dept": "bo_phan",
    "nam": "nam",
    "year": "nam",
    "resolution_mode": "resolution_mode",
    "che_do": "resolution_mode",
    "mac_dinh": "_default_section",
    "active": "_default_section",
    "default": "_default_section",
    "ho_so": "_default_section",
    "profile": "_default_section",
}


def _strip_accents_key(k: str) -> str:
    rep = {
        "à": "a", "á": "a", "ả": "a", "ã": "a", "ạ": "a",
        "ă": "a", "ằ": "a", "ắ": "a", "ẳ": "a", "ẵ": "a", "ặ": "a",
        "â": "a", "ầ": "a", "ấ": "a", "ẩ": "a", "ẫ": "a", "ậ": "a",
        "đ": "d",
        "è": "e", "é": "e", "ẻ": "e", "ẽ": "e", "ẹ": "e",
        "ê": "e", "ề": "e", "ế": "e", "ể": "e", "ễ": "e", "ệ": "e",
        "ì": "i", "í": "i", "ỉ": "i", "ĩ": "i", "ị": "i",
        "ò": "o", "ó": "o", "ỏ": "o", "õ": "o", "ọ": "o",
        "ô": "o", "ồ": "o", "ố": "o", "ổ": "o", "ỗ": "o", "ộ": "o",
        "ơ": "o", "ờ": "o", "ớ": "o", "ở": "o", "ỡ": "o", "ợ": "o",
        "ù": "u", "ú": "u", "ủ": "u", "ũ": "u", "ụ": "u",
        "ư": "u", "ừ": "u", "ứ": "u", "ử": "u", "ữ": "u", "ự": "u",
        "ỳ": "y", "ý": "y", "ỷ": "y", "ỹ": "y", "ỵ": "y",
    }
    s = "".join(rep.get(c, c) for c in k.strip().lower())
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def _to_title_vn(text: str) -> str:
    s = str(text or "").strip()
    if not s:
        return ""
    up = s.upper()
    for full_u, short_v in SHORT_ORG_MAP:
        if up == full_u:
            return short_v
    if s.isupper() and len(s) > 5:
        return s[0].upper() + s[1:].lower()
    return s


def _to_short_dept(text: str) -> str:
    s = str(text or "").strip()
    if not s:
        return ""
    up = s.upper()
    for full_u, short_v in SHORT_DEPT_MAP:
        if up == full_u:
            return short_v
    return _to_title_vn(s)


def _finalize_entry(d: dict[str, Any]) -> dict[str, Any]:
    out = dict(d)
    if out.get("don_vi_line_1") and not out.get("don_vi"):
        out["don_vi"] = _to_title_vn(out["don_vi_line_1"])
    if out.get("don_vi_line_2") and not out.get("bo_phan"):
        out["bo_phan"] = _to_short_dept(out["don_vi_line_2"])
    return out


def parse_name_txt_all(path: Path) -> dict[str, Any]:
    """Doc toan bo cac ho so trong file `Name.txt` / `don_vi.txt`.
    Tra ve `{"has_sections": bool, "default_section": str, "sections": {name: dict}, "root": dict}`.
    """
    raw = path.read_text(encoding="utf-8-sig")
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith(("#", ";", "//"))]
    if not lines:
        return {"has_sections": False, "default_section": "", "sections": {}, "root": {}}

    sec_re = re.compile(r"^\[([^\[\]]+)\]$")
    has_sections = any(sec_re.match(ln) for ln in lines)

    if has_sections:
        root_meta: dict[str, Any] = {}
        sections: dict[str, dict[str, Any]] = {}
        cur_sec: str | None = None
        for ln in lines:
            m = sec_re.match(ln)
            if m:
                cur_sec = m.group(1).strip()
                sections.setdefault(cur_sec, {})
                continue
            sep = "=" if "=" in ln else (":" if ":" in ln else None)
            if not sep:
                continue
            k_raw, v_raw = ln.split(sep, 1)
            k_norm = TXT_KEY_ALIASES.get(_strip_accents_key(k_raw))
            v = v_raw.strip().strip('"').strip("'")
            if not k_norm or not v:
                continue
            if cur_sec is None:
                root_meta[k_norm] = v
            else:
                sections[cur_sec][k_norm] = v

        finalized = {name: _finalize_entry(vals) for name, vals in sections.items()}
        default_sec = str(root_meta.get("_default_section", "") or "").strip()
        if not default_sec and finalized:
            default_sec = next(iter(finalized.keys()))
        return {
            "has_sections": True,
            "default_section": default_sec,
            "sections": finalized,
            "root": {k: v for k, v in root_meta.items() if k != "_default_section"},
        }

    # No [SECTION] headers: support key=value or plain 2..4 lines
    has_kv = any(("=" in ln or ":" in ln) for ln in lines)
    out: dict[str, Any] = {}
    if has_kv:
        for ln in lines:
            sep = "=" if "=" in ln else (":" if ":" in ln else None)
            if not sep:
                continue
            k_raw, v_raw = ln.split(sep, 1)
            k_norm = TXT_KEY_ALIASES.get(_strip_accents_key(k_raw))
            v = v_raw.strip().strip('"').strip("'")
            if k_norm and v and k_norm != "_default_section":
                out[k_norm] = v
    else:
        if len(lines) >= 1:
            out["don_vi_line_1"] = lines[0].upper()
        if len(lines) >= 2:
            out["don_vi_line_2"] = lines[1].upper()
        if len(lines) >= 3:
            out["don_vi"] = lines[2]
        if len(lines) >= 4:
            out["bo_phan"] = lines[3]

    return {
        "has_sections": False,
        "default_section": "",
        "sections": {},
        "root": _finalize_entry(out),
    }


def _match_section_key(sections: dict[str, dict[str, Any]], target: str) -> str | None:
    if not target:
        return None
    if target in sections:
        return target
    t_norm = _strip_accents_key(target)
    for k in sections:
        if _strip_accents_key(k) == t_norm:
            return k
    return None


def parse_name_txt(path: Path, profile_name: str | None = None) -> dict[str, Any]:
    """Doc 1 ho so tu `Name.txt` / `don_vi.txt`.
    - Neu file co `[SECTION]`: chon theo `profile_name` (khong phan biet hoa/thuong, dau),
      neu khong truyen `profile_name` thi lay theo dong `MAC_DINH = ...` (hoac section dau tien).
    - Neu `profile_name` duoc truyen nhung khong ton tai trong file: tra ve `{}` (de fallback sang file goc).
    """
    parsed = parse_name_txt_all(path)
    if not parsed["has_sections"]:
        return dict(parsed["root"])
    sections = parsed["sections"]
    if not sections:
        return dict(parsed["root"])
    if profile_name:
        mk = _match_section_key(sections, profile_name)
        if mk is None:
            return {}
        return {**parsed["root"], **sections[mk], "_selected_section": mk}
    dk = _match_section_key(sections, parsed["default_section"]) or next(iter(sections.keys()))
    return {**parsed["root"], **sections[dk], "_selected_section": dk}


def list_name_txt_profiles(path: Path | None = None) -> dict[str, Any]:
    """Liet ke nhanh toan bo ho so [SECTION] dang co trong Name.txt."""
    target = Path(path) if path else _find_root_name_txt()
    if not target or not target.is_file():
        return {"file": None, "default": "", "profiles": {}}
    parsed = parse_name_txt_all(target)
    if parsed["has_sections"]:
        return {"file": str(target), "default": parsed["default_section"], "profiles": parsed["sections"]}
    return {"file": str(target), "default": "DEFAULT", "profiles": {"DEFAULT": parsed["root"]}}


def _find_root_name_txt() -> Path | None:
    # Support both workspace root (`ROOT/Name.txt`) and installed Antigravity plugin root (`plugins/stv-qtcn/Name.txt`)
    candidates = [
        ROOT / "Name.txt",
        ROOT / "config" / "Name.txt",
        ROOT.parent.parent / "Name.txt",
        ROOT / "don_vi.txt",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def load_agency_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    cfg = json.loads(path.read_text(encoding="utf-8-sig"))
    out: dict[str, Any] = {}
    mapping = {
        "bia_don_vi_1": "don_vi_line_1",
        "don_vi_line_1": "don_vi_line_1",
        "don_vi_bia_dong_1": "don_vi_line_1",
        "bia_don_vi_2": "don_vi_line_2",
        "don_vi_line_2": "don_vi_line_2",
        "don_vi_bia_dong_2": "don_vi_line_2",
        "o_don_vi": "don_vi",
        "don_vi": "don_vi",
        "o_bo_phan": "bo_phan",
        "bo_phan": "bo_phan",
        "resolution_mode": "resolution_mode",
        "nguoi_ky_mac_dinh": "nguoi_ky",
        "nam_mac_dinh": "nam",
    }
    for src_k, dst_k in mapping.items():
        if cfg.get(src_k):
            out[dst_k] = cfg[src_k]
    return out


def parse_inventor_org(inventor_org: str | list[str] | None, fallback: dict[str, Any] | None = None) -> dict[str, Any]:
    """Chuan hoa ten co quan trich tu khung ten Inventor (`KTM` / `iProperties.Company`)
    thanh 4 truong QTCN (Trang Bia 2 dong + O goc tren-trai 2 dong)."""
    if not inventor_org:
        return {}
    if isinstance(inventor_org, str):
        raw_lines = [s.strip() for s in re.split(r"[\r\n|]+", inventor_org) if s.strip()]
    else:
        raw_lines = [str(s).strip() for s in inventor_org if str(s).strip()]
    if not raw_lines:
        return {}

    lines: list[str] = []
    for ln in raw_lines:
        m = re.split(r"(?<=QUÂN SỰ)\s*(?=TRUNG TÂM|VIỆN|PHÒNG|KHOA)", ln, flags=re.IGNORECASE)
        lines.extend([x.strip() for x in m if x.strip()])

    fb = fallback or {}
    if len(lines) >= 2:
        l1, l2 = lines[0].upper(), lines[1].upper()
        return {
            "don_vi_line_1": l1,
            "don_vi_line_2": l2,
            "don_vi": _to_title_vn(l1),
            "bo_phan": _to_short_dept(l2),
        }

    l1 = lines[0].upper()
    fb_l1 = str(fb.get("don_vi_line_1", "TRUNG TÂM CÔNG NGHỆ")).upper()
    fb_l2 = str(fb.get("don_vi_line_2", "PHÒNG CÔNG NGHỆ")).upper()
    l2 = fb_l2 if l1 == fb_l1 else fb_l1
    return {
        "don_vi_line_1": l1,
        "don_vi_line_2": l2,
        "don_vi": _to_title_vn(l1),
        "bo_phan": _to_short_dept(l2),
    }


def _load_khung_defaults() -> dict[str, Any]:
    if not KHUNG_JSON.is_file():
        return {
            "don_vi_line_1": "TRUNG TÂM CÔNG NGHỆ",
            "don_vi_line_2": "PHÒNG CÔNG NGHỆ",
            "don_vi": "Trung tâm Công nghệ",
            "bo_phan": "PCN",
            "nam": "2026",
        }
    defs = json.loads(KHUNG_JSON.read_text(encoding="utf-8")).get("agency_defaults", {})
    return {
        "don_vi_line_1": defs.get("don_vi_bia_dong_1", "TRUNG TÂM CÔNG NGHỆ"),
        "don_vi_line_2": defs.get("don_vi_bia_dong_2", "PHÒNG CÔNG NGHỆ"),
        "don_vi": defs.get("don_vi", "Trung tâm Công nghệ"),
        "bo_phan": defs.get("bo_phan", "PCN"),
        "nguoi_ky": defs.get("nguoi_ky_mac_dinh", {}),
        "nam": "2026",
    }


def resolve_agency_profile(
    project_dir: Path | str | None = None,
    overrides: dict[str, Any] | None = None,
    inventor_org: str | list[str] | None = None,
    mode: str | None = None,
    profile_name: str | None = None,
) -> dict[str, Any]:
    """Phan giai 4 truong don vi QTCN theo chuoi uu tien phan tang + chon ho so `[SECTION]`."""
    defaults = _load_khung_defaults()

    global_cfg: dict[str, Any] = {}
    global_src = ""
    if GLOBAL_AGENCY_LOCAL.is_file():
        global_cfg = load_agency_json(GLOBAL_AGENCY_LOCAL)
        global_src = str(GLOBAL_AGENCY_LOCAL.relative_to(ROOT)).replace("\\", "/")
    elif GLOBAL_AGENCY_EXAMPLE.is_file():
        global_cfg = load_agency_json(GLOBAL_AGENCY_EXAMPLE)
        global_src = str(GLOBAL_AGENCY_EXAMPLE.relative_to(ROOT)).replace("\\", "/")

    root_txt_cfg: dict[str, Any] = {}
    root_txt_src = ""
    root_cand = _find_root_name_txt()
    if root_cand is not None:
        root_txt_cfg = parse_name_txt(root_cand, profile_name=profile_name)
        sec_tag = f"[{root_txt_cfg['_selected_section']}]" if root_txt_cfg.get("_selected_section") else ""
        root_txt_src = f"root:{root_cand.name}{sec_tag}"

    proj_cfg: dict[str, Any] = {}
    proj_src = ""
    if project_dir:
        pdir = Path(project_dir)
        for fname, is_txt in (("Name.txt", True), ("don_vi.txt", True), ("agency.local.json", False)):
            cand = pdir / fname
            if cand.is_file():
                proj_cfg = parse_name_txt(cand, profile_name=profile_name) if is_txt else load_agency_json(cand)
                if proj_cfg:
                    sec_tag = f"[{proj_cfg['_selected_section']}]" if proj_cfg.get("_selected_section") else ""
                    proj_src = f"{cand.name}{sec_tag}"
                    break

    eff_mode = (
        mode
        or (overrides or {}).get("resolution_mode")
        or proj_cfg.get("resolution_mode")
        or root_txt_cfg.get("resolution_mode")
        or global_cfg.get("resolution_mode")
        or "project_or_local"
    )

    fb_for_inv = {**defaults, **global_cfg, **root_txt_cfg}
    inv_cfg = parse_inventor_org(inventor_org, fallback=fb_for_inv)

    if eff_mode == "inventor_first":
        layers = [
            ("khung_defaults", defaults),
            (global_src or "global_config", global_cfg),
            (root_txt_src or "root_txt", root_txt_cfg),
            ("inventor_titleblock", inv_cfg),
            (f"project:{proj_src}" if proj_src else "project", proj_cfg),
            ("explicit_overrides", overrides or {}),
        ]
    else:
        layers = [
            ("khung_defaults", defaults),
            ("inventor_titleblock", inv_cfg),
            (global_src or "global_config", global_cfg),
            (root_txt_src or "root_txt", root_txt_cfg),
            (f"project:{proj_src}" if proj_src else "project", proj_cfg),
            ("explicit_overrides", overrides or {}),
        ]

    resolved: dict[str, Any] = {}
    trace: dict[str, str] = {}
    for layer_name, data in layers:
        if not data:
            continue
        for k in ("don_vi_line_1", "don_vi_line_2", "don_vi", "bo_phan", "nam"):
            if data.get(k):
                resolved[k] = str(data[k]).strip()
                trace[k] = layer_name
        if data.get("nguoi_ky") and isinstance(data["nguoi_ky"], dict):
            cur_nk = dict(resolved.get("nguoi_ky") or {})
            cur_nk.update({kk: vv for kk, vv in data["nguoi_ky"].items() if vv})
            resolved["nguoi_ky"] = cur_nk

    resolved["resolution_mode"] = eff_mode
    resolved["profile_name"] = (
        profile_name
        or (proj_cfg.get("_selected_section", "") if proj_cfg else root_txt_cfg.get("_selected_section", ""))
    )
    resolved["source_trace"] = trace
    return resolved


def apply_agency_to_plan(
    plan: dict[str, Any],
    project_dir: Path | str | None = None,
    overrides: dict[str, Any] | None = None,
    inventor_org: str | list[str] | None = None,
    mode: str | None = None,
    profile_name: str | None = None,
) -> dict[str, Any]:
    """Gan 4 truong don vi da phan giai vao `plan['metadata']` (chuan hoa truoc khi paginate)."""
    prof = resolve_agency_profile(
        project_dir=project_dir,
        overrides=overrides,
        inventor_org=inventor_org,
        mode=mode,
        profile_name=profile_name,
    )
    meta = plan.setdefault("metadata", {})
    meta["don_vi_line_1"] = prof["don_vi_line_1"]
    meta["don_vi_line_2"] = prof["don_vi_line_2"]
    meta["don_vi"] = prof["don_vi"]
    meta["bo_phan"] = prof["bo_phan"]
    meta["agency_profile"] = prof["profile_name"]
    meta["agency_resolution_mode"] = prof["resolution_mode"]
    meta["agency_source_trace"] = prof["source_trace"]
    return prof


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Kiem tra / chon ho so don vi tu Name.txt")
    ap.add_argument("--list", action="store_true", help="Liet ke tat ca ho so [SECTION] trong Name.txt")
    ap.add_argument("--profile", default=None, help="Ten ho so [SECTION] muon chon (VD: TTCN, HVKTQS, Z111)")
    ap.add_argument("--project-dir", default=None, help="Thu muc du an (neu co Name.txt rieng)")
    args = ap.parse_args()
    if args.list:
        print(json.dumps(list_name_txt_profiles(), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(resolve_agency_profile(project_dir=args.project_dir, profile_name=args.profile), ensure_ascii=False, indent=2))
