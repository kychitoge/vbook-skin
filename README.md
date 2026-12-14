# vbook-skin

Kho skin cá nhân cho **vBook** của **kychitoge**.

- Repository: `https://github.com/kychitoge/vbook-skin`
- Author mặc định (khi `skin.json` không ghi `author`): `kychitoge`
- Catalog URL: `https://raw.githubusercontent.com/kychitoge/vbook-skin/main/catalog.json`

> Repository này dùng cho mục đích cá nhân, **không kèm `LICENSE`**.  
> Thư mục `docs/` và `docs/samples/` là tài liệu kỹ thuật và các skin mẫu tham khảo từ upstream vBook (các bản mẫu này vẫn giữ nguyên `author: "vBook"`).

## Cấu trúc thư mục

```text
vbook-skin/
├── src/                    # Nguồn các skin của bạn (mỗi skin nằm ở src/<id>/)
│   └── <id>/
│       ├── skin.json       # Bắt buộc ("id" phải trùng tên thư mục)
│       ├── preview.jpg     # Bắt buộc (ảnh xem trước trang đọc)
│       ├── preview_app.jpg # Bắt buộc nếu skin có nhóm "app"
│       └── images/         # Tài nguyên ảnh / icons
├── previews/               # Ảnh preview sinh tự động khi chạy build.py
├── docs/                   # Đặc tả & tài liệu tham khảo
│   ├── skin.md             # Đặc tả đầy đủ skin.json (reader + app)
│   ├── skin.schema.json    # JSON Schema để validate skin.json
│   ├── skin-prompt.md      # Prompt mẫu để dùng với AI
│   └── samples/            # 15 skin mẫu tham khảo (giữ nguyên gốc)
├── tools/                  # Script tham khảo sinh SVG -> PNG/JPG
├── build.py                # Đóng gói src/<id>/ -> <id>.zip, previews/, catalog.json
└── catalog.json            # Danh sách skin cho vBook đọc qua raw GitHub
```

## Tạo skin mới

1. Tạo thư mục `src/<id>/` (có thể copy khung từ một mẫu trong `docs/samples/`).
2. Chỉnh `skin.json`:
   - Đặt `id` trùng tên thư mục `<id>`.
   - Đặt `author`: `"kychitoge"` (hoặc bỏ trống để `build.py` tự điền `kychitoge`).
   - Nếu skin dùng cho **cả app và trang đọc**, cần có cả `preview` và `appPreview`.
3. Chạy đóng gói:

```powershell
python build.py
```

Script sẽ tự động:
- Đóng gói từng thư mục trong `src/` thành `<id>.zip` (nội dung determinstic theo ngày cố định để tránh diff rác trên Git).
- Copy ảnh preview vào `previews/<id>.<ext>` (và `previews/<id>_app.<ext>` nếu có).
- Ghi lại `catalog.json` trỏ về `https://raw.githubusercontent.com/kychitoge/vbook-skin/main/`.

## Thử skin trên máy

1. Chép `<id>.zip` sang điện thoại.
2. Trong vBook, mở **Cài đặt đọc → Skin**, chọn nút tải lên và nhập file `.zip`.
3. Sửa và nhập lại cùng `id` sẽ ghi đè bản cũ.

## Lưu ý về công cụ `tools/`

- `tools/chrome_render.py` tự tìm Chrome/Edge trên Windows, macOS, Linux (hoặc đọc biến môi trường `CHROME`). Yêu cầu cài `ImageMagick` (`magick`) nếu chạy render SVG.
- `tools/gen_assets*.py` là script tham khảo gốc để vẽ SVG bằng Python. Một số file cũ có thể tham chiếu font macOS (ví dụ `gen_assets2.py`).
