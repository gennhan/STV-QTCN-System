# `bridge_inventor/` — Cầu nối Read-Only từ Inventor sang QTCN (Chặng 2)

Module này chạy qua `conda run -n cad_py --no-capture-output python` ở chế độ **chỉ đọc (Read-Only)** trên tài liệu `.idw` đang mở trong Autodesk Inventor 2021+.

## Đầu ra cần xuất (Dual-Channel Extraction)
1. `hierarchy_manifest.json` — Cây phân cấp `Cụm tổng → Cụm con → Chi tiết`, tự phân loại `BL / BK / BVCT / TC / PCB`.
2. `parts/<ky_hieu>/dossier.json` — Vật liệu, khối lượng, bao phôi 3D (`L×W×H`), danh sách kích thước/dung sai/fit/nhám/GD&T/YCKT đọc trực tiếp từ `DrawingDimensions`, `FeatureControlFrames`, `SurfaceTextureSymbols`, `GeneralNotes`.
3. `parts/<ky_hieu>/geometry_1to1.dxf` — Hình chiếu sạch trên Model Space tỷ lệ `1:1` (dùng file `.ini` cấu hình Inventor DXF/DWG Translator).
4. `parts/<ky_hieu>/preview.png` — Ảnh toàn tờ `2400 × 1700` phục vụ AI kiểm chứng trực quan.

## Lưu ý COM Inventor 2021 (đã kiểm chứng)
- Không gọi `doc.Update2(True)` hay duyệt toàn bộ 173 sheet cùng lúc; chỉ kích hoạt từng sheet cần đọc (`sheet.Activate()`).
- Tuyệt đối **không** gọi `curve.ModelGeometry` trên `SectionDrawingView.DrawingCurves` của bản vẽ lắp (gây crash `Inventor.exe`, mã `-2147023170`).
