# `capp_engine/` — Bộ Tính toán Công nghệ Xác định (Chặng 3)

Chạy trên môi trường `conda run -n agy_py --no-capture-output python`. Tuyệt đối không để LLM tự nhẩm các phép tính kỹ thuật.

## Chức năng dự kiến
1. **Chọn phôi & tính lượng dư:** Từ `dossier.json` (`BBox 3D`, vật liệu, cấp chính xác `IT`, nhám `Ra`) và `knowledge_qtcn/cutting_data/` tính kích thước phôi chuẩn và định mức khối lượng (kg).
2. **Tính chuỗi kích thước công nghệ & kích thước trung gian** cho từng nguyên công.
3. **Tính chế độ cắt & thời gian máy:** `n = 1000·Vc / (π·D)`, `Vf = f·z·n`, thời gian cơ bản `Tm`, gắn nhãn `known` hoặc `[KN]`.
4. **Phân trang bảng tự động:** Tự tách `PTT`, `PNC`, `PLR` dài quá 1 tờ sang nhiều tờ `Tờ 1/N ... N/N` theo kích thước ô thực tế của khung cơ quan.
5. **Xuất song song:** Sinh file `stv.dwg/1.0` JSON cho AutoCAD và file Excel `.xlsx` tổng hợp định mức từ cùng 1 nguồn `qtcn_plan.json`.
