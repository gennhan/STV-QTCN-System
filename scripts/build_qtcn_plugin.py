# -*- coding: utf-8 -*-
"""Dong goi he thong STV-QTCN-System thanh Antigravity Plugin doc lap (`stv-qtcn`):
- Cai dat truc tiep vao: %USERPROFILE%/.gemini/config/plugins/stv-qtcn/
- Xuat ban sao phan phoi sach vao: dist/stv-qtcn-plugin/

Dam bao tinh tu chu 100% (chay duoc tu BAT KY thu muc du an nao):
- plugin.json (chuan schema Antigravity), assets/logo.svg, README.md, rules/AGENTS.md
- Name.txt (da ho so [SECTION]) ngay tai goc plugin (khong ghi de neu nguoi dung da sua)
- skills/stv-qtcn/ (SKILL.md + references/ + bridge_inventor/ + capp_engine/ + knowledge_qtcn/
  + sketch_composer/ + templates_cad/ + config/ + scripts/ + tests/)
- skills/autocad-stv/ (ban sach kem site.local.json de ve DWG & in STVPlot V2.5 doc lap)

Chay qua:
  conda run -n qtcn_py --no-capture-output python scripts/build_qtcn_plugin.py
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_NAME = "stv-qtcn"
DEFAULT_INSTALL_DIR = Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".gemini" / "config" / "plugins" / PLUGIN_NAME
DEFAULT_DIST_DIR = ROOT / "dist" / "stv-qtcn-plugin"

IGNORE_PATTERNS = shutil.ignore_patterns(
    "__pycache__",
    "*.pyc",
    "*.pyo",
    ".pytest_cache",
    ".git",
    "outputs",
    "*.bak",
)

PLUGIN_JSON = {
    "name": PLUGIN_NAME,
    "displayName": "STV QTCN — Lập Quy trình Công nghệ Cơ khí",
    "version": "1.0.0",
    "description": (
        "Tự động hóa lập Quy trình Công nghệ (QTCN / CAPP) cơ khí chuẩn TCVN/STV từ bản vẽ "
        "Autodesk Inventor (.idw/.iam/.ipt) sang AutoCAD DWG/PDF (STVPlot V2.5) và Excel định mức — "
        "đủ 6 phần chuẩn (Trang Bìa, Bản vẽ công nghệ, Quy định chung, Sơ đồ quá trình, Tiến trình, "
        "Phiếu nguyên công/lắp ráp) và hỗ trợ đa hồ sơ đơn vị trong Name.txt."
    ),
    "author": "STV Technology Center",
    "logo": "assets/logo.svg",
    "suggestedPrompts": [
        "Quét bộ bản vẽ Inventor đang mở, phân cấp 3 tầng (bỏ mạch PCB) và lập bảng Cổng duyệt #1",
        "Lập trọn bộ QTCN (DWG + PDF A4 + Excel định mức) cho cụm chi tiết theo hồ sơ đơn vị trong Name.txt",
        "Liệt kê các hồ sơ đơn vị trong Name.txt và kiểm tra bản vẽ QTCN theo chuẩn V6",
    ],
}

LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0F4C81"/>
      <stop offset="100%" stop-color="#0B2545"/>
    </linearGradient>
    <linearGradient id="accent" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#0284C7"/>
    </linearGradient>
  </defs>
  <!-- 10% safety padding baked in (14..114) -->
  <rect x="14" y="14" width="100" height="100" rx="20" fill="url(#bg)" stroke="#38BDF8" stroke-width="3.5"/>
  <!-- Blueprint grid lines -->
  <g stroke="#38BDF8" stroke-opacity="0.22" stroke-width="1.2">
    <line x1="26" y1="42" x2="102" y2="42"/>
    <line x1="26" y1="64" x2="102" y2="64"/>
    <line x1="26" y1="86" x2="102" y2="86"/>
    <line x1="46" y1="24" x2="46" y2="104"/>
    <line x1="82" y1="24" x2="82" y2="104"/>
  </g>
  <!-- Stylized precision gear top-right -->
  <g transform="translate(86, 40)" fill="none" stroke="#F59E0B" stroke-width="3.2" stroke-linecap="round">
    <circle cx="0" cy="0" r="9.5"/>
    <circle cx="0" cy="0" r="3.5" fill="#F59E0B"/>
    <line x1="0" y1="-14" x2="0" y2="-10.5"/>
    <line x1="0" y1="10.5" x2="0" y2="14"/>
    <line x1="-14" y1="0" x2="-10.5" y2="0"/>
    <line x1="10.5" y1="0" x2="14" y2="0"/>
    <line x1="-9.8" y1="-9.8" x2="-7.4" y2="-7.4"/>
    <line x1="7.4" y1="7.4" x2="9.8" y2="9.8"/>
    <line x1="9.8" y1="-9.8" x2="7.4" y2="-7.4"/>
    <line x1="-7.4" y1="7.4" x2="-9.8" y2="9.8"/>
  </g>
  <!-- Dimension arrow line bottom -->
  <g stroke="#38BDF8" stroke-width="2.4" fill="#38BDF8">
    <line x1="28" y1="98" x2="100" y2="98"/>
    <polygon points="28,98 35,94.5 35,101.5"/>
    <polygon points="100,98 93,94.5 93,101.5"/>
  </g>
  <!-- Bold QT badge -->
  <text x="27" y="81" font-family="Arial, Helvetica, sans-serif" font-weight="800" font-size="38" fill="#FFFFFF" letter-spacing="-1">QT</text>
  <rect x="82" y="70" width="22" height="14" rx="4" fill="url(#accent)"/>
  <text x="93" y="81" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-weight="700" font-size="9.5" fill="#FFFFFF">V6</text>
</svg>
"""

AGENTS_RULES_MD = """# Quy tắc bắt buộc của Plugin STV QTCN (CAPP Cơ khí TCVN/STV)

Các quy tắc sau luôn có hiệu lực khi thực hiện tác vụ lập Quy trình Công nghệ (QTCN / CAPP) cơ khí:

## 1. An toàn phiên CAD & Khóa môi trường Conda
- **Tuyệt đối chỉ đọc (Read-Only) với Autodesk Inventor:** Không bao giờ Save, Modify, hay gọi `doc.Update2(True)` trên file `.idw/.iam/.ipt` nguồn; không gọi `curve.ModelGeometry` trên `SectionDrawingView`.
- **Không đụng phiên AutoCAD người dùng đang mở:** Luôn chạy biên dịch hàng loạt qua `chay_lo.py` trên phiên AutoCAD biệt lập (`gan_phien_dang_mo: false`).
- **Không gọi lệnh Python trần (`python`/`pip`) và không tạo `.venv`:**
  - `qtcn_py`: chạy `stv-qtcn`, `autocad-stv`, `ezdxf`, AutoCAD COM, `STVPlot V2.5`, `pytest`.
  - `cad_py`: chạy `bridge_inventor/` kết nối Inventor 2021+ Read-Only COM.
  - `agy_py`: chạy `capp_engine/`, tổng hợp Excel/JSON/báo cáo.

## 2. Cơ cấu 3 tầng & Quy tắc lọc vĩnh viễn
- Phân cấp chặt theo đuôi Part Number Inventor: **Tầng 1 Tổng lắp** (`.00.00.00.00`) → **Tầng 2 Cụm chi tiết** (`.00`) → **Tầng 3 Chi tiết tự chế**.
- **Bỏ qua Mạch điện tử (`SKIP_PCB`):** Mọi tờ bản vẽ mạch điện tử (`Mạch ...`, `PCB`, board mạch điện) tự động bỏ qua khi lập QTCN cơ khí trừ khi người dùng yêu cầu tường minh.
- **Giữ nguyên thứ tự cây phân cấp Inventor:** Xuất tuần tự từ đầu đến cuối, không bỏ sót và không xáo trộn thứ tự cụm/chi tiết.
- **Vật liệu & Sơn chuẩn cơ quan:** Nhôm dùng `"Hợp kim nhôm 6061 TCVN 5910:1995"` (có sơn xanh quân sự), Đồng dùng `"Hợp kim đồng LCuZn20 TCVN 1659-75"` (không sơn), Phi kim (`Nhựa POM`, `Cao su tấm`, `Tấm Mica trong suốt`) bỏ công đoạn sơn.

## 3. Quy chuẩn hồ sơ QTCN V6 (khớp 100% `Mau QTCN 1.dwg`)
- **Đủ 6 phần theo thứ tự cố định** (khổ A4 ngang `297 × 210 mm`, ghép khít `pitch_x = 297,0 mm`):
  `BIA (Trang Bìa — sheet 0, KHÔNG cộng vào Số tờ)` → `BVCN (Bản vẽ công nghệ — Tờ số: 01)` → `QDC (Tờ 02)` → `SDQT (Tờ 03)` → `PTT (Tờ 04)` → `PNC/PLR (Tờ 05..N, tờ cuối Tờ số == Số tờ)`.
- **Trang Bìa (`BIA`):** Font thẳng đứng (`To bia QT`), hậu tố ký hiệu thống nhất **`QT`** cho cả 3 tầng, nhãn `TÊN SẢN PHẨM:` cho Tổng lắp.
- **Đường gióng & Cỡ chữ chuẩn V5/V6:** `DIMEXO = 0,0` + bắt dính `p1, p2` vào đỉnh/tiếp điểm đường bao thật (`_snap_edge_pt`), không lưu dimstyle `TCVN` vào `STV_QTCN_Base.dxf` (tránh lỗi `ezdxf` `dimrnd=0.0` làm tròn `.0`); cỡ chữ `3,0–3,3 mm` thân bảng/QDC/SDQT và trang Bìa cỡ lớn nổi bật.
- **Tên Đơn vị / Bộ phận chủ động qua `Name.txt` đa hồ sơ (`[SECTION]`):** Tự động đọc `project_dir/Name.txt` → `plugin_root/Name.txt` (mặc định dòng `MAC_DINH = ...`, hỗ trợ chọn nhanh `--agency-profile <TEN_HO_SO>` như `TTCN`, `HVKTQS`, `Z111` mà không cần ghi đè file).

## 4. Cổng duyệt kỹ sư bắt buộc (Human-in-the-Loop)
- **Cổng #1:** Luôn xuất `GATE1_REVIEW.md/.xlsx` để kỹ sư xác nhận vật liệu, phôi, thứ tự nguyên công trước khi chạy lô AutoCAD.
- **Cổng #2:** Luôn kiểm tra `inspect_dwg` + soi ảnh QA PDF PNG để phát hiện tràn chữ, lệch gióng, thiếu đường tâm trước khi bàn giao.
"""

SKILL_MD = """---
name: stv-qtcn
description: >-
  Lập Quy trình Công nghệ (QTCN / CAPP) cơ khí tự động theo chuẩn TCVN/STV từ bản vẽ
  Autodesk Inventor (.idw/.iam/.ipt) sang AutoCAD DWG/PDF (STVPlot V2.5) và Excel định mức.
  Kích hoạt khi người dùng yêu cầu quét bộ bản vẽ Inventor, phân cấp 3 tầng QTCN, lập
  Trang Bìa / Bản vẽ công nghệ (BVCN) / Quy định chung (QDC) / Sơ đồ quá trình (SDQT) /
  Phiếu tiến trình (PTT) / Phiếu nguyên công (PNC kèm sơ đồ gá đặt) / Phiếu lắp ráp (PLR),
  tính chế độ cắt & định mức giờ công, hoặc quản lý hồ sơ tên đơn vị trong Name.txt.
---

# STV QTCN — Hệ thống Lập Quy trình Công nghệ Cơ khí (V6)

Skill tự chứa hoàn chỉnh (kèm sẵn companion skill `autocad-stv` trong cùng plugin) để triển khai trọn vẹn chuỗi **Autodesk Inventor (Read-Only) → CAPP Engine → AutoCAD 2027 DWG/PDF (`STVPlot V2.5`) → Excel định mức & SHA-256**.

## Định vị thư mục Skill & File `Name.txt`
- Thư mục Skill hiện hành: `SKILL_DIR` = thư mục chứa tệp `SKILL.md` này (thường là `%USERPROFILE%\\.gemini\\config\\plugins\\stv-qtcn\\skills\\stv-qtcn`).
- File cấu hình đa hồ sơ đơn vị (mở sửa bằng Notepad UTF-8): `Name.txt` đặt ngay tại thư mục gốc plugin (`SKILL_DIR/../../Name.txt`), hoặc đặt `Name.txt` riêng trong thư mục từng dự án (`<work_dir>/Name.txt`).

## Chọn nhanh hồ sơ đơn vị (`Name.txt` đa `[SECTION]`)
Liệt kê các hồ sơ đơn vị đang có (`TTCN`, `HVKTQS`, `Z111`, ...):
```powershell
conda run -n qtcn_py --no-capture-output python "<SKILL_DIR>/scripts/agency_profile.py" --list
```
Kiểm tra hồ sơ sẽ áp dụng cho 1 dự án hoặc chọn 1 hồ sơ cụ thể mà **không cần sửa file `Name.txt`**:
```powershell
conda run -n qtcn_py --no-capture-output python "<SKILL_DIR>/scripts/agency_profile.py" --profile HVKTQS
```

## Luồng thực thi 5 giai đoạn chuẩn

Xem chi tiết lệnh và checklist từng giai đoạn trong [WORKFLOW_5STAGES.md](./references/WORKFLOW_5STAGES.md) và toàn bộ quy chuẩn bản vẽ V6 trong [V6_STANDARD_SPEC.md](./references/V6_STANDARD_SPEC.md).

1. **GĐ 1 — Quét & Phân cấp 3 tầng từ Inventor (Read-Only, `cad_py` → `agy_py`):**
   - Quét toàn bộ tờ `.idw` đang mở bằng `bridge_inventor/scan_sheets.py` → xuất `idw_sheet_index.json`.
   - Phân cấp 3 tầng (tự động loại `SKIP_PCB`, giữ nguyên thứ tự cây Inventor) bằng:
     `conda run -n agy_py --no-capture-output python "<SKILL_DIR>/scripts/build_project_3tier_map.py" --index "<idw_sheet_index.json>" --out-dir "<work_dir>/00_project_map"`
2. **GĐ 2 — Trích xuất 2 kênh & Lập kế hoạch CAPP (`cad_py` → `agy_py`):**
   - Chạy theo từng Wave/cụm:
     - Pha 1 (`cad_py`): `run_cluster_qtcn.py --work-dir "<work_dir>" --wave <WAVE_ID> --phase extract`
     - Pha 2 (`agy_py`): `run_cluster_qtcn.py --work-dir "<work_dir>" --wave <WAVE_ID> --phase plan`
   - **Cổng duyệt #1:** Trình bảng `GATE1_REVIEW.md` / `.xlsx` để kỹ sư chốt vật liệu, phôi, công đoạn sơn và tên hồ sơ đơn vị (`--agency-profile`).
3. **GĐ 3 — Biên dịch Spec V6 & Chạy lô AutoCAD 2027 (`qtcn_py`):**
   - Tự động dựng `BVCN` (Tờ 01) + sơ đồ nguyên công 2D (`DIMEXO=0`, bắt sát đường bao thật, đường tâm TCVN, dung sai trục/lỗ) + áp hồ sơ đơn vị `Name.txt` + kiểm tra `validate_spec.py` + chạy lô AutoCAD 2027 & in PDF A4 qua `STVPlot V2.5`:
     `conda run -n qtcn_py --no-capture-output python "<SKILL_DIR>/scripts/run_cluster_qtcn.py" --work-dir "<work_dir>" --wave <WAVE_ID> --phase compile --agency-profile <TEN_HO_SO> --run-autocad`
4. **GĐ 4 — Nghiệm thu Cổng #2 (Visual QA):**
   - Bắt buộc mở xem ảnh PNG render từ PDF (`qa_pdf_previews/`): kiểm tra Trang Bìa (`Số tờ` không tính Bìa, hậu tố `QT`), tờ `BVCN` (`Tờ số: 01`, tách dòng YCKT, bảng kê), đường gióng sát cạnh, không tràn ô vật liệu/bảng NVL, đủ đường tâm và cột `Ngày`.
5. **GĐ 5 — Đóng gói bàn giao & Kiểm thử hồi quy:**
   - Chạy kiểm thử đơn vị toàn hệ thống:
     `conda run -n qtcn_py --no-capture-output pytest -q "<SKILL_DIR>/tests/test_qtcn_6gaps.py" "<SKILL_DIR>/tests/test_qtcn_stage4.py"`
   - Đóng gói tổng mục lục Excel + SHA-256 manifest qua `scripts/build_final_project_package.py`.
"""

REF_V6_SPEC_MD = """# Quy chuẩn Kỹ thuật QTCN V6 (STV / TCVN — Khớp 100% `Mau QTCN 1.dwg`)

## 1. Cấu trúc 6 phần cố định & Quy tắc đánh số tờ (A4 ngang `297 × 210 mm`, ghép khít `pitch_x = 297,0 mm`)
| Thứ tự | Ký hiệu | `Tờ số` | Tính vào `Số tờ`? | Ghi chú bắt buộc |
|---:|---|---:|:---:|---|
| 0 | `BIA` — Trang Bìa | *(không đánh số)* | **KHÔNG** | Font thẳng đứng `To bia QT` (`arial.ttf`, `wf=1.0`); hậu tố ký hiệu thống nhất **`QT`**; Tổng lắp ghi `TÊN SẢN PHẨM:`, Cụm ghi `TÊN CỤM CHI TIẾT:`, Chi tiết ghi `TÊN CHI TIẾT:`; `Số tờ: N` (= số tờ nội dung) |
| 1 | `BVCN` — Bản vẽ công nghệ | **`01`** | Có | Tiêu đề 2 dòng `BẢN VẼ CÔNG NGHỆ / (HOẶC BẢN VẼ TỔNG LẮP, BẢN VẼ SỬA CHỮA)`; hình 2D toàn khổ `Net dam` + đường tâm + KT + YCKT chung tách từng ý; có bảng kê rút gọn `VT | Tên gọi | Ký hiệu | S.lg` góc phải-dưới cho cụm/tổng lắp |
| 2 | `QDC` — Quy định chung | **`02`** | Có | Thanh tiêu đề phụ `QUY ĐỊNH CHUNG VỀ KỸ THUẬT VÀ AN TOÀN`; MTEXT `3,3 mm`; Điều 1 nêu rõ tên chi tiết/cụm; Điều 6 an toàn viết đúng `"cầu dao tổng"` |
| 3 | `SDQT` — Sơ đồ quá trình | **`03`** | Có | Lưu đồ zic-zắc khớp 100% danh sách PTT trang kế tiếp; ô lớn `64 × 24 mm` (khi ≤ 6 NC), chữ `3,2 mm` |
| 4 | `PTT` — Tiến trình công nghệ | **`04`** (tự ngắt 23 dòng/tờ) | Có | Chữ bảng `3,0 mm`; cột `Định mức` ghi số thuần (`0,25`, không kèm `giờ/sp`) |
| 5..N | `PNC` / `PLR` — Phiếu nguyên công | **`05..N`** | Có | Tờ cuối `Tờ số: N == Số tờ: N`; `TL hỏng:` để trống như mẫu gốc; đơn vị `ĐM` thống nhất `giờ/sp`; `NỘI DUNG CÔNG VIỆC` kết thúc `;` ở các bước trung gian và `.` ở bước cuối |

## 2. Quy ước Sơ đồ 2D, Đường gióng (`DIMEXO = 0`) & Chống lỗi `ezdxf`
- **Các nguyên công có hình vẽ 2D:** Gia công cắt gọt / Hàn, Lắp ráp, **Kiểm tra sản phẩm** (nét đậm `Net dam`, không gắn đồ gá/dao cắt).
- **Các nguyên công để trống vùng hình:** `Chuẩn bị phôi/chi tiết`, `Nguội/Làm sạch bavia`, `Sơn/Anot`, `Bảo quản, nhập kho/lưu cất`.
- **Đường gióng đặt sát điểm gióng thật:** `DIMEXO = 0,0 mm` + bắt dính `p1, p2` vào đỉnh đoạn thẳng / tiếp điểm cung tròn cực biên thực của hình chiếu (`_view_contour_points`, `_snap_edge_pt`), tuyệt đối không đặt vào góc ảo bounding-box.
- **Guardrail `ezdxf` bắt buộc:** `STV_QTCN_Base.dxf` **chỉ** lưu `TextStyle` (`To bia QT`, `TCVN`), **KHÔNG** lưu sẵn dimstyle `TCVN` để tránh `ezdxf` ghi `dimrnd = 0.0` làm tròn mọi số thập phân về `.0` (như `135,9 → 136,0`, `Ø8,1 → Ø8,0`).

## 3. Bảng cỡ chữ chuẩn V5/V6 (đối chiếu `Mau QTCN 1.dwg`)
- **Trang Bìa (`BIA`):** Đơn vị `4,8 mm` · Tiêu đề chính `7,2 mm` (lề an toàn `244 mm`) · Tên đối tượng `6,5 mm` · Ký hiệu `5,2 mm` · Số tờ / Năm `4,5 mm`.
- **QDC / SDQT / PTT:** MTEXT QDC `3,3 mm` · Ô SDQT `3,2 mm` · Dòng bảng PTT `3,0 mm`.
- **PNC / PLR:** Header `3,6 / 3,2 / 3,0 / 2,8 mm` (ô `Vật liệu` tự co `2,2 mm` khi ≥ 28 ký tự) · Footer `2,6–2,7 mm` (`Ngày = 2,4 mm`) · `HÌNH VẼ = 3,0 mm` · `NỘI DUNG CV = 2,75 mm` · `YCKT = 2,8 mm` · `YCAT = 2,6 mm` · Bảng `NVL/TB = 2,4 / 2,2 / 1,95 mm`.
- **Hệ số co chữ `_fit_wf`:** Dùng độ rộng thực chữ Arial (`0,77 × h` cho chữ hoa/mã hiệu, `0,70 × h` cho chữ thường) để chống tràn ô tuyệt đối.

## 4. Đa hồ sơ đơn vị trong `Name.txt`
Hỗ trợ 3 định dạng (UTF-8, sửa bằng Notepad):
1. **Đa hồ sơ `[SECTION]` (khuyến nghị):** có dòng `MAC_DINH = TTCN` và nhiều khối `[TTCN]`, `[HVKTQS]`, `[Z111]`...
2. **Đơn hồ sơ `key = value`** (4 dòng `BIA_DONG_1`, `BIA_DONG_2`, `DON_VI`, `BO_PHAN`).
3. **2–4 dòng thuần** không cần key.

Chuỗi ưu tiên: `overrides` → `<project_dir>/Name.txt` → `<plugin_root>/Name.txt` → `config/agency.local.json` → khung tên Inventor (`title_block_org`) → mặc định `khung_qtcn.json`.
"""

REF_WORKFLOW_MD = """# Quy trình 5 Giai đoạn & Checklist Cổng duyệt (STV-QTCN)

## Giai đoạn 1 — Quét bản vẽ Inventor Read-Only
1. Đảm bảo file `.idw` đang mở trong Autodesk Inventor (không sửa/lưu file nguồn).
2. Quét danh mục toàn bộ tờ vẽ:
   ```powershell
   conda run -n cad_py --no-capture-output python -X utf8 "<SKILL_DIR>/bridge_inventor/scan_sheets.py" --out "<work_dir>/01_from_inventor/idw_sheet_index.json"
   ```
3. Phân cấp 3 tầng (tự động lọc `SKIP_PCB`, giữ nguyên thứ tự cây phân cấp):
   ```powershell
   conda run -n agy_py --no-capture-output python -X utf8 "<SKILL_DIR>/scripts/build_project_3tier_map.py" --index "<work_dir>/01_from_inventor/idw_sheet_index.json" --out-dir "<work_dir>/00_project_map"
   ```

## Giai đoạn 2 — Trích xuất 2 kênh & Tính toán CAPP theo Wave
1. Pha 1 (`cad_py`): xuất `dossier.json` + `geometry_1to1.dxf` + `preview.png` cho Wave:
   ```powershell
   conda run -n cad_py --no-capture-output python -X utf8 "<SKILL_DIR>/scripts/run_cluster_qtcn.py" --work-dir "<work_dir>" --wave <WAVE_ID> --phase extract
   ```
2. Pha 2 (`agy_py`): phân họ 6 nhóm công nghệ, tính phôi/chế độ cắt/định mức, xuất bảng **Cổng duyệt #1**:
   ```powershell
   conda run -n agy_py --no-capture-output python -X utf8 "<SKILL_DIR>/scripts/run_cluster_qtcn.py" --work-dir "<work_dir>" --wave <WAVE_ID> --phase plan
   ```

### Checklist Cổng duyệt #1 (Bắt buộc kỹ sư chốt trước khi xuất DWG)
- [ ] Vật liệu từng chi tiết đã đúng tiêu chuẩn cơ quan (Nhôm `Hợp kim nhôm 6061 TCVN 5910:1995`, Đồng `Hợp kim đồng LCuZn20 TCVN 1659-75`, phi kim `Nhựa POM`/`Cao su tấm`/`Tấm Mica`)?
- [ ] Đã bỏ công đoạn sơn cho chi tiết đồng & phi kim?
- [ ] Đã chọn đúng hồ sơ đơn vị trong `Name.txt` (`TTCN`, `HVKTQS`, `Z111`...)?
- [ ] Các tờ mạch điện tử (`PCB`) đã được loại khỏi danh sách cơ khí?

## Giai đoạn 3 — Biên dịch Spec V6 & Chạy lô AutoCAD 2027 + STVPlot V2.5
```powershell
conda run -n qtcn_py --no-capture-output python -X utf8 "<SKILL_DIR>/scripts/run_cluster_qtcn.py" --work-dir "<work_dir>" --wave <WAVE_ID> --phase compile --agency-profile TTCN --run-autocad
```

## Giai đoạn 4 — Nghiệm thu Cổng duyệt #2 (Soi ảnh QA PDF)
Mở kiểm tra ảnh trong `<work_dir>/<WAVE_ID>/04_pdf_release/qa_pdf_previews/`:
- [ ] Trang Bìa: chữ đứng `To bia QT`, hậu tố `QT`, `Số tờ` = tổng tờ nội dung (không tính Bìa), tên đơn vị khớp `Name.txt`.
- [ ] Tờ 01 `BVCN`: hình chiếu 2D tỷ lệ lớn, `DIMEXO = 0` gióng sát cạnh thật, YCKT xuống dòng rõ ràng, bảng kê đủ hàng (với cụm/tổng lắp).
- [ ] Tờ `QDC` (02), `SDQT` (03), `PTT` (04): cỡ chữ lớn rõ ràng, `Định mức` số thuần.
- [ ] Tờ `PNC/PLR` (05..N): `TL hỏng:` trống, đủ đường tâm TCVN, dung sai/độ nhám, cột `Ngày` theo Inventor, bảng NVL/TB và ô `Vật liệu` không tràn khung.

## Giai đoạn 5 — Kiểm thử & Đóng gói phát hành
```powershell
conda run -n qtcn_py --no-capture-output pytest -q "<SKILL_DIR>/tests/test_qtcn_6gaps.py" "<SKILL_DIR>/tests/test_qtcn_stage4.py"
```
"""

README_MD = """# Plugin Antigravity: `stv-qtcn` — Lập Quy trình Công nghệ Cơ khí (V6)

Plugin trọn gói tự động hóa quy trình lập **Quy trình Công nghệ (QTCN / CAPP)** theo chuẩn TCVN/STV từ bản vẽ **Autodesk Inventor** (`.idw`/`.iam`/`.ipt`) sang **AutoCAD DWG/PDF (`STVPlot V2.5`)** và **Excel định mức**.

## Thành phần đóng gói trong Plugin
- **`plugin.json`** — Khai báo chuẩn Antigravity Plugin (`stv-qtcn` v1.0.0).
- **`Name.txt`** — File đa hồ sơ tên Đơn vị / Bộ phận (`[TTCN]`, `[HVKTQS]`, `[Z111]`...) sửa trực tiếp bằng Notepad (UTF-8), không cần ghi đè file khi đổi đơn vị.
- **`rules/AGENTS.md`** — Bộ quy tắc an toàn CAD, khóa Conda (`qtcn_py` / `cad_py` / `agy_py`), lọc `SKIP_PCB` và quy chuẩn V6 luôn bật khi plugin hoạt động.
- **`skills/stv-qtcn/`** — Skill chính kèm đầy đủ mã nguồn tự chứa (`bridge_inventor/`, `capp_engine/`, `knowledge_qtcn/`, `sketch_composer/`, `templates_cad/`, `scripts/`, `config/`, `tests/`, `references/`).
- **`skills/autocad-stv/`** — Companion skill vẽ AutoCAD TCVN & in PDF `STVPlot V2.5` giúp plugin hoạt động độc lập từ bất kỳ thư mục dự án nào.

## Đổi tên Đơn vị / Bộ phận nhanh (không sửa code)
1. Mở `Name.txt` ngay trong thư mục gốc plugin bằng Notepad để sửa dòng `MAC_DINH = ...` hoặc thêm khối `[TEN_DON_VI_MOI]`.
2. Khi giao việc cho Agent, chỉ cần nhắc: *"Lập QTCN theo hồ sơ `HVKTQS`"* (hoặc đặt 1 file `Name.txt` riêng trong thư mục dự án để ghi đè cục bộ).

## Yêu cầu môi trường & Trạng thái phần mềm CAD
- **Conda (Miniconda / Anaconda):** 3 env `qtcn_py` (Python 3.14 — `ezdxf`, `pymupdf`, `pywin32`, `pytest`, `openpyxl`, `shapely`, `pyyaml`), `cad_py` (Inventor COM Read-Only), `agy_py` (CAPP/Excel).
- **Công cụ chạy khuyến nghị:** **Antigravity App** cho vận hành lập QTCN hằng ngày (nhẹ RAM khi chạy cùng Inventor/AutoCAD, quản lý tác vụ nền & ảnh QA trực quan); **Antigravity IDE / VS Code** khi sửa mã nguồn.
- **Autodesk Inventor 2021+:** **Bắt buộc mở sẵn** file `.idw` nguồn trong bước Quét & Trích xuất (chỉ đọc Read-Only, xong có thể đóng).
- **AutoCAD 2027 (kèm `STVPlot_V2.5.lsp`):** **Không cần mở sẵn** — plugin tự chạy 1 phiên AutoCAD biệt lập chạy ngầm (`gan_phien_dang_mo: false`), không đụng cửa sổ AutoCAD đang làm việc.

## Quy trình vận hành nhanh 5 bước cho kỹ sư
1. Mở file `.idw` nguồn trên **Autodesk Inventor** (không cần mở AutoCAD).
2. Mở **Antigravity App** → chọn hoặc tạo thư mục dự án mới.
3. Nhắn Agent: *"Quét bộ bản vẽ Inventor đang mở, phân cấp 3 tầng (bỏ mạch PCB) và lập bảng Cổng duyệt #1."*
4. Rà soát vật liệu/phôi/công đoạn sơn trong `GATE1_REVIEW.md` / `.xlsx` → chốt kèm tên hồ sơ trong `Name.txt` (VD: *"Chốt Cổng #1, xuất QTCN theo hồ sơ `TTCN`"*).
5. Plugin tự xuất đủ 6 phần chuẩn V6 (`BIA [0]` → `BVCN [01]` → `QDC [02]` → `SDQT [03]` → `PTT [04]` → `PNC/PLR [05..N]`) thành **DWG + PDF A4 (`STVPlot V2.5`) + Excel định mức + SHA-256** và trả ảnh QA PNG để nghiệm thu **Cổng #2**.

## Cập nhật lại Plugin từ mã nguồn dự án
```powershell
conda run -n qtcn_py --no-capture-output python scripts/build_qtcn_plugin.py
```
*(Tự động đồng bộ mã nguồn mới nhất mà vẫn giữ nguyên file `Name.txt` và `site.local.json` đã tùy chỉnh của người dùng.)*
"""


def _copy_dir_clean(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=IGNORE_PATTERNS)


def build_plugin(target_dir: Path, preserve_user_config: bool = True) -> dict:
    """Xay dung 1 ban plugin hoan chinh tai `target_dir`."""
    saved_name_txt = None
    saved_agency_local = None
    saved_site_local = None
    if preserve_user_config and target_dir.exists():
        p_name = target_dir / "Name.txt"
        if p_name.is_file():
            saved_name_txt = p_name.read_bytes()
        p_ag = target_dir / "skills" / "stv-qtcn" / "config" / "agency.local.json"
        if p_ag.is_file():
            saved_agency_local = p_ag.read_bytes()
        p_site = target_dir / "skills" / "autocad-stv" / "config" / "site.local.json"
        if p_site.is_file():
            saved_site_local = p_site.read_bytes()

    target_dir.mkdir(parents=True, exist_ok=True)

    # 1. Root manifest, README, logo, Name.txt, rules/AGENTS.md
    (target_dir / "plugin.json").write_text(json.dumps(PLUGIN_JSON, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (target_dir / "README.md").write_text(README_MD.strip() + "\n", encoding="utf-8")
    (target_dir / "assets").mkdir(exist_ok=True)
    (target_dir / "assets" / "logo.svg").write_text(LOGO_SVG.strip() + "\n", encoding="utf-8")
    (target_dir / "rules").mkdir(exist_ok=True)
    (target_dir / "rules" / "AGENTS.md").write_text(AGENTS_RULES_MD.strip() + "\n", encoding="utf-8")

    if saved_name_txt is not None:
        (target_dir / "Name.txt").write_bytes(saved_name_txt)
    else:
        shutil.copy2(ROOT / "Name.txt", target_dir / "Name.txt")

    # 2. Main skill: skills/stv-qtcn/
    sk_dir = target_dir / "skills" / "stv-qtcn"
    if sk_dir.exists():
        shutil.rmtree(sk_dir)
    sk_dir.mkdir(parents=True, exist_ok=True)

    (sk_dir / "SKILL.md").write_text(SKILL_MD.strip() + "\n", encoding="utf-8")
    ref_dir = sk_dir / "references"
    ref_dir.mkdir(exist_ok=True)
    (ref_dir / "V6_STANDARD_SPEC.md").write_text(REF_V6_SPEC_MD.strip() + "\n", encoding="utf-8")
    (ref_dir / "WORKFLOW_5STAGES.md").write_text(REF_WORKFLOW_MD.strip() + "\n", encoding="utf-8")

    # Copy core packages
    for pkg in ("bridge_inventor", "capp_engine", "knowledge_qtcn", "sketch_composer", "config"):
        _copy_dir_clean(ROOT / pkg, sk_dir / pkg)
    if saved_agency_local is not None:
        (sk_dir / "config" / "agency.local.json").write_bytes(saved_agency_local)

    # Copy only production CAD templates (no 29MB raw analysis caches!)
    tpl_dwt = sk_dir / "templates_cad" / "dwt_generated"
    tpl_blk = sk_dir / "templates_cad" / "blocks_fixture"
    tpl_dwt.mkdir(parents=True, exist_ok=True)
    tpl_blk.mkdir(parents=True, exist_ok=True)
    for fn in ("khung_qtcn.json", "STV_QTCN_Base.dxf"):
        shutil.copy2(ROOT / "templates_cad" / "dwt_generated" / fn, tpl_dwt / fn)
    shutil.copy2(ROOT / "templates_cad" / "blocks_fixture" / "fixture_blocks.json", tpl_blk / "fixture_blocks.json")

    # Copy production runtime scripts
    sc_dst = sk_dir / "scripts"
    sc_dst.mkdir(exist_ok=True)
    (sc_dst / "__init__.py").write_text("# -*- coding: utf-8 -*-\n", encoding="utf-8")
    prod_scripts = [
        "agency_profile.py",
        "qtcn_frame_builder.py",
        "compile_pilot_02_02_01_dwg.py",
        "build_project_3tier_map.py",
        "run_cluster_qtcn.py",
        "build_final_project_package.py",
    ]
    for fn in prod_scripts:
        src_f = ROOT / "scripts" / fn
        if src_f.is_file():
            shutil.copy2(src_f, sc_dst / fn)

    # Copy unit tests
    tst_dst = sk_dir / "tests"
    tst_dst.mkdir(exist_ok=True)
    for fn in ("test_qtcn_6gaps.py", "test_qtcn_stage4.py"):
        shutil.copy2(ROOT / "tests" / fn, tst_dst / fn)

    # 3. Companion skill: skills/autocad-stv/ (self-contained CAD engine)
    acad_src = ROOT / ".agents" / "skills" / "autocad-stv"
    acad_dst = target_dir / "skills" / "autocad-stv"
    _copy_dir_clean(acad_src, acad_dst)
    if saved_site_local is not None:
        (acad_dst / "config" / "site.local.json").write_bytes(saved_site_local)

    file_count = sum(1 for p in target_dir.rglob("*") if p.is_file())
    total_mb = round(sum(p.stat().st_size for p in target_dir.rglob("*") if p.is_file()) / (1024 * 1024), 2)
    return {"target": str(target_dir), "files": file_count, "size_mb": total_mb}


def main() -> int:
    ap = argparse.ArgumentParser(description="Dong goi STV-QTCN thanh Antigravity Plugin doc lap")
    ap.add_argument("--install-dir", default=str(DEFAULT_INSTALL_DIR), help="Thu muc cai dat Antigravity global plugin")
    ap.add_argument("--dist-dir", default=str(DEFAULT_DIST_DIR), help="Thu muc ban sao phan phoi trong repo")
    ap.add_argument("--no-install", action="store_true", help="Chi xuat dist/, khong cai vao ~/.gemini/config/plugins/")
    ap.add_argument("--force-overwrite-user-config", action="store_true", help="Ghi de ca Name.txt / agency.local.json neu da ton tai")
    args = ap.parse_args()

    preserve = not args.force_overwrite_user_config
    dist_info = build_plugin(Path(args.dist_dir), preserve_user_config=False)
    print(f"DIST_OK: {dist_info['target']} ({dist_info['files']} files, {dist_info['size_mb']} MB)")

    if not args.no_install:
        inst_info = build_plugin(Path(args.install_dir), preserve_user_config=preserve)
        print(f"INSTALLED_OK: {inst_info['target']} ({inst_info['files']} files, {inst_info['size_mb']} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
