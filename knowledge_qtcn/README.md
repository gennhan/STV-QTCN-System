# Thư viện Tri thức Công nghệ (`knowledge_qtcn/`)

Chứa tri thức công nghệ đã tách biệt khỏi hình thức CAD để AI lập phương án công nghệ chính xác và `capp_engine/` tính toán xác định.

## Cấu trúc
- `part_families/` — Quy trình điển hình theo **6 họ chi tiết (Group Technology)** rút từ `templates_cad/raw_samples/`:
  1. `01_shaft_bushing_turning.yaml` — Trục / Bạc / Chi tiết tròn xoay (Tiện, Phay rãnh, Mài)
  2. `02_plate_base_milling.yaml` — Tấm / Đế / Mặt bích (Phay CNC, Khoan-Taro, Cắt dây)
  3. `03_frame_welded_housing.yaml` — Khung / Hộp / Kết cấu hàn (Cắt phôi → Hàn → Ủ → Gia công cơ)
  4. `04_sheet_metal.yaml` — Tấm chấn (Cắt Laser → Chấn CNC → Tán ốc → Sơn/Mạ)
  5. `05_polymer_elastomer.yaml` — Nhựa POM / Cao su / Phi kim
  6. `06_mechanical_assembly.yaml` — Quy trình công nghệ lắp ráp cụm (`BL`)
- `machine_catalog/` — Danh mục máy móc, thiết bị, dao cụ và cấp chính xác đạt được tại xưởng thực tế.
- `cutting_data/` — Bảng tra chế độ cắt (`Vc, f, ap`), lượng dư gia công theo vật liệu (Thép C45, Inox 304, Nhôm 6061, Nhựa POM...) và phôi chuẩn.
