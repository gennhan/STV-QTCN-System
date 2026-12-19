# Đặc tả Schema `qtcn_plan/1.0` — Nguồn chân lý duy nhất cho QTCN

> **File JSON Schema chính thức:** [qtcn_plan.schema.json](file:///d:/Antigravity/CAD-CAM-CAE/STV-QTCN-System/config/qtcn_plan.schema.json)
> **Cơ sở thiết kế:** Rút trích từ cấu trúc hồ sơ QTCN thực tế của cơ quan ([khung_qtcn.json](file:///d:/Antigravity/CAD-CAM-CAE/STV-QTCN-System/templates_cad/dwt_generated/khung_qtcn.json), học từ `Mau QTCN 1.dwg`) kết hợp quy trình CAPP 5 giai đoạn của `STV-QTCN-System`.

---

## 1. Vai trò trong kiến trúc hệ thống

`qtcn_plan.json` (tuân thủ `qtcn_plan/1.0`) là **Single Source of Truth (SSOT)** ngăn lệch số liệu giữa 3 đầu ra:
1. **Hồ sơ CAD QTCN (`03_dwg_qtcn/*.dwg`)**: Biên dịch bởi `qtcn_frame_builder.py` + `sketch_composer/` → `stv.dwg/1.0` → `autocad-stv` (`chay_lo.py`).
2. **Bản phát hành PDF đóng quyển (`04_pdf_release/*.pdf`)**: Xuất bởi `stvplot_run.py` (STVPlot V2.5) từ bộ DWG đã nghiệm thu ở **Cổng duyệt #2**.
3. **Bảng tính Excel định mức (`04_pdf_release/*_dinh_muc.xlsx`)**: Xuất bởi `capp_engine/` (định mức phôi, dao cụ, thời gian gia công, tổng hợp theo cụm/chi tiết).

---

## 2. Cấu trúc 6 khối dữ liệu chính

| Khối | Bắt buộc | Nguồn sinh dữ liệu | Mục đích |
|---|---|---|---|
| `schema` / `document_type` | Có | `qtcn-orchestrator` | Phân biệt `manufacture_part`, `manufacture_subassembly`, `assembly` (`PLR`) |
| `approval_gate_1` | Khuyến nghị | Cổng duyệt #1 | Ghi trạng thái `draft` → `approved` trước khi sinh DWG |
| `metadata` | Có | `env.local.json` + `khung_qtcn.json` | Đơn vị (`Trung tâm Công nghệ`), Bộ phận (`PCN`), ký hiệu QTCN, người ký duyệt, nguồn `dossier.json` & `DXF 1:1` |
| `part_info` | Có | `bridge_inventor/` + `capp_engine/` | Tên, ký hiệu, họ chi tiết (`part_family`), vật liệu + tiêu chuẩn, khối lượng, BBox 3D, **phôi (`stock`)**, danh sách bề mặt/kích thước quan trọng (`critical_features`) |
| `operations[]` | Có | AI đề xuất + `capp_engine/` tính | Danh sách nguyên công theo thứ tự: máy móc, bậc thợ (`5/7`), kiểm tra (`CN 100%`, `KCS 100%`), thời gian định mức (`time_norm`), chuẩn gá đặt (`setup_datum` + block từ `fixture_blocks.json`), sơ đồ (`sketch`), các bước + chế độ cắt (`steps[].cutting_params`), YCKT/AT, bảng `materials_list` & `equipment_list` |
| `totals` | Tự động | `capp_engine/` | Tổng số tờ (tự tính sau khi phân trang `BIA + QDC + PTT + PNC/PLR`), tổng giờ công/sp, khối lượng phôi/tinh |

---

## 3. Quy tắc đánh số tờ & tự động ngắt trang (Multi-page Pagination)

Khớp 100% quy ước của `Mau QTCN 1.dwg` (khổ A4 ngang `297 × 210 mm`):
- **Tờ 01:** `BIA` (Trang bìa, nếu `metadata.include_cover = true`).
- **Tờ 02:** `QDC` (Quy định chung về kỹ thuật và an toàn, nếu `metadata.include_general_rules = true`).
- **Tờ 03..k:** `PTT` (Phiếu Tiến trình Công nghệ) — tối đa **23 dòng/tờ**; vượt 23 nguyên công tự tách sang tờ tiếp theo giữ nguyên tiêu đề 8 cột.
- **Tờ k+1..N:** Mỗi nguyên công có `form_type ∈ {PNC, PLR}` sinh 1 tờ (hoặc tự động tách sang tờ nối tiếp nếu `materials_list` > 8 dòng hoặc `equipment_list` > 8 dòng hoặc `steps` tràn `steps_zone`).
- Mọi trường `Tờ số` trong cột 3 của `PTT` và ô `Tờ số / Số tờ` ở Header mọi tờ đều do `capp_engine/` tự đồng bộ 100% từ `operations[]`.

---

## 4. Quy tắc bằng chứng (`evidence_level`)

- `known`: Trích trực tiếp từ Inventor (`dossier.json`), bản vẽ thiết kế, hoặc bảng tra chuẩn cơ quan (`Mau QTCN 1.dwg`).
- `scaled`: Đo từ hình học `DXF 1:1`.
- `inferred` (`[KN]`): Giá trị kinh nghiệm tính bởi `capp_engine/` (lượng dư phôi, `Vc/n/f/ap`, định mức thời gian `Tm`) — bắt buộc hiển thị nổi bật tại **Cổng duyệt #1** để kỹ sư xác nhận.
