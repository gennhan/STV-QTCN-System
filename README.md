# STV-QTCN-System — Hệ thống Lập Quy trình Công nghệ Cơ khí Tự động (CAPP / TCVN)

[![Version](https://img.shields.io/badge/version-v1.0.0--V6-0F4C81?style=flat-square)](#)
[![Standard](https://img.shields.io/badge/standard-TCVN%20%2F%20STV%20QTCN%20V6-0284C7?style=flat-square)](#3-quy-chuẩn-hồ-sơ-qtcn-v6)
[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.14%20(Conda)-3776AB?style=flat-square&logo=python&logoColor=white)](#5-hướng-dẫn-cài-đặt)
[![CAD](https://img.shields.io/badge/CAD-Inventor%202021%2B%20%E2%86%92%20AutoCAD%202027-D97706?style=flat-square)](#2-kiến-trúc-hệ-thống)
[![Plugin](https://img.shields.io/badge/Antigravity%20Plugin-stv--qtcn-10B981?style=flat-square)](#7-đóng-gói--cài-đặt-antigravity-plugin)
[![Tests](https://img.shields.io/badge/pytest-11%2F11%20passed-16A34A?style=flat-square)](#8-kiểm-thử--nghiệm-thu)

**Tags:** `capp` · `qtcn` · `mechanical-engineering` · `tcvn` · `autodesk-inventor` · `autocad-automation` · `ezdxf` · `stvplot` · `antigravity-plugin` · `cad-cam`

> **STV-QTCN-System** là hệ thống tự động hóa lập **Quy trình Công nghệ chế tạo và lắp ráp cơ khí (QTCN / CAPP)** theo tiêu chuẩn **TCVN / STV**, kết nối khép kín từ **Autodesk Inventor (Read-Only COM)** → **Bộ tính toán công nghệ (CAPP Engine)** → **AutoCAD 2027 (`autocad-stv` + `STVPlot V2.5`)** để xuất đồng bộ bộ hồ sơ **DWG**, **PDF A4 ngang** và **Excel định mức giờ công / phôi**, có tích hợp **2 Cổng duyệt kỹ sư (Human-in-the-Loop)** và đóng gói sẵn thành **Antigravity Plugin (`stv-qtcn`)**.

---

## Mục lục

1. [Tổng quan & Tính năng cốt lõi](#1-tổng-quan--tính-năng-cốt-lõi)
2. [Kiến trúc hệ thống](#2-kiến-trúc-hệ-thống)
3. [Quy chuẩn hồ sơ QTCN V6](#3-quy-chuẩn-hồ-sơ-qtcn-v6)
4. [Cấu trúc thư mục mã nguồn](#4-cấu-trúc-thư-mục-mã-nguồn)
5. [Hướng dẫn cài đặt](#5-hướng-dẫn-cài-đặt)
   - [5.1. Yêu cầu phần mềm & hệ thống](#51-yêu-cầu-phần-mềm--hệ-thống)
   - [5.2. Tải mã nguồn & Submodule](#52-tải-mã-nguồn--submodule)
   - [5.3. Thiết lập môi trường Anaconda](#53-thiết-lập-môi-trường-anaconda)
   - [5.4. Cấu hình cục bộ & Đa hồ sơ đơn vị (`Name.txt`)](#54-cấu-hình-cục-bộ--đa-hồ-sơ-đơn-vị-nametxt)
6. [Hướng dẫn sử dụng (Quy trình 5 giai đoạn)](#6-hướng-dẫn-sử-dụng-quy-trình-5-giai-đoạn)
   - [Giai đoạn 1 — Quét & Phân cấp 3 tầng từ Inventor](#giai-đoạn-1--quét--phân-cấp-3-tầng-từ-inventor)
   - [Giai đoạn 2 — Trích xuất 2 kênh & Lập kế hoạch CAPP (Cổng duyệt #1)](#giai-đoạn-2--trích-xuất-2-kênh--lập-kế-hoạch-capp-cổng-duyệt-1)
   - [Giai đoạn 3 — Biên dịch Spec V6 & Chạy lô AutoCAD 2027 + STVPlot V2.5](#giai-đoạn-3--biên-dịch-spec-v6--chạy-lô-autocad-2027--stvplot-v25)
   - [Giai đoạn 4 — Nghiệm thu trực quan Cổng duyệt #2](#giai-đoạn-4--nghiệm-thu-trực-quan-cổng-duyệt-2)
   - [Giai đoạn 5 — Đóng gói phát hành & SHA-256](#giai-đoạn-5--đóng-gói-phát-hành--sha-256)
7. [Đóng gói, Cài đặt & Quy trình vận hành Antigravity Plugin (`stv-qtcn`)](#7-đóng-gói-cài-đặt--quy-trình-vận-hành-antigravity-plugin-stv-qtcn)
   - [7.1. Đóng gói & Cài đặt trên máy mới](#71-đóng-gói--cài-đặt-trên-máy-mới)
   - [7.2. Chọn công cụ (App / IDE / VS Code) & Điều kiện mở phần mềm CAD](#72-chọn-công-cụ-app--ide--vs-code--điều-kiện-mở-phần-mềm-cad)
   - [7.3. Quy trình vận hành nhanh 5 bước cho kỹ sư](#73-quy-trình-vận-hành-nhanh-5-bước-cho-kỹ-sư)
8. [Kiểm thử & Nghiệm thu](#8-kiểm-thử--nghiệm-thu)
9. [Quy ước đặt Tag & Phát hành phiên bản (Git Tags)](#9-quy-ước-đặt-tag--phát-hành-phiên-bản-git-tags)
10. [Tài liệu tham chiếu](#10-tài-liệu-tham-chiếu)

---

## 1. Tổng quan & Tính năng cốt lõi

- **Trích xuất 2 kênh song song từ Inventor (Tuyệt đối chỉ đọc — Read-Only):** Đọc trực tiếp `.idw`/`.iam`/`.ipt` đang mở để lấy đồng thời dữ liệu ngữ nghĩa (`dossier.json`: Part Number, vật liệu, khối lượng, kích thước, dung sai ISO trục/lỗ, độ nhám, GD&T, YCKT chung, người ký, ngày ký, BOM) và hình học chuẩn 1:1 Model Space (`geometry_1to1.dxf`). Không bao giờ Save hay thay đổi file nguồn.
- **Phân cấp 3 tầng QTCN & Lọc vĩnh viễn mạch điện tử (`SKIP_PCB`):** Tự động tổ chức hồ sơ theo đúng thứ tự cây phân cấp Inventor: **Tầng 1 Tổng lắp** (`.00.00.00.00`) → **Tầng 2 Cụm chi tiết** (`.00`) → **Tầng 3 Chi tiết tự chế**, tự động loại bỏ bản vẽ mạch điện tử (`PCB`) khỏi quy trình gia công cơ khí.
- **CAPP Engine chuẩn xác (không đoán bằng LLM):** Tự động phân họ công nghệ (6 họ chi tiết), chọn phôi, tính lượng dư, chế độ cắt (`Vc, n, f, ap`), định mức giờ công `Tm`, tự động ngắt trang bảng (`PTT` 23 dòng/tờ, `PNC/PLR` 8 dòng NVL-TB/tờ) và xuất Excel định mức kèm bảng duyệt **Cổng #1**.
- **Dựng sơ đồ nguyên công 2D chuẩn cơ khí V5/V6:**
  - Tự động thu gọn khoảng trắng giữa các hình chiếu trực giao để phóng lớn hình vẽ phủ đầy khung.
  - Đường gióng kích thước đặt sát đỉnh/tiếp điểm đường bao thật (`DIMEXO = 0,0 mm` + `_snap_edge_pt`), đầy đủ đường tâm TCVN (`Duong tam`), kích thước bao 2 tầng + lỗ `Ø` + dung sai trục/lỗ, tô đỏ bề mặt gia công (`0,70 mm`), chèn block định vị/kẹp chặt `W` / dao cắt `S`.
  - Hỗ trợ đầy đủ cả **tờ `BẢN VẼ CÔNG NGHỆ (BVCN — Tờ 01)`** toàn khổ kèm bảng kê rút gọn cho cụm/tổng lắp và hình vẽ 2D cho nguyên công **Kiểm tra sản phẩm**.
- **Đa hồ sơ tên đơn vị linh hoạt qua `Name.txt` (`[SECTION]`):** Lưu sẵn nhiều đơn vị (`[TTCN]`, `[HVKTQS]`, `[Z111]`...) trong 1 file text duy nhất sửa bằng Notepad, chuyển đổi bằng `--agency-profile` hoặc đặt `Name.txt` riêng theo thư mục dự án mà không cần sửa code hay ghi đè file cũ.
- **Biên dịch hàng loạt không đụng phiên AutoCAD người dùng:** Gom toàn bộ tác vụ `draw_spec` → `inspect_dwg` → `stvplot_run` vào 1 file lô `lo.txt` chạy trên phiên AutoCAD biệt lập (`chay_lo.py`).

---

## 2. Kiến trúc hệ thống

```mermaid
flowchart LR
    INV["Autodesk Inventor 2021+<br/>(.idw / .iam / .ipt)<br/>Read-Only COM"]
    BR["bridge_inventor/<br/>(conda: cad_py)<br/>dossier.json + DXF 1:1"]
    KB["knowledge_qtcn/<br/>6 họ chi tiết + Máy xưởng<br/>+ Name.txt [SECTION]"]
    CAPP["capp_engine/<br/>(conda: agy_py)<br/>Phôi · Cắt · ĐM · Paginator"]
    G1{{"Cổng duyệt #1<br/>GATE1_REVIEW.md / .xlsx"}}
    SK["sketch_composer/<br/>+ qtcn_frame_builder.py<br/>(conda: qtcn_py)"]
    ACAD["autocad-stv + AutoCAD 2027<br/>chay_lo.py (phiên biệt lập)<br/>draw_spec · inspect_dwg · STVPlot V2.5"]
    G2{{"Cổng duyệt #2<br/>Soi ảnh QA PDF PNG"}}
    REL["Phát hành bàn giao<br/>DWG · PDF A4 · Excel ĐM · SHA-256"]

    INV --> BR --> CAPP
    KB --> CAPP
    CAPP --> G1 --> SK --> ACAD --> G2 --> REL
```

### Quy tắc khóa 3 môi trường Conda (chống xung đột Python 3.11 / 3.14)

| Môi trường Conda | Phiên bản Python | Vai trò chuyên trách |
|---|---|---|
| **`qtcn_py`** | Python 3.14 | `autocad-stv`, `ezdxf`, `qtcn_frame_builder.py`, `sketch_composer`, AutoCAD COM, `STVPlot V2.5`, `pymupdf`, `pytest` |
| **`cad_py`** | Python 3.11 | `bridge_inventor/` kết nối COM chỉ đọc với Autodesk Inventor 2021+ |
| **`agy_py`** | Python 3.11 | `capp_engine/`, `build_project_3tier_map.py`, xử lý Excel/JSON/báo cáo |

---

## 3. Quy chuẩn hồ sơ QTCN V6

Hệ thống được chuẩn hóa theo bộ mẫu chuẩn cơ quan (`Mau QTCN 1.dwg`), khổ giấy **A4 ngang (`297 × 210 mm`)**, các tờ đặt ghép khít cạnh **`pitch_x = 297,0 mm`** trên Model Space:

| Thứ tự | Ký hiệu tờ | `Tờ số` | Tính vào `Số tờ`? | Nội dung & Quy chuẩn bắt buộc |
|---:|---|---:|:---:|---|
| 0 | **`BIA`** — Trang Bìa | *(không đánh số)* | **KHÔNG** | Font thẳng đứng `To bia QT` (`arial.ttf`); cỡ chữ nổi bật (`4,8 / 7,2 / 6,5 / 5,2 / 4,5 mm`); hậu tố ký hiệu thống nhất **`QT`** cho cả 3 tầng; Tổng lắp ghi `TÊN SẢN PHẨM:` |
| 1 | **`BVCN`** — Bản vẽ công nghệ | **`01`** | Có | Tiêu đề `BẢN VẼ CÔNG NGHỆ / (HOẶC BẢN VẼ TỔNG LẮP, BẢN VẼ SỬA CHỮA)`; hình chiếu 2D tỷ lệ lớn toàn khổ + kích thước + đường tâm + YCKT chung tách dòng; có bảng kê rút gọn (`VT \| Tên gọi \| Ký hiệu \| S.lg`) cho cụm/tổng lắp |
| 2 | **`QDC`** — Quy định chung | **`02`** | Có | Dải tiêu đề phụ `QUY ĐỊNH CHUNG VỀ KỸ THUẬT VÀ AN TOÀN`; nội dung `3,3 mm`; Điều 1 nêu rõ tên đối tượng; Điều 6 an toàn chuẩn chính tả `"cầu dao tổng"` |
| 3 | **`SDQT`** — Sơ đồ quá trình | **`03`** | Có | Lưu đồ zic-zắc khớp 100% trình tự PTT trang kế tiếp; ô quy trình lớn (`64 × 24 mm`), chữ `3,2 mm` |
| 4 | **`PTT`** — Tiến trình công nghệ | **`04`** *(tự ngắt 23 dòng/tờ)* | Có | Chữ bảng `3,0 mm`; cột `Định mức` ghi số thuần (`0,25`), đủ cột `Nơi thực hiện` |
| 5..N | **`PNC` / `PLR`** — Phiếu NC / Lắp ráp | **`05..N`** | Có | Tờ cuối có `Tờ số == Số tờ`; `TL hỏng:` để trống như mẫu gốc; đơn vị `ĐM` thống nhất `giờ/sp`; dấu `;` cho bước trung gian và `.` cho bước cuối; cột `Ngày` trích trực tiếp từ khung tên `KTM` Inventor |

**Quy chuẩn vật liệu & sơn cơ quan mặc định:**
- Nhôm: `Hợp kim nhôm 6061 TCVN 5910:1995` *(có công đoạn sơn 2 thành phần màu xanh quân sự)*.
- Đồng: `Hợp kim đồng LCuZn20 TCVN 1659-75` *(bỏ công đoạn sơn)*.
- Phi kim (`Nhựa POM`, `Cao su tấm`, `Tấm Mica trong suốt`): *(bỏ công đoạn sơn)*.

---

## 4. Cấu trúc thư mục mã nguồn

```text
STV-QTCN-System/
├── Name.txt                             # Cấu hình đa hồ sơ [SECTION] tên Đơn vị / Bộ phận (sửa bằng Notepad)
├── README.md                            # Tài liệu khoa học & hướng dẫn toàn hệ thống (file này)
├── HANDOFF_QTCN_START.md                # Hồ sơ bàn giao ngữ cảnh & quyết định kỹ thuật
├── .gitignore                           # Bảo vệ dữ liệu dự án, file .local.json và cache dung lượng lớn
├── config/
│   ├── agency.example.json              # Mẫu cấu hình cơ quan (sao chép thành agency.local.json)
│   ├── env.example.json                 # Mẫu đường dẫn phần mềm/Conda (sao chép thành env.local.json)
│   └── qtcn_plan.schema.json            # JSON Schema chuẩn hóa dữ liệu qtcn_plan/1.0
├── bridge_inventor/                     # Cầu nối Autodesk Inventor 2021+ Read-Only COM
│   ├── scan_sheets.py                   # Quét nhanh toàn bộ tờ .idw -> idw_sheet_index.json
│   ├── extract_hierarchy.py             # Trích xuất 2 kênh (dossier.json + DXF 1:1 + preview.png)
│   ├── verify_dxf_1to1.py               # Kiểm chứng tỷ lệ 1:1 DXF xuất từ Inventor
│   └── inventor_dxf_1to1.ini            # Cấu hình DXF Translator Model Space 1:1 (mm)
├── knowledge_qtcn/                      # Cơ sở tri thức công nghệ cơ khí
│   ├── loader.py                        # Bộ phân họ 6 nhóm chi tiết & dựng khung qtcn_plan
│   ├── part_families/                   # 6 tệp YAML công nghệ (Trục/Bạc, Tấm/Đế, Hàn, Kim loại tấm, Phi kim, Lắp ráp)
│   ├── machine_catalog/                 # Danh mục máy xưởng & dụng cụ cắt/đo
│   └── cutting_data/                    # Dữ liệu chế độ cắt theo nhóm vật liệu
├── capp_engine/                         # Bộ tính toán công nghệ & phân trang tự động
│   ├── stock_allowance.py               # Chọn phôi, lượng dư gia công & hệ số sử dụng vật liệu
│   ├── cutting_calc.py                  # Tính Vc, n, S, ap và thời gian máy Tm (tiện/phay/khoan)
│   ├── paginator.py                     # Phân trang 6 phần V6 (BIA=0, BVCN=01..N, PTT 23 dòng, PNC 8 dòng)
│   ├── excel_exporter.py                # Xuất Excel định mức vật tư/giờ công & bảng Cổng duyệt #1
│   └── pipeline.py                      # Điều phối trọn gói CAPP cho từng quyển QTCN
├── sketch_composer/                     # Bộ dựng sơ đồ nguyên công 2D & BVCN (V5/V6)
│   └── composer.py                      # Co cụm hình chiếu, DIMEXO=0 + bắt đỉnh thật, đường tâm, dung sai ISO
├── templates_cad/
│   ├── dwt_generated/
│   │   ├── khung_qtcn.json              # Tọa độ chính xác 100% hệ khung A4 ngang V6
│   │   └── STV_QTCN_Base.dxf            # Template sạch chứa TextStyle 'To bia QT' & 'TCVN' (không lưu dimrnd)
│   ├── blocks_fixture/
│   │   └── fixture_blocks.json          # Thư viện 14+ block ký hiệu định vị, kẹp chặt W, dao cắt S
│   └── raw_samples/                     # Nơi đặt file .dwg mẫu cơ quan (được gitignore tự động)
├── scripts/                             # Các kịch bản điều phối & công cụ đóng gói
│   ├── agency_profile.py                # Bộ phân giải đa hồ sơ [SECTION] từ Name.txt & khung tên Inventor
│   ├── qtcn_frame_builder.py            # Trình biên dịch spec stv.dwg/1.0 (BIA/BVCN/QDC/SDQT/PTT/PNC/PLR)
│   ├── build_project_3tier_map.py       # Phân cấp 3 tầng + chia Wave cuốn chiếu từ idw_sheet_index.json
│   ├── run_cluster_qtcn.py              # Chạy 3 pha (extract / plan / compile + AutoCAD) theo từng Wave
│   ├── build_final_project_package.py   # Tổng hợp Master Index Excel & SHA-256 toàn dự án
│   ├── build_qtcn_plugin.py             # Đóng gói & cài đặt tự động Antigravity Plugin `stv-qtcn`
│   └── build_v6_2samples.py             # Kịch bản kiểm chứng nhanh V6 trên 2 mẫu đại diện
├── tests/                               # Bộ kiểm thử đơn vị tự động (pytest)
│   ├── test_qtcn_6gaps.py               # Kiểm thử 6 khối chức năng lõi CAPP/CAD
│   └── test_qtcn_stage4.py              # Kiểm thử quy chuẩn V4/V5/V6, BVCN, Name.txt [SECTION] & phân cấp 3 tầng
├── docs/                                # Tài liệu đặc tả kiến trúc & lộ trình
│   ├── ROADMAP.md
│   └── SCHEMA_QTCN_PLAN_1_0.md
└── .agents/skills/
    ├── qtcn-orchestrator/SKILL.md       # Skill điều phối cấp workspace
    └── autocad-stv/                     # Git submodule: gennhan/autocad-stv-skills (+ STV-Mechanical-Standard)
```

---

## 5. Hướng dẫn cài đặt

### 5.1. Yêu cầu phần mềm & hệ thống
- **Hệ điều hành:** Windows 10 / 11 (64-bit, PowerShell 5.1+).
- **Phần mềm CAD:**
  - **Autodesk Inventor 2021+** (chỉ cần mở sẵn bộ `.idw` ở chế độ xem khi trích xuất).
  - **AutoCAD 2027** (hoặc 2021+) kèm bộ lệnh in tự động `STVPlot_V2.5.lsp`.
- **Quản lý Python:** **Anaconda / Miniconda** (không dùng Python trần và không tạo `.venv`).
- **Git:** Git for Windows 2.40+.

### 5.2. Tải mã nguồn & Submodule
```powershell
git clone --recurse-submodules https://github.com/gennhan/STV-QTCN-System.git
cd STV-QTCN-System
```
*(Nếu đã `git clone` mà quên cờ `--recurse-submodules`, chạy bổ sung: `git submodule update --init --recursive`.)*

### 5.3. Thiết lập môi trường Anaconda

1. **Môi trường `qtcn_py` (Python 3.14 — lõi QTCN, DXF, AutoCAD COM, PDF QA, pytest):**
   ```powershell
   conda create -n qtcn_py python=3.14 -y
   conda run -n qtcn_py pip install -r .agents/skills/autocad-stv/requirements.txt
   conda run -n qtcn_py pip install pyyaml openpyxl shapely pytest
   ```
2. **Môi trường `cad_py` (Python 3.11 — cầu nối Inventor Read-Only COM):**
   ```powershell
   conda create -n cad_py python=3.11 -y
   conda run -n cad_py pip install pywin32 ezdxf
   ```
3. **Môi trường `agy_py` (Python 3.11 — CAPP Engine & xử lý Excel/JSON):**
   ```powershell
   conda create -n agy_py python=3.11 -y
   conda run -n agy_py pip install pyyaml openpyxl jsonschema
   ```

### 5.4. Cấu hình cục bộ & Đa hồ sơ đơn vị (`Name.txt`)

1. **Sao chép các file cấu hình cục bộ (đã được `.gitignore` bảo vệ, không đẩy lên GitHub):**
   ```powershell
   Copy-Item config\env.example.json config\env.local.json
   Copy-Item config\agency.example.json config\agency.local.json
   Copy-Item .agents\skills\autocad-stv\config\site.example.json .agents\skills\autocad-stv\config\site.local.json
   ```
2. **Cập nhật đường dẫn `STVPlot_V2.5.lsp` trong `.agents/skills/autocad-stv/config/site.local.json`** trỏ đúng đến file Lisp trên máy của bạn và đảm bảo `"gan_phien_dang_mo": false`.
3. **Khai báo danh sách tên Đơn vị / Bộ phận trong [Name.txt](Name.txt)** (mở sửa trực tiếp bằng Notepad, lưu UTF-8):
   ```ini
   MAC_DINH = TTCN

   [TTCN]
   BIA_DONG_1 = TRUNG TÂM CÔNG NGHỆ
   BIA_DONG_2 = PHÒNG CÔNG NGHỆ
   DON_VI = Trung tâm Công nghệ
   BO_PHAN = PCN

   [HVKTQS]
   BIA_DONG_1 = HỌC VIỆN KỸ THUẬT QUÂN SỰ
   BIA_DONG_2 = TRUNG TÂM CÔNG NGHỆ
   DON_VI = Học viện KTQS
   BO_PHAN = TTCN

   [Z111]
   BIA_DONG_1 = TỔNG CÔNG TY CÔNG NGHIỆP QUỐC PHÒNG
   BIA_DONG_2 = NHÀ MÁY CƠ KHÍ Z111
   DON_VI = Nhà máy Z111
   BO_PHAN = Phòng Công nghệ
   ```
   Kiểm tra nhanh danh sách hồ sơ đã nạp:
   ```powershell
   conda run -n qtcn_py --no-capture-output python scripts/agency_profile.py --list
   ```

---

## 6. Hướng dẫn sử dụng (Quy trình 5 giai đoạn)

> **Lưu ý an toàn:** Mở sẵn file bản vẽ `.idw` trong Autodesk Inventor trước khi chạy Giai đoạn 1–2. Mọi lệnh AutoCAD ở Giai đoạn 3 đều chạy trên phiên AutoCAD biệt lập, không ảnh hưởng bản vẽ bạn đang mở.

### Giai đoạn 1 — Quét & Phân cấp 3 tầng từ Inventor
```powershell
# 1. Quét toàn bộ danh mục tờ bản vẽ từ file .idw đang mở (Read-Only)
conda run -n cad_py --no-capture-output python -X utf8 bridge_inventor/scan_sheets.py --out workspace/DU_AN_MOI/01_from_inventor/idw_sheet_index.json

# 2. Phân cấp 3 tầng (Tự động loại mạch PCB, giữ đúng thứ tự cây Inventor)
conda run -n agy_py --no-capture-output python -X utf8 scripts/build_project_3tier_map.py --index workspace/DU_AN_MOI/01_from_inventor/idw_sheet_index.json --out-dir workspace/DU_AN_MOI/00_project_map
```
Kết quả sinh ra `PROJECT_3TIER_ROLLOUT_MAP.md` và `PROJECT_3TIER_TRACKER.xlsx` chia sẵn danh sách các Wave (đợt cuốn chiếu) theo cụm chính.

### Giai đoạn 2 — Trích xuất 2 kênh & Lập kế hoạch CAPP (Cổng duyệt #1)
```powershell
# Pha 1: Trích xuất dossier.json + DXF 1:1 + preview.png cho 1 Wave
conda run -n cad_py --no-capture-output python -X utf8 scripts/run_cluster_qtcn.py --work-dir workspace/DU_AN_MOI --wave WAVE_01_00_TONG_LAP --phase extract

# Pha 2: Tính phôi, chế độ cắt, định mức & xuất bảng Cổng duyệt #1
conda run -n agy_py --no-capture-output python -X utf8 scripts/run_cluster_qtcn.py --work-dir workspace/DU_AN_MOI --wave WAVE_01_00_TONG_LAP --phase plan
```
**Thực hiện Cổng duyệt #1:** Mở file `*_GATE1_REVIEW.md` / `.xlsx` để rà soát vật liệu, công đoạn sơn và thứ tự nguyên công. Nếu cần ghi đè vật liệu hàng loạt, truyền thêm `--material-overrides path/to/overrides.json`.

### Giai đoạn 3 — Biên dịch Spec V6 & Chạy lô AutoCAD 2027 + STVPlot V2.5
```powershell
# Biên dịch đầy đủ 6 phần V6 (BIA + BVCN + QDC + SDQT + PTT + PNC/PLR), kiểm tra validate_spec,
# chạy lô AutoCAD 2027 và in PDF A4 tự động (chọn hồ sơ đơn vị trong Name.txt qua --agency-profile)
conda run -n qtcn_py --no-capture-output python -X utf8 scripts/run_cluster_qtcn.py --work-dir workspace/DU_AN_MOI --wave WAVE_01_00_TONG_LAP --phase compile --agency-profile TTCN --run-autocad
```
*(Nếu dự án có đặt riêng `workspace/DU_AN_MOI/Name.txt`, hệ thống tự động ưu tiên file đó mà không cần truyền `--agency-profile`.)*

### Giai đoạn 4 — Nghiệm thu trực quan Cổng duyệt #2
Mở thư mục `workspace/DU_AN_MOI/<WAVE_ID>/04_pdf_release/qa_pdf_previews/` để kiểm tra ảnh PNG render từ PDF:
- Trang Bìa đúng chữ đứng `To bia QT`, hậu tố `QT`, `Số tờ` không tính Trang Bìa, đúng tên đơn vị.
- Tờ `01` (`BẢN VẼ CÔNG NGHỆ`) hình chiếu tỷ lệ lớn, `DIMEXO = 0` gióng sát đỉnh cạnh thật, YCKT xuống dòng sạch, có bảng kê cho cụm/tổng lắp.
- Tờ `PNC/PLR` đủ đường tâm TCVN, dung sai trục/lỗ, `TL hỏng:` trống, cột `Ngày` khớp Inventor, bảng NVL/TB và ô vật liệu không tràn viền.

### Giai đoạn 5 — Đóng gói phát hành & SHA-256
Mỗi Wave tự sinh `release_manifest_sha256.json` cùng thư mục `excel_dinh_muc/`. Khi hoàn tất toàn bộ các Wave, tổng hợp mục lục toàn dự án bằng:
```powershell
conda run -n agy_py --no-capture-output python -X utf8 scripts/build_final_project_package.py
```

---

## 7. Đóng gói, Cài đặt & Quy trình vận hành Antigravity Plugin (`stv-qtcn`)

Hệ thống hỗ trợ đóng gói trọn bộ thành **Antigravity Plugin độc lập** (`stv-qtcn`, ~5,2 MB, kèm sẵn companion skill `autocad-stv`, bộ quy tắc `rules/AGENTS.md` và file `Name.txt`) để vận hành từ **mọi thư mục dự án khác trên máy**.

### 7.1. Đóng gói & Cài đặt trên máy mới

**Trên máy phát triển (đóng gói & cập nhật plugin cục bộ):**
```powershell
# Đóng gói vào dist/stv-qtcn-plugin/ và tự động cài vào %USERPROFILE%\.gemini\config\plugins\stv-qtcn\
conda run -n qtcn_py --no-capture-output python scripts/build_qtcn_plugin.py
```
*(Khi chạy lại để cập nhật phiên bản mới, công cụ **tự động bảo toàn** các file cấu hình người dùng đã chỉnh: `Name.txt`, `agency.local.json`, `site.local.json`.)*

**Khi cài đặt sang máy trạm mới:**
1. Cài **Miniconda** (gọn nhẹ ~100 MB, không cần Anaconda Full) và tạo 3 môi trường Conda `qtcn_py`, `cad_py`, `agy_py` theo [Mục 5.3](#53-thiết-lập-môi-trường-anaconda).
2. Chép thư mục `dist/stv-qtcn-plugin/` vào `%USERPROFILE%\.gemini\config\plugins\stv-qtcn\`.
3. Chỉnh 2 file cấu hình cục bộ theo máy mới:
   - Đường dẫn `STVPlot_V2.5.lsp` trong `skills/autocad-stv/config/site.local.json` (giữ `"gan_phien_dang_mo": false`).
   - Tên đơn vị / bộ phận trong `Name.txt` đặt ngay tại thư mục gốc plugin.

### 7.2. Chọn công cụ (App / IDE / VS Code) & Điều kiện mở phần mềm CAD

Cả 3 bề mặt đều đọc chung 1 thư mục plugin toàn cục `%USERPROFILE%\.gemini\config\plugins\stv-qtcn\`:

| Bề mặt Antigravity | Mức khuyến nghị | Mục đích phù hợp nhất |
|---|---|---|
| **Antigravity App** *(Khuyến nghị số 1)* | ⭐⭐⭐⭐⭐ | **Vận hành lập QTCN hằng ngày:** nhẹ RAM khi chạy song song Inventor + AutoCAD; theo dõi `Background Tasks`, xem ảnh QA PNG, kéo-thả ảnh lỗi CAD trực tiếp; hỗ trợ đủ mọi loại tài khoản (cá nhân, Workspace, Team, PAYG). |
| **Antigravity IDE** | ⭐⭐⭐⭐ | **Chỉnh sửa mã nguồn / YAML công nghệ:** soạn thảo code, xem diff trực tiếp trong repo `STV-QTCN-System` (chỉ hỗ trợ tài khoản Google cá nhân). |
| **VS Code Extension** | ⭐⭐⭐ | Phù hợp nếu đã quen làm việc cố định trong VS Code sẵn có. |

**Trạng thái phần mềm CAD trước khi chạy Plugin:**

| Phần mềm | Có cần mở sẵn? | Cơ chế hoạt động |
|---|---|---|
| **Autodesk Inventor** | **CÓ — Bắt buộc mở sẵn file `.idw` nguồn** *(ở bước Quét & Trích xuất)* | Kết nối COM ở chế độ **chỉ đọc (Read-Only)**, tuyệt đối không Save/thay đổi file nguồn. Sau khi xong pha `extract` có thể đóng Inventor. |
| **AutoCAD** | **KHÔNG cần mở sẵn** *(đang mở vẽ việc khác vẫn giữ bình thường)* | Plugin tự mở **1 phiên AutoCAD biệt lập chạy ngầm**, tự vẽ DWG, kiểm tra `inspect_dwg`, in PDF A4 bằng `STVPlot V2.5` rồi tự đóng sạch — không ảnh hưởng cửa sổ AutoCAD của người dùng. |

### 7.3. Quy trình vận hành nhanh 5 bước cho kỹ sư

1. **Chuẩn bị (30 giây):** Mở file bản vẽ `.idw` nguồn trên **Autodesk Inventor** (không cần mở AutoCAD). Nếu thêm đơn vị mới thì dán thêm khối `[TEN_DON_VI]` vào `Name.txt` bằng Notepad; nếu dùng hồ sơ có sẵn (`TTCN`, `HVKTQS`, `Z111`) thì không cần mở file.
2. **Mở Antigravity App:** Chọn hoặc tạo mới thư mục dự án đầu ra (VD: `D:\DuAn_2027\SanPham_A\`).
3. **Bước 1 — Quét & Lập Cổng duyệt #1:** Nhắn trực tiếp bằng tiếng Việt trong khung chat:
   > *"Quét bộ bản vẽ Inventor đang mở, phân cấp 3 tầng (bỏ mạch PCB) và lập kế hoạch Cổng duyệt #1 cho Wave 1."*
4. **Bước 2 — Kỹ sư duyệt Cổng #1:** Rà soát nhanh bảng `GATE1_REVIEW.md` / `.xlsx` (vật liệu, phôi, bỏ sơn đồng & phi kim, thứ tự nguyên công) rồi chốt kèm tên hồ sơ đơn vị:
   > *"Chốt Cổng #1, vật liệu Nhôm 6061, chạy xuất toàn bộ QTCN theo hồ sơ `TTCN`."*
5. **Bước 3 — Tự động xuất hồ sơ V6 & Duyệt Cổng #2:** Plugin tự dựng đủ **6 phần chuẩn V6** (`BIA [0]` → `BVCN [01]` → `QDC [02]` → `SDQT [03]` → `PTT [04]` → `PNC/PLR [05..N]`, ghép khít `297 mm`, `DIMEXO = 0` gióng sát cạnh thật), tự chạy AutoCAD ngầm xuất **DWG + PDF A4 (`STVPlot V2.5`) + Excel định mức + SHA-256** và trả ảnh QA PNG để kỹ sư duyệt **Cổng #2** trước khi bàn giao.

---

## 8. Kiểm thử & Nghiệm thu

Chạy toàn bộ bộ kiểm thử tự động offline (không cần mở Inventor/AutoCAD):
```powershell
conda run -n qtcn_py --no-capture-output pytest -q tests/test_qtcn_6gaps.py tests/test_qtcn_stage4.py
```
Kết quả chuẩn: **`11 passed` (~1 giây)**, bao phủ:
- Cấu trúc khung & layer đỏ `0,70 mm` (`Be mat gia cong`).
- Phân trang đa tờ V6 (`BIA = sheet 0`, `BVCN = 01`, `QDC = 02`, `SDQT = 03`, `PTT` 23 dòng/tờ, `PNC` 8 dòng NVL-TB/tờ).
- Dựng sơ đồ 2D (`composer.py`), thu gọn khoảng trắng hình chiếu, đường tâm TCVN, dung sai ISO (`H7`/`g6`).
- Phân loại bản vẽ & BOM Inventor (`BL`/`BK`/`BVCT`/`TC`/`PCB`), file `inventor_dxf_1to1.ini`.
- Tính phôi, chế độ cắt, định mức giờ công & xuất Excel.
- Phân giải đa hồ sơ `[SECTION]` trong `Name.txt` (`TTCN`, `HVKTQS`, `Z111`) và chuẩn hóa hậu tố `QT`.

---

## 9. Quy ước đặt Tag & Phát hành phiên bản (Git Tags)

Dự án áp dụng chuẩn **Semantic Versioning (`vMAJOR.MINOR.PATCH`)** cho Git Tags & GitHub Releases:

| Tag chuẩn | Ý nghĩa | Ví dụ |
|---|---|---|
| `v1.0.0` | Bản phát hành ổn định đầy đủ chuẩn QTCN V6 + Plugin `stv-qtcn` + `Name.txt` đa hồ sơ | `git tag -a v1.0.0 -m "Release v1.0.0: STV-QTCN V6 + Antigravity Plugin"` |
| `v1.1.0` | Bổ sung tính năng mới tương thích ngược (VD: thêm họ chi tiết, thêm mẫu khung mới) | `v1.1.0` |
| `v1.0.1` | Sửa lỗi nhỏ / tinh chỉnh bố cục, chính tả, định mức | `v1.0.1` |

---

## 10. Tài liệu tham chiếu

- [docs/ROADMAP.md](docs/ROADMAP.md) — Lộ trình 4 chặng phát triển hệ thống.
- [docs/SCHEMA_QTCN_PLAN_1_0.md](docs/SCHEMA_QTCN_PLAN_1_0.md) — Đặc tả chuẩn dữ liệu `qtcn_plan/1.0`.
- [HANDOFF_QTCN_START.md](HANDOFF_QTCN_START.md) — Hồ sơ bàn giao & nhật ký quyết định kỹ thuật.
- [.agents/skills/qtcn-orchestrator/SKILL.md](.agents/skills/qtcn-orchestrator/SKILL.md) — Quy chuẩn vận hành Skill QTCN.
- [gennhan/autocad-stv-skills](https://github.com/gennhan/autocad-stv-skills) — Skill AutoCAD TCVN nền tảng.
- [gennhan/STV-Mechanical-Standard](https://github.com/gennhan/STV-Mechanical-Standard) — Tiêu chuẩn trình bày bản vẽ cơ khí TCVN/ISO.
