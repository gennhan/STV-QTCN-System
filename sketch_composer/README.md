# `sketch_composer/` — Bộ Tạo Sơ đồ Nguyên công (Chặng 3)

Chạy trên `conda run -n cad_py --no-capture-output python` sử dụng `ezdxf` + `.agents/skills/autocad-stv`.

## Nguyên lý hoạt động
1. Nạp hình chiếu sạch `geometry_1to1.dxf` của chi tiết (đã xuất từ `bridge_inventor/`).
2. Căn giữa và scale tự động cho vừa ô **Sơ đồ nguyên công** trong khung `PNC` của cơ quan.
3. Chuyển toàn bộ biên dạng chi tiết sang nét mảnh nền; **tô đậm màu đỏ (`Net gia cong`, dày `0,7 mm`)** đúng các cạnh/lỗ gia công ở nguyên công `i`.
4. Vẽ đường bao lượng dư phôi cho nguyên công thô.
5. Chèn Block ký hiệu đồ gá chuẩn TCVN từ `templates_cad/blocks_fixture/` (chốt tỳ, khối V, mũi tâm, mâm cặp, lực kẹp `W`, hướng chạy dao `S`, chiều quay `n`).
6. Chỉ giữ lại các **kích thước nguyên công + dung sai trung gian** đạt được tại nguyên công đó.
