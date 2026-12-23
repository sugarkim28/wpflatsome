# Mẫu Word cho công cụ Soạn hồ sơ online

| Tệp | Việc |
|---|---|
| `mau-goc/*.docx` | Mẫu gốc tải từ dangkykinhdoanh.gov.vn (số trong tên = số mẫu; `hkd1` = Mẫu 1 hộ kinh doanh) |
| `gan_truong.py` | Gắn trường vào mẫu gốc → `wp-content/themes/flatsome-dichvu/assets/ho-so/mau-*.docx` |
| `van_ban.py` | Sinh điều lệ, ủy quyền, quyết định, biên bản (nội dung nằm ngay trong tệp) |

```bash
pip install lxml python-docx
python3 gan_truong.py && python3 van_ban.py
```

Khi có mẫu mới: thay tệp trong `mau-goc`, chạy lại. Nhãn nào không còn khớp script dừng và báo tên nhãn. Một số bảng dùng số thứ tự đoạn (`t.row(43, …)`, `t.wrap(28, 34, …)`), nên **luôn mở file tạo ra để kiểm tra** sau khi thay mẫu. Sau đó tăng `SGD_VERSION` để trình duyệt tải mẫu mới, và sửa số thông tư hiện trong `assets/js/soan-ho-so.js` nếu đổi.

## Cú pháp trường (xử lý trong `assets/js/docx-fill.js`)

| Trường | Nghĩa |
|---|---|
| `{{a.b}}` | Giá trị; trống → dòng chấm |
| `{{a~}}` | Trống → dấu chấm ngắn |
| `{{a?}}` | Trống → để trống |
| `{{x:a}}` | Ô đánh dấu ☒ / ☐ (`x:1`, `x:0` cố định) |
| `{{#ds}}` | Đặt trong 1 hàng bảng: lặp hàng theo danh sách, dùng `{{.a}}` cho từng mục |
| `{{if a}}`, `{{if !a}}`, `{{each ds}}` … `{{end}}` | Mỗi lệnh nằm riêng 1 đoạn |

`nganh-nghe.json` là danh mục ngành cấp 4 theo Quyết định 36/2025/QĐ-TTg, dạng `[["0111","Trồng lúa"], …]`.
