---
name: qtcn-orchestrator
description: Điều phối quy trình lập Quy trình công nghệ (QTCN / CAPP) tự động theo TCVN/STV từ bản vẽ Inventor (.idw/.iam/.ipt) sang AutoCAD DWG/PDF và Excel định mức. Dùng khi cần trích xuất cây phân cấp cụm/chi tiết từ Inventor, học mẫu QTCN cơ quan, lập phiếu tiến trình (PTT), phiếu nguyên công (PNC kèm sơ đồ gá đặt), và phiếu công nghệ lắp ráp (PLR).
---

# QTCN Orchestrator Skill (STV CAPP Pipeline)

Skill điều phối cấp dự án kết nối **Autodesk Inventor (Read-Only)** → **CAPP Engine (`agy_py`)** → **AutoCAD STV Skills (`.agents/skills/autocad-stv`, `cad_py`)**.

## Nguyên tắc bắt buộc
1. **Không sửa file nguồn Inventor (`.idw`, `.iam`, `.ipt`)** và **không đụng phiên AutoCAD đang làm việc của người dùng**.
2. **Khóa môi trường Anaconda:**
   - Tác vụ `autocad-stv`, `qtcn_frame_builder.py`, DXF (`ezdxf`) & AutoCAD COM: chạy qua `conda run -n qtcn_py --no-capture-output python -X utf8 ...` (Python 3.14, đạt 212/212 pytest của `autocad-stv`).
   - Tác vụ Inventor COM Read-Only (`bridge_inventor/`): chạy qua `conda run -n cad_py --no-capture-output python ...` (hoặc `qtcn_py` sau khi xác nhận `pywin32` với Inventor 2021).
   - Tác vụ tính toán công nghệ (`capp_engine/`), xử lý JSON/Excel/CSV, báo cáo: chạy qua `conda run -n agy_py --no-capture-output python ...`
3. **Trích xuất 2 kênh song song (Dual-Channel):** Luôn xuất đồng thời `dossier.json` + `hierarchy_manifest.json` + `preview.png` (ngữ nghĩa) và `DXF/DWG Model Space 1:1` (hình học sạch) trực tiếp từ Inventor — không đoán công nghệ chỉ từ ảnh DWG phẳng.
4. **Cổng duyệt kỹ sư bắt buộc (Human-in-the-Loop):**
   - **Cổng #1:** Xuất `qtcn_plan.json` + bảng duyệt nhanh (Markdown/Excel) để kỹ sư chốt phôi, thứ tự nguyên công, máy và chuẩn gá **trước khi** sinh DWG hàng loạt.
   - **Cổng #2:** Nghiệm thu `inspect_dwg.py` + `xem_truoc.py` PNG **trước khi** in PDF đóng quyển qua `stvplot_run.py`.
5. **Không để LLM tự nhẩm số liệu chế độ cắt / chuỗi kích thước:** Mọi tính toán lượng dư, `Vc, n, f, ap`, thời gian máy `Tm`, định mức phôi phải chạy bằng `capp_engine/` và gắn nhãn mức bằng chứng (`known` vs `[KN]`).
6. **Chạy lô AutoCAD:** Từ 2 file DWG trở lên luôn gom vào `lo.txt` và chạy qua `.agents/skills/autocad-stv/scripts/chay_lo.py` (1 phiên AutoCAD duy nhất).

## Cơ cấu 3 tầng QTCN bắt buộc cho 1 bộ sản phẩm (theo quy chuẩn cơ quan)
1. **Quy trình Tổng lắp:** Quy trình lắp ráp cho bản vẽ lắp tổng (trang đầu tiên của bộ bản vẽ 3D/2D, đuôi `.00.00.00.00`).
2. **Quy trình sản xuất cụm chi tiết / đơn vị lắp:** Cho các bản vẽ lắp con bên dưới (`Part Number` đuôi `.00`).
3. **Quy trình sản xuất chi tiết:** Cho từng chi tiết tự chế (`Part Number` không có đuôi `.00`).
4. **Quy tắc lọc & thứ tự cây phân cấp (bắt buộc):**
   - **Tự động bỏ qua Mạch điện tử (`PCB`):** Mọi tờ bản vẽ có tên/loại là mạch điện tử (`Mạch ...`, `PCB`, board mạch điện) tự động phân loại `SKIP_PCB` và bỏ qua khi lập QTCN cơ khí (trừ khi người dùng yêu cầu tường minh).
   - **Giữ nguyên thứ tự phân cấp Inventor:** Mọi đợt cuốn chiếu và thư mục đầu ra phải sắp xếp tuần tự đúng theo thứ tự cây phân cấp (`Tổng lắp → Cụm cha → Cụm con → Chi tiết con`) từ đầu đến cuối, tuyệt đối không bỏ sót chi tiết/cụm chi tiết nào và không xáo trộn thứ tự.

### Thứ tự tờ cố định & quy tắc đánh số chuẩn V6 (100% khớp 27/27 quyển `Mau QTCN 1.dwg`, A4 ngang `297 × 210 mm`, ghép khít `pitch_x = 297,0 mm`)
- **Trang Bìa (`BIA` — KHÔNG đánh số tờ & KHÔNG cộng vào `Số tờ`):** Chữ **thẳng đứng** (`To bia QT`, `arial.ttf`, `width_factor=1.0`), không in nghiêng. Cỡ chữ chuẩn V5/V6: `Đơn vị = 4.8 mm`, `Tiêu đề chính = 7.2 mm` (lề an toàn `244 mm`), `Tên đối tượng = 6.5 mm` (`TÊN SẢN PHẨM:` cho Tổng lắp, `TÊN CỤM CHI TIẾT:` cho Cụm, `TÊN CHI TIẾT:` cho Chi tiết), `Ký hiệu = 5.2 mm` (hậu tố thống nhất **`QT`** cho cả 3 tầng), `Số tờ = N` (= số tờ nội dung không tính Bìa), `Năm = 4.5 mm`.
- **Tờ số: 01 — Bản vẽ công nghệ (`BVCN` — bắt buộc ngay sau Trang Bìa):** Khung `Khung QT chung` + `Khung ten QT`, tiêu đề 2 dòng `BẢN VẼ CÔNG NGHỆ / (HOẶC BẢN VẼ TỔNG LẮP, BẢN VẼ SỬA CHỮA)`, hình chiếu 2D tỷ lệ lớn toàn khổ (`compose_bvcn_for_plan`) kèm kích thước/đường tâm/dung sai, ghi chú YCKT chung phía dưới (`1. Làm cùn các cạnh sắc; 2. Dung sai các kích thước còn lại cấp 12 theo TCVN 2263-1:2007-mK.`) và bảng kê rút gọn (`VT | Tên gọi | Ký hiệu | S.lg`) ở góc phải cho cụm/tổng lắp.
- **Tờ số: 02 — Quy định chung (`QDC`):** Có dải tiêu đề `QUY ĐỊNH CHUNG VỀ KỸ THUẬT VÀ AN TOÀN` (`3.2 mm`); nội dung MTEXT `3.3 mm`; Điều 1 ghi rõ tên chi tiết/cụm; Điều 6 an toàn chuẩn chính tả `"cầu dao tổng"`.
- **Tờ số: 03 — Sơ đồ quá trình công nghệ (`SDQT`):** Bắt buộc ở mọi quy trình; lưu đồ zic-zắc khớp 100% thứ tự bảng PTT trang kế tiếp; ô quy trình lớn (`64 × 24 mm` khi ≤ 6 NC) với chữ `3.2 mm`.
- **Tờ số: 04..k — Tiến trình công nghệ (`PTT`):** Chữ bảng `3.0 mm` (tiêu đề `2.8–3.0 mm`), tên nguyên công ngắn gọn (`Tiện tinh`, `Phay tinh`...), cột `Định mức` chỉ ghi số (không ghi `giờ/sp`).
- **Tờ số: k+1..N — Phiếu nguyên công (`PNC` / `PLR`):** Tờ cuối luôn có `Tờ số: N == Số tờ: N`; dải thông số dùng thống nhất đơn vị `giờ/sp` và để trống `TL hỏng:` như mẫu gốc; `NỘI DUNG CÔNG VIỆC` kết thúc bằng dấu `;` cho các bước trung gian và dấu `.` cho bước cuối.
  - **Sơ đồ 2D trên PNC/PLR:** Bắt buộc cho nguyên công **Gia công / Hàn / Lắp ráp / Kiểm tra sản phẩm**; để trống vùng hình cho `Chuẩn bị phôi`, `Nguội/Bavia`, `Sơn/Anot`, `Bảo quản, nhập kho / lưu cất` theo đúng mẫu gốc.
  - **Tỷ lệ hình vẽ lớn đầy vùng `HÌNH VẼ`:** Tự động thu gọn khoảng trắng thừa giữa các hình chiếu trực giao (`_compact_orthographic_views`) và tính động vùng `sketch_zone` / `steps_zone` (`compute_pnc_zones`), luôn giữ khoảng hở phía dưới dòng `HÌNH VẼ`.
  - **Đường gióng kích thước đặt sát vào điểm gióng (V5 — học từ `Mau QTCN 1.dwg`):**
    - `DIMEXO = 0.0` (đường gióng bắt đầu ngay tại điểm gióng, khe hở = `0`).
    - Điểm đặt `p1, p2` của mọi kích thước bao và kích thước bậc trong `sketch_composer/composer.py` bắt buộc **bắt dính vào đỉnh/tiếp điểm thật của đường bao hình chiếu** (`_view_contour_points` + `_snap_edge_pt`), tuyệt đối không đặt vào góc ảo của bounding-box (tránh hở ở góc bo `R` hoặc mặt bậc lõm).
    - **Cảnh báo kỹ thuật `ezdxf`:** Không lưu sẵn `TCVN` dimstyle trong `STV_QTCN_Base.dxf` vì `ezdxf` ghi `dimrnd = 0.0` khi lưu DXF khiến `BaseDimensionRenderer` gọi `xround(val, 0.0)` làm tròn mọi số thập phân về `.0`. Để `STV_QTCN_Base.dxf` chỉ chứa `TextStyle` (`To bia QT`, `TCVN`), còn `tcvn_setup.setup_dxf` tự khởi tạo dimstyle `TCVN` sạch trong bộ nhớ (`dimexo = 0.0`, không có `dimrnd`).
  - **Cỡ chữ toàn bộ khung & bảng (V5 — bám sát `Mau QTCN 1.dwg`):** Header (`3.6 / 3.2 / 3.0 / 2.8 mm`), Footer (`2.6–2.7 mm`, cột `Ngày = 2.4 mm`), `HÌNH VẼ = 3.0 mm`, `NỘI DUNG CÔNG VIỆC = 2.75 mm`, `YCKT = 2.8 mm`, `YCAT = 2.6 mm`, bảng `Nguyên, vật liệu / Thiết bị` (`2.4 / 2.2 / 1.95 mm`), kết hợp `_fit_wf` hệ số độ rộng thực chữ Arial (`0.77` cho chữ hoa/mã hiệu, `0.70` cho chữ thường) chống tràn ô.
  - **Đường tâm TCVN đầy đủ (`Duong tam`):** Tự động sinh dấu tâm chữ thập cho lỗ/trụ đồng tâm (loại trừ góc bo R2), đường tâm rãnh ô van và đường tâm trục đối xứng chiếu sang hình chiếu cạnh/đứng/bằng.
  - **Kích thước & dung sai cân đối (4–5 KT/hình):** Kích thước bao 1:1 kèm `Ø` cho bề mặt trụ, 1 kích thước lỗ chính (`diameter_dimension`) và 1 kích thước bậc nổi bật theo 2 tầng song song TCVN; tự động ghép dung sai trục/lỗ (`HoleTolerance`, `ShaftTolerance`, `Upper`/`Lower`) từ Inventor nếu có.
  - **Tên Đơn vị / Bộ phận chủ động qua `Name.txt` (`scripts/agency_profile.py`):** Tự động đọc `project_dir/Name.txt` → `ROOT/Name.txt` (mặc định dự án, sửa trực tiếp bằng Notepad UTF-8) → `config/agency.local.json` → khung tên Inventor (`annotations.title_block_org`, hỗ trợ chế độ `inventor_first`) → mặc định `khung_qtcn.json`. Không dùng popup hộp thoại gây treo batch.
  - **Khung tên ký duyệt:** Lấy danh sách người ký (đúng tên `C.N.N.V`) **và cột `Ngày`** (VD `12/2026`) trực tiếp từ khung tên `KTM` của bản vẽ Inventor nguồn.
  - **Vật liệu phi kim (nhựa POM, đệm cao su, Mica) & Đồng:** Loại bỏ công đoạn sơn theo quy chuẩn xưởng; vật liệu chuẩn cơ quan: Nhôm `Hợp kim nhôm 6061 TCVN 5910:1995`, Đồng `Hợp kim đồng LCuZn20 TCVN 1659-75`.
  - **File lô `lo.txt`:** Luôn ghi bằng Python `encoding="utf-8"` không BOM (tránh PowerShell 5.1 làm lỗi ký tự `Đ` hoặc chèn UTF-8 BOM).

## Bài học triển khai & kiểm thử (Chặng 4)
- Bộ kiểm thử offline đầy đủ: `tests/test_qtcn_6gaps.py` + `tests/test_qtcn_stage4.py` (chạy trên `qtcn_py`).
- Nhân rộng toàn bộ dự án theo cấu trúc 3 tầng: sinh bản đồ cuốn chiếu qua `scripts/build_project_3tier_map.py` → trích xuất & chạy từng cụm qua `scripts/run_cluster_qtcn.py` → luôn qua **Cổng duyệt #1** (chốt vật liệu/phôi/công đoạn) trước khi chạy lô AutoCAD 2027.

## Luồng 5 giai đoạn
1. **GĐ 1 — Ingest (`bridge_inventor/`):** Đọc `.idw` đang mở → phân loại `BL / BK / BVCT / TC / PCB` → xuất cây phân cấp vào `workspace/<Ma_SP>/01_from_inventor/`.
2. **GĐ 2 — Process Planning (`knowledge_qtcn/`):** Phân họ chi tiết (GT 6 họ) + đối chiếu QTCN mẫu cơ quan + danh mục máy xưởng → sinh `02_qtcn_plan/qtcn_plan.json` → **Cổng duyệt #1**.
3. **GĐ 3 — CAPP Engine (`capp_engine/`):** Tính phôi, lượng dư, kích thước trung gian, chế độ cắt, thời gian gia công, phân trang bảng tự động.
4. **GĐ 4 — CAD Compile (`sketch_composer/` + `autocad-stv`):** Tạo sơ đồ nguyên công (tô đỏ nét gia công + block định vị/lực kẹp `W` + đúng KT nguyên công) → sinh spec `stv.dwg/1.0` → `validate_spec.py` → `chay_lo.py` → `03_dwg_qtcn/`.
5. **GĐ 5 — QA & Release:** `inspect_dwg.py` + `xem_truoc.py` → **Cổng duyệt #2** → `stvplot_run.py` + Excel định mức + SHA-256 manifest → `04_pdf_release/`.

## Tài liệu tham chiếu trong dự án
- `HANDOFF_QTCN_START.md` — Hồ sơ chuyển tiếp đầy đủ & ngữ cảnh Pilot cụm `02.02.01`.
- `docs/ROADMAP.md` — Lộ trình 4 chặng cuốn chiếu.
- `.agents/skills/autocad-stv/SKILL.md` — Quy chuẩn thao tác AutoCAD & spec `stv.dwg/1.0`.
- `.agents/skills/autocad-stv/standards/SKILL.md` — Tra cứu STV Mechanical Standard (TCVN/ISO).
