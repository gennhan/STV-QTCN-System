# Hồ sơ Chuyển tiếp Dự án — Hệ thống Lập Quy trình Công nghệ Tự động (`STV-QTCN-System`)

> **Mục đích file này:** Tài liệu chuyển tiếp đầy đủ ngữ cảnh để bạn mở trực tiếp thư mục `D:\Antigravity\CAD-CAM-CAE\STV-QTCN-System` trong một phiên làm việc Antigravity mới, tách biệt hoàn toàn với `inventor-automation-skill`, và triển khai tuần tự từng chặng mà không mất bất kỳ phân tích hay cấu hình nào.
>
> **Ngày khởi tạo:** 2026-12-18

---

## 1. Bức tranh tổng thể & Mục tiêu dự án

- **Đầu vào:**
  1. File bản vẽ `.idw` đã hoàn chỉnh kích thước đang mở trong **Autodesk Inventor 2021** (kèm mô hình `.iam`/`.ipt` liên kết).
  2. Bộ file **CAD QTCN mẫu chuẩn của cơ quan** do người dùng đặt vào `templates_cad/raw_samples/`.
- **Đầu ra:**
  1. Cây thư mục bản vẽ phân cấp xuất sang AutoCAD (`BL`, `BVCT`) sạch, tỷ lệ `1:1` trên Model Space.
  2. Hồ sơ **Quy trình công nghệ chế tạo & lắp ráp (QTCN)** đồng bộ chuẩn TCVN/STV: Bìa, Phiếu tiến trình (`PTT`), Phiếu nguyên công (`PNC` kèm **Sơ đồ nguyên công** tô đỏ bề mặt gia công + ký hiệu định vị/lực kẹp `W`), Phiếu công nghệ lắp ráp (`PLR`).
  3. Phát hành trọn bộ **DWG + PDF đóng quyển (`STVPlot`) + Excel định mức phôi/dụng cụ/thời gian** từ **1 nguồn chân lý duy nhất (`qtcn_plan.json`)**.

---

## 2. Những gì ĐÃ khởi tạo sẵn trong thư mục này

Cấu trúc dự án tại `D:\Antigravity\CAD-CAM-CAE\STV-QTCN-System\` đã được dựng hoàn chỉnh:

```text
STV-QTCN-System/
├── HANDOFF_QTCN_START.md              # File này — đọc đầu tiên khi bắt đầu phiên mới
├── README.md                          # Tổng quan dự án
├── .gitignore                         # Chặn file cấu hình cục bộ & dữ liệu khách hàng
├── .agents/skills/
│   ├── autocad-stv/                   # ĐÃ CÀI: gennhan/autocad-stv-skills v1.2.0 + submodule standards/ (STV-Mechanical-Standard)
│   └── qtcn-orchestrator/SKILL.md     # ĐÃ TẠO: Skill khung điều phối 5 giai đoạn + 2 cổng duyệt
├── bridge_inventor/                   # Chặng 2: Cầu nối Read-Only Inventor -> cây phân cấp + dossier.json + DXF 1:1
├── capp_engine/                       # Chặng 3: Tính toán xác định (phôi, lượng dư, chế độ cắt, phân trang bảng)
├── sketch_composer/                   # Chặng 3: Tạo sơ đồ nguyên công từ DXF 1:1 + Block đồ gá + tô đỏ nét gia công
├── templates_cad/
│   ├── raw_samples/                   # >>> NGƯỜI DÙNG ĐẶT FILE CAD QTCN MẪU CHUẨN VÀO ĐÂY <<<
│   ├── blocks_fixture/                # Block định vị, kẹp chặt TCVN chuẩn hóa
│   └── dwt_generated/                 # Template .dwt + khung_qtcn.json sinh ra ở Chặng 1
├── knowledge_qtcn/
│   ├── part_families/                 # Quy trình mẫu chuẩn hóa theo 6 họ chi tiết (GT)
│   ├── machine_catalog/               # Danh mục máy móc thực tế tại xưởng
│   └── cutting_data/                  # Bảng tra chế độ cắt & lượng dư gia công
├── config/env.example.json            # Mẫu cấu hình môi trường Conda + Inventor + AutoCAD
├── docs/ROADMAP.md                    # Lộ trình chi tiết 4 chặng cuốn chiếu
└── workspace/                         # Đầu ra theo từng mã sản phẩm (tách khỏi mã nguồn)
```

### Kết quả kiểm tra môi trường thực tế trên máy (đã đo lúc khởi tạo)
Đã chạy `.agents/skills/autocad-stv/scripts/kiem_moi_truong.py` trên `cad_py`, kết quả chính xác:
- **Đã `[OK]`:** `ezdxf 1.4.5`, `pymupdf 2.2`, `pywin32 312`, `pytest 9.2.0`, `standards/` (`STV-Mechanical-Standard`), `data/*.json`, font `C:\Windows\Fonts\ariali.ttf`, **AutoCAD 2027 (`AutoCAD.Application.26`)**.
- **4 việc nhỏ cần hoàn tất ở đầu Chặng 1:**
  1. **Môi trường Python cho `autocad-stv`:** Hiện `cad_py` và `agy_py` đều là **Python 3.11.18** (Anaconda), còn `autocad-stv` v1.2.0 kiểm tra yêu cầu `Python >= 3.13` (và thiếu `opencv-python-headless`, `pillow` trong `cad_py`). Trong Chặng 1 cần quyết định một trong hai cách (không tạo `.venv`, tuân thủ quy tắc Anaconda):
     - *Phương án A (khuyến nghị):* Tạo 1 môi trường Conda mới `qtcn_py` chạy Python 3.13/3.14 cài đủ `requirements.txt` của `autocad-stv` (hoặc cài bổ sung `opencv-python-headless`, `pillow` vào `cad_py` rồi chạy `pytest -q tests` của `autocad-stv` để kiểm chứng tương thích với Python 3.11).
  2. Chép `.agents/skills/autocad-stv/config/site.example.json` → `site.local.json` và `config/env.example.json` → `config/env.local.json`.
  3. Cập nhật đường dẫn `stvplot.lsp` trong `site.local.json` sang bản hiện có trên máy: `D:\Antigravity\CAD-CAM-CAE\STVPlot V2.3\STVPlot_V2.3.lsp` (hoặc bản V2.4 nếu có).
  4. Kiểm tra kết nối AutoCAD 2027 bằng lệnh test không đụng phiên làm việc (`draw_spec.py` mẫu tối thiểu).

---

## 3. Quy tắc kỹ thuật bắt buộc (phải giữ xuyên suốt dự án)

1. **Khóa chặt Anaconda:** Tuyệt đối không chạy lệnh trần `python`/`python3`/`py`/`pip` và không tự tạo `.venv`. Mọi script đều chạy qua `conda run -n <env> --no-capture-output python ...` (`cad_py` cho Inventor/AutoCAD/DXF, `agy_py` cho tính toán/Excel/JSON — hoặc `qtcn_py` nếu tạo thêm).
2. **Bảo vệ tuyệt đối file nguồn & phiên làm việc:**
   - `bridge_inventor/` chỉ hoạt động **Read-Only** — không chỉnh sửa hay ghi đè file `.idw`/`.iam`/`.ipt` của bộ thiết kế.
   - `autocad-stv` mặc định mở phiên AutoCAD riêng rồi tự đóng, không đụng phiên AutoCAD người dùng đang mở.
3. **Trích xuất 2 kênh song song (Dual-Channel):** Không để AI chỉ nhìn ảnh DWG phẳng để suy ngược công nghệ. Luôn đọc song song `dossier.json` + `hierarchy_manifest.json` (từ Inventor API) và `DXF Model Space 1:1` (hình học sạch để dựng sơ đồ nguyên công).
4. **2 Cổng duyệt kỹ sư (Human-in-the-Loop):**
   - **Cổng #1:** Duyệt `qtcn_plan.json` (xuất kèm bảng Markdown/Excel) trước khi sinh bất kỳ file DWG nguyên công nào.
   - **Cổng #2:** Nghiệm thu `inspect_dwg.py` + ảnh PNG `xem_truoc.py` trước khi chạy `stvplot_run.py` in PDF đóng quyển.
5. **Tách biệt Suy luận (LLM) và Tính toán (Python):** LLM đề xuất phương án công nghệ, chọn chuẩn, diễn giải bước; `capp_engine/` tính lượng dư, chuỗi kích thước, chế độ cắt (`Vc, n, f, ap`), thời gian `Tm`, định mức phôi và gắn nhãn `known` / `[KN]`.
6. **Gom lô AutoCAD:** Luôn chạy hàng loạt qua `chay_lo.py` (1 phiên AutoCAD duy nhất).

---

## 4. 6 Khoảng trống của `autocad-stv-skills` v1.2.0 cần bổ sung cho QTCN

`autocad-stv` v1.2.0 đã có `stv.dwg/1.0` (24 entity), `chay_lo.py`, `dwg_profile.py`, `tcvn_audit/fix.py`, `inspect_dwg.py`, `stvplot_run.py`. Khi phát triển dự án này, cần bổ sung 6 mảnh ghép chuyên biệt QTCN:
1. **Khung biểu mẫu QTCN (`khung_qtcn.json`):** Bổ sung khung `Bìa`, `PTT`, `PNC`, `PLR` học trực tiếp từ `templates_cad/raw_samples/` (hiện mới có khung `TK` và `BK`).
2. **Tự động ngắt trang bảng (Multi-page Pagination):** Tự chia bảng dài sang nhiều tờ A4/A3 kế thừa dòng tiêu đề và đánh số `Tờ / Số tờ`.
3. **`Operation Sketch Composer` (`sketch_composer/`):** Nạp `DXF 1:1`, căn khung sơ đồ nguyên công, chuyển nét nền mảnh, tô đỏ nét đậm (`0,7 mm`) bề mặt gia công, gắn Block định vị/lực kẹp `W`, giữ đúng kích thước nguyên công.
4. **`bridge_inventor/` (Read-Only):** Xuất cây phân cấp + `dossier.json` + `DXF 1:1` + `preview.png` từ Inventor đang mở.
5. **`capp_engine/` (`agy_py`):** Tính phôi, lượng dư, chế độ cắt, thời gian máy và xuất song song Excel định mức.
6. **Thư viện 6 họ chi tiết (`knowledge_qtcn/`):** Chuẩn hóa QTCN mẫu cơ quan thành quy tắc tái sử dụng theo Group Technology.

---

## 5. Ngữ cảnh Pilot Chuẩn (sẵn sàng kiểm chứng ở Chặng 2 & Chặng 3)

- **Bộ bản vẽ nguồn thực tế trên máy:**
  - File `.idw` tổng: `D:\ST-Viet\2026\V1\HS-19102026\2D\19.TB-MP-HLCTĐK.00.00.00.00.idw` (173 tờ: 68 `BVCT`, 20 `BL`, 29 `BK`, 54 `PCB/KM/BS`, 2 mục lục/sơ đồ).
- **Cụm Pilot lý tưởng:** **Cụm `19.TB-MP-HLCTĐK.02.02.01.00 - Cụm cố đinh máy tính`** (Sheet `#55 BK` + Sheet `#56 BL`, tham chiếu `D:\ST-Viet\2026\V1\Vali máy tính\Clamp\V2\V5_Assembly_CLAMPED.iam`, kích thước bao `39 × 45 × 41,45 mm`, 9 mục):
  1. `1` — `Trục chính` (`BVCT`, Ø12 — *Họ Trục tiện*)
  2. `2` — `Đế nhôm` (`BVCT`, 26×45×4, 2 rãnh pitch 34 — *Họ Tấm/Đế phay CNC*)
  3. `3` — `Nắp chặn` (`BVCT`, Ø21,17 — *Họ Tròn xoay*)
  4. `4` — `Trụ ngoài` (`BVCT`, Ø20 có tay kẹp — *Họ Tiện + Phay CNC*)
  5. `5` — `Bạc nhựa POM` (`BVCT`, Ø13,6/Ø12,1 — *Họ Phi kim/Nhựa tiện*)
  6. `6` — `Đệm cao su` (`BVCT`, 10×10×1,5 — *Họ Cao su/Cắt tấm*)
  7. `7` — `Lò xo ép` (`TC` / mua sẵn hoặc gia công lò xo)
  8. `8` — `Bu lông chìm M5×15` (`TC` — mua sẵn, chỉ đưa vào QTCN Lắp)
  9. `9` — `Bu lông chìm M4×15` (`TC` — mua sẵn, chỉ đưa vào QTCN Lắp)
- **Bài học COM Inventor 2021 quan trọng cần kế thừa từ dự án trước:**
  - Trên `.idw` 173 tờ, **không** gọi `doc.Update2(True)` toàn file; kích hoạt từng sheet (`sh.Activate()`) rồi xử lý.
  - Tuyệt đối **không** gọi `curve.ModelGeometry` trên `SectionDrawingView.DrawingCurves` của bản vẽ lắp (gây crash `Inventor.exe`, `-2147023170`).
  - Tham khảo các helper COM đã kiểm chứng tại dự án cũ (chỉ đọc tham khảo nếu cần): `d:\Antigravity\CAD-CAM-CAE\Inventor-Automation\inventor-automation-skill\scripts\inv_export.py` và `inv_drawing_package.py`.

---

## 6. Việc làm ngay khi bạn mở dự án `STV-QTCN-System`

1. **Bước của người dùng (trước khi bắt đầu Chặng 1):**
   - Copy các file CAD QTCN mẫu chuẩn (`.dwg`/`.dxf` và `.pdf`/`.xlsx` nếu có) vào thư mục:
     `D:\Antigravity\CAD-CAM-CAE\STV-QTCN-System\templates_cad\raw_samples\`
   - (Nếu có) chuẩn bị danh sách máy móc hiện có của xưởng để ghi vào `knowledge_qtcn/machine_catalog/`.
2. **Câu lệnh khởi động cho Agent ở phiên làm việc mới:**
   > *"Đọc `HANDOFF_QTCN_START.md`, `docs/ROADMAP.md` và `.agents/skills/qtcn-orchestrator/SKILL.md`. Tôi đã đặt các file CAD QTCN mẫu chuẩn vào `templates_cad/raw_samples/`. Hãy bắt đầu triển khai **Chặng 1**: kiểm tra/cấu hình môi trường `autocad-stv`, chạy `dwg_profile.py` phân tích toàn bộ file mẫu trong `templates_cad/raw_samples/`, trích xuất cấu trúc khung biểu mẫu (`Bìa`, `PTT`, `PNC`, `PLR`), block ký hiệu gá đặt và chốt schema `qtcn_plan/1.0` trước khi sang Chặng 2."*
