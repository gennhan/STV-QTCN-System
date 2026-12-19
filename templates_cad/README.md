# Thư mục Template CAD QTCN (`templates_cad/`)

## 1. Bạn đặt file CAD QTCN mẫu ở đâu?
Hãy copy toàn bộ file CAD (`.dwg` / `.dxf`) và file tài liệu mẫu (`.pdf` / `.xlsx` / `.docx` nếu có) chứa **Quy trình công nghệ chuẩn của cơ quan** vào thư mục:

```text
templates_cad/raw_samples/
```

**Gợi ý bộ mẫu tối thiểu nên có để AI học chuẩn nhất (Chặng 1):**
1. **Mẫu khung biểu mẫu QTCN:** Trang bìa, Phiếu tiến trình công nghệ (`PTT`), Phiếu nguyên công (`PNC`), Phiếu công nghệ lắp ráp (`PLR`).
2. **Mẫu QTCN gia công hoàn chỉnh (1–3 chi tiết điển hình):**
   - 01 chi tiết tròn xoay (Trục / Bạc — tiện, phay, mài...).
   - 01 chi tiết dạng tấm / đế / khung (phay CNC, khoan-taro, cắt dây/laser...).
3. **Mẫu QTCN lắp ráp (1 cụm hoàn chỉnh):** Nếu cơ quan có biểu mẫu riêng cho lắp ráp cụm cơ khí.
4. **Mẫu ký hiệu đồ gá / định vị (nếu có sẵn block trong DWG):** Chốt tỳ, khối V, mũi tâm, mâm cặp, lực kẹp `W`, hướng chạy dao `S`.

## 2. Cấu trúc các thư mục con
- `raw_samples/` — **Chỉ đọc (Read-Only):** File mẫu gốc của cơ quan, không bao giờ bị script sửa đè.
- `blocks_fixture/` — Thư viện Block ký hiệu định vị, kẹp chặt chuẩn TCVN rút trích/chuẩn hóa cho `sketch_composer/`.
- `dwt_generated/` — Template `.dwt` và định nghĩa khung JSON (`khung_qtcn.json`) sinh ra sau khi chạy `dwg_profile.py` ở Chặng 1.
