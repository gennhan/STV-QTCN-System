# Lộ trình 4 Chặng — Hệ thống Lập QTCN Tự động (`STV-QTCN-System`)

## Chặng 1 — Nạp & Chuẩn hóa Mẫu QTCN Cơ quan (`templates_cad/` + `knowledge_qtcn/`)
- **Đầu vào:** File `.dwg` QTCN mẫu do người dùng đặt trong `templates_cad/raw_samples/`.
- **Công việc:**
  1. Kiểm tra môi trường `cad_py` và `agy_py`, chạy `kiem_moi_truong.py` của `autocad-stv`, cấu hình `config/env.local.json` và `.agents/skills/autocad-stv/config/site.local.json`.
  2. Chạy `dwg_profile.py` (và `tcvn_audit.py` nếu cần chuyển TCVN3 → Unicode) trên từng file trong `templates_cad/raw_samples/`.
  3. Trích xuất cấu trúc khung biểu mẫu (`Bìa`, `PTT`, `PNC`, `PLR`), tọa độ từng cột/ô bảng, vùng vẽ sơ đồ nguyên công, và thư viện Block ký hiệu đồ gá (`blocks_fixture/`).
  4. Chốt schema **`qtcn_plan/1.0`** và chuẩn hóa 6 họ chi tiết mẫu trong `knowledge_qtcn/part_families/`.
- **Tiêu chí xong Chặng 1:** Sinh được 1 tờ `PTT` và 1 tờ `PNC` trống/mẫu đúng 100% khung cơ quan qua `draw_spec.py` + `inspect_dwg.py = pass`.

## Chặng 2 — Cầu nối Inventor → Cây Phân cấp & Dữ liệu 2 Kênh (`bridge_inventor/`)
- **Đầu vào:** File `.idw` đang mở trong Inventor (Pilot chuẩn: **Cụm `02.02.01 - Cụm cố đinh máy tính`**, Sheet `#55 BK` + `#56 BL` + các tờ `BVCT` con).
- **Công việc:**
  1. Viết `bridge_inventor/extract_hierarchy.py` (Read-Only, chạy `cad_py`): đọc `ActiveDocument` `.idw`, xây `hierarchy_manifest.json` phân loại `BL / BK / BVCT / TC / PCB`.
  2. Trích `dossier.json` cho từng chi tiết tự chế (vật liệu, khối lượng, BBox 3D phôi bao, danh sách kích thước/dung sai/fit/nhám/GD&T/YCKT) + chụp `preview.png`.
  3. Cấu hình `.ini` cho Inventor DWG/DXF Translator xuất **Model Space tỷ lệ 1:1** sạch cho từng tờ, xếp đúng vào cây thư mục `workspace/<Ma_SP>/01_from_inventor/`.
- **Tiêu chí xong Chặng 2:** Toàn bộ cụm Pilot `02.02.01` xuất sạch cây phân cấp, `dossier.json` đủ số liệu, mở DXF trong AutoCAD đúng tỷ lệ `1:1`, không mất chữ/nét.

## Chặng 3 — Lập Phương án, Tính toán CAPP & Sơ đồ Nguyên công (`capp_engine/` + `sketch_composer/`)
- **Công việc:**
  1. Xây luồng AI lập `02_qtcn_plan/qtcn_plan.json` + xuất bảng duyệt nhanh Excel/Markdown cho **Cổng duyệt #1**.
  2. Xây `capp_engine/` (`agy_py`): tính kích thước phôi, lượng dư, kích thước trung gian, chế độ cắt (`Vc, n, f, ap`), thời gian máy `Tm`, tự động phân trang bảng (`PTT`/`PNC`/`PLR`).
  3. Xây `sketch_composer/` (`cad_py` + `ezdxf`): lấy nét từ `DXF 1:1`, chuyển nét nền mảnh, tô đỏ nét đậm (`0,7 mm`) đúng bề mặt gia công nguyên công `i`, chèn Block định vị + lực kẹp `W` + kích thước nguyên công.
  4. Biên dịch sang `stv.dwg/1.0`, chạy lô bằng `chay_lo.py` cho **3 chi tiết đại diện (`Trục chính`, `Đế nhôm`, `Bạc POM`) + `QTCN Lắp` cụm `02.02.01`**.
- **Tiêu chí xong Chặng 3:** Nghiệm thu `inspect_dwg.py` + ảnh PNG (`Cổng duyệt #2`) + xuất PDF đóng quyển (`stvplot_run.py`) + Excel định mức khớp 100%.

## Chặng 4 — Đóng gói, Kiểm thử & Nhân rộng Toàn bộ Dự án
- **Công việc:**
  1. Nạp bài học từ Pilot `02.02.01` vào `.agents/skills/qtcn-orchestrator/SKILL.md` và `knowledge_qtcn/`.
  2. Bổ sung unit test offline cho `capp_engine/` và `sketch_composer/`.
  3. Chạy cuốn chiếu theo từng cụm cho toàn bộ bộ hồ sơ (ví dụ 173 tờ của `19.TB-MP-HLCTĐK`).
