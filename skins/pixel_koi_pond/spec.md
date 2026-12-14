# Pixel Koi Pond (`pixel_koi_pond`)

- **Phiên bản hiện tại**: `9`
- **Tác giả**: `kychitoge`
- **Phạm vi**: `app`, `reader`
- **Base hỗ trợ**: `Flat` (mặc định), `Material3`, `LiquidGlass`
- **Yêu cầu ứng dụng**: `schema: 1`, `minApp: 3`

## 1. Mục tiêu thiết kế

Xây dựng bộ giao diện hồ cá Koi tối giản lấy cảm hứng từ [pursurer/ascii-koi](https://github.com/pursurer/ascii-koi), kết hợp mỹ thuật procedural sắc nét (`1080×2400`) với khả năng đọc rõ ràng trên cả chế độ sáng và tối.

## 2. Đặc điểm chính

- **Tài nguyên procedural**: sinh bởi `generate.py` từ SVG qua Chrome/Edge headless, gồm 6 chú cá Koi (Kohaku, Showa, Yamabuki, Sanke, Tancho, Shiro Utsuri), độ sâu mặt nước theo vùng tỏa tròn, đá cuội, lá súng và hoa súng.
- **Đôi cá Koi chào mừng**: thay thế hình minh họa ở thẻ `media.greeting` bằng hai chú cá Koi lớn bơi đối xứng.
- **Chuyển động theo tiến độ đọc**: dùng cơ chế `imageSets` và layer `set` chính thức của vBook với 8 khung bơi sáng và 8 khung bơi tối, đổi hình theo biểu thức `chapterSeed + floor(page.index / 2)`.
- **Trình đọc không viền**: loại bỏ khung viền quanh vùng nội dung và bỏ các nhãn trạng thái dư thừa; chỉ giữ tên sách, tên chương, cá Koi theo trang, thanh tiến độ và số trang.
- **Font chữ thống nhất**: sử dụng `sans` cho toàn bộ vai trò chữ trong `app.type` và các lớp văn bản ở `reader`.
- **Hệ icon nhất quán**: dùng `iconStyle: "material"` kết hợp 15 icon vector riêng cho thanh điều hướng dưới và biểu tượng chuỗi đọc liên tiếp (`local_fire_department.xml`).
- **Tương phản WCAG AA**: khai báo đầy đủ hai palette `dark: false` và `dark: true` để tránh `timeline` ban đêm ghi đè chế độ sáng. Mọi cặp chữ/nền chính đạt tỷ lệ tương phản từ `4.5:1` trở lên.
- **Tính nhất quán đa base**: đặt `bar.bottom.variant` là `floating` với bo góc `28dp` để đồng bộ với `Material3` và `LiquidGlass`; loại bỏ đường viền không cần thiết ở `bar.top`, `bar.rail`, `surface.inset` và `media.cover`.

## 3. Kiểm thử và đóng gói

Chạy kiểm thử riêng của skin:

```powershell
python -m unittest skins/pixel_koi_pond/test.py -v
```

Tạo lại tài nguyên hình ảnh (nếu chỉnh sửa `generate.py`):

```powershell
python skins/pixel_koi_pond/generate.py
```

Đóng gói toàn bộ repository:

```powershell
python build.py
```

Các tệp chỉ dùng khi phát triển (`generate.py`, `test.py`, `spec.md`) được `build.py` tự động loại khỏi gói phân phối `dist/pixel_koi_pond.zip`.
