# vbook-skin

Kho lưu trữ bộ giao diện (skin) cá nhân cho ứng dụng **vBook**, do **kychitoge** duy trì.

- **Repository**: `https://github.com/kychitoge/vbook-skin`
- **Catalog URL**: `https://raw.githubusercontent.com/kychitoge/vbook-skin/main/catalog.json`
- **Tác giả mặc định**: `kychitoge` (tự động áp dụng khi `skin.json` không khai báo trường `author`)

> **Lưu ý bản quyền**: Repository này phục vụ mục đích cá nhân và không kèm tệp `LICENSE` ở cấp gốc. Các tệp tài liệu kỹ thuật trong `docs/` thuộc upstream vBook; các gói icon đi kèm từng skin tuân thủ giấy phép riêng trong thư mục skin đó (ví dụ: `LICENSE-LUCIDE.txt`).

---

## Cấu trúc repository

Mỗi skin được tổ chức **tự đóng gói trong một thư mục độc lập** dưới `skins/<id>/` để dễ thêm mới, bảo trì hoặc gỡ bỏ khi số lượng skin tăng lên.

```text
vbook-skin/
├── build.py                      # Đóng gói skins/<id>/ -> dist/ và tạo lại catalog.json
├── catalog.json                  # Danh mục skin tại thư mục gốc (URL cố định cho vBook)
├── README.md                     # Tài liệu hướng dẫn của repository
├── skins/                        # Nguồn các skin (mỗi thư mục là một skin độc lập)
│   └── pixel_koi_pond/
│       ├── skin.json             # Khai báo giao diện, màu sắc, thành phần và trình đọc
│       ├── preview_reader_v6.png # Ảnh xem trước trình đọc
│       ├── preview_app_v6.png    # Ảnh xem trước ứng dụng
│       ├── LICENSE-LUCIDE.txt    # Giấy phép của bộ icon đi kèm
│       ├── icons/                # Các icon vector ghi đè (Android Vector Drawable)
│       ├── images/               # Hình ảnh và bộ ảnh (imageSets)
│       ├── generate.py           # Script sinh tài nguyên procedural (loại khỏi .zip)
│       ├── test.py               # Bộ kiểm thử riêng của skin (loại khỏi .zip)
│       └── spec.md               # Đặc tả thiết kế của skin (loại khỏi .zip)
├── dist/                         # Sản phẩm đóng gói sẵn sàng phân phối
│   ├── pixel_koi_pond.zip
│   └── previews/
│       ├── pixel_koi_pond.png
│       └── pixel_koi_pond_app.png
├── tools/
│   └── chrome_render.py          # Tiện ích rasterize SVG dùng chung
└── docs/                         # Tài liệu đặc tả kỹ thuật của vBook
    ├── skin.md
    ├── skin.schema.json
    └── skin-prompt.md
```

---

## Quy trình làm việc

### 1. Thêm skin mới

1. Tạo thư mục `skins/<id>/` (trong đó `<id>` trùng với khóa `id` trong `skin.json`, chỉ gồm chữ cái, chữ số, `_` hoặc `-`).
2. Thêm `skin.json`, ảnh xem trước được tham chiếu bởi `preview` (và `appPreview` nếu có nhóm `app`), cùng tài nguyên trong `images/` hoặc `icons/`.
3. (Tùy chọn) Đặt script sinh tài nguyên tại `skins/<id>/generate.py`, kiểm thử tại `skins/<id>/test.py` và đặc tả tại `skins/<id>/spec.md`.

### 2. Đóng gói và tạo `catalog.json`

Chạy từ thư mục gốc repository:

```powershell
python build.py
```

Script thực hiện các bước sau:
- Đóng gói từng thư mục hợp lệ trong `skins/` thành `dist/<id>.zip` với thứ tự tệp và dấu thời gian cố định để bảo đảm tính tất định trên Git.
- Loại bỏ các tệp chỉ dùng khi phát triển (`generate.py`, `test.py`, `spec.md`, `*.py`, `__pycache__`) khỏi gói `.zip`.
- Sao chép ảnh xem trước vào `dist/previews/`.
- Ghi lại `catalog.json` với URL trỏ về `https://raw.githubusercontent.com/kychitoge/vbook-skin/main/dist/`.

### 3. Chạy kiểm thử

Chạy kiểm thử của một skin cụ thể:

```powershell
python -m unittest skins/pixel_koi_pond/test.py -v
```

### 4. Cài đặt thử trực tiếp lên thiết bị (Developer Mode)

1. Bật **Cài đặt → Web service → Developer mode** trong vBook để lấy địa chỉ máy chủ cục bộ (ví dụ: `http://<ip>:8080`).
2. Gửi gói `.zip` đã đóng gói:

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://<ip>:8080/skin/install?apply=both" `
  -InFile "dist/pixel_koi_pond.zip" `
  -ContentType "application/octet-stream"
```

> **Mẹo cập nhật**: vBook lưu cache hình ảnh theo đường dẫn tệp và lưu cache icon theo số `version`. Hãy đổi tên ảnh khi thay đổi nội dung hình ảnh, và tăng `version` trong `skin.json` khi chỉnh sửa icon hoặc phông chữ.
