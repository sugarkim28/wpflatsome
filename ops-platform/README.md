# HTC Ops: hệ thống quản lý công ty dịch vụ kế toán

Hệ thống tự xây, theo đúng quy trình của công ty. Quy mô thiết kế: **500 khách hàng, 100 nhân viên**, phần mềm kế toán **SmartPro**.

```
ops-platform/
├── web/      Ứng dụng web (Django): đăng nhập, phân quyền, khách hàng, công việc, hợp đồng, phí, công nợ
├── worker/   Bộ xử lý tự động: lịch thuế, đọc và kiểm tra hóa đơn XML, Claude nhận xét, xuất Excel SmartPro
├── data/     (tạo khi chạy) inbox hóa đơn, file xuất, file đính kèm
└── docker-compose.yml   PostgreSQL + web + worker + n8n
```

## Đã có

| Phân hệ | Chức năng |
|---|---|
| **Đăng nhập, phân quyền** | 5 vai trò: Kế toán, Trưởng nhóm, Kinh doanh, Quản lý, Quản trị. Kế toán chỉ thấy khách mình phụ trách. Trưởng nhóm thấy khách của cả nhóm. Nhân viên nghỉ việc (bỏ tick "Đang làm") thì tài khoản bị khóa ngay. |
| **Khách hàng** | Hồ sơ, cấu hình kê khai, phân công kế toán chính, phụ và kiểm soát, giấy ủy quyền, mã SmartPro, tên mục trong kho mật khẩu |
| **Việc của tôi** (trang chủ) | Việc khẩn cấp, việc trễ hạn, việc đến hạn trong 5 ngày, việc chờ khách, việc chờ tôi duyệt, cảnh báo hóa đơn mức cao, hợp đồng sắp hết hạn, việc tôi đã giao cho người khác. Có nút "Giao việc mới". |
| **Hai loại công việc** | **Công việc quy trình**: do lịch thuế sinh ra hoặc tạo theo mẫu. Có checklist tự động, bắt buộc ghi kỳ, và việc cần duyệt thì kế toán không tự hoàn thành được mà phải chuyển "Chờ duyệt" cho trưởng nhóm. **Công việc thường**: việc phát sinh, ai cũng giao được. Có thể gắn khách hàng hoặc để trống nếu là việc nội bộ, không cần duyệt, ghi lại người giao. Người được giao và người giao đều xem được. |
| **Mức ưu tiên** | **Khẩn cấp / Gấp**: luôn đứng đầu mọi danh sách, tô đỏ, có khu riêng "Làm trước" trên trang Việc của tôi. **Thường**: xếp theo hạn hoàn thành, hạn sớm đứng trước. Nâng hoặc hạ mức hàng loạt bằng thao tác trên danh sách. |
| **Hợp đồng** | Gói dịch vụ, phí/tháng, chu kỳ thu (tháng, quý, năm), hạn thanh toán, file hợp đồng, cảnh báo sắp hết hạn |
| **Phí dịch vụ, thanh toán** | Tự lập phí mỗi tháng theo hợp đồng (chạy lại không trùng). Ghi nhận thu tiền từng lần, trạng thái Chưa thu / Thu một phần / Đã thu tự cập nhật. |
| **Công nợ** | Báo cáo tuổi nợ: trong hạn, 1–30, 31–60, 61–90, trên 90 ngày. Bấm "Soạn nhắc nợ" để có sẵn nội dung gửi Zalo hoặc email. |
| **Hóa đơn, cảnh báo** | Hóa đơn do worker nạp vào (chỉ xem), 8 quy tắc kiểm tra, Claude nhận xét, xuất Excel SmartPro |
| **Nhật ký chạy tự động** | Theo dõi mọi lượt chạy của bot và worker: thành công, thiếu dữ liệu, cần người xử lý |

## Cài đặt

Yêu cầu: máy chủ Linux có Docker, 4 vCPU / 8 GB RAM / 200 GB. Đặt sau Nginx hoặc Caddy có HTTPS nếu truy cập từ ngoài văn phòng.

Vào thư mục hệ thống:

```bash
cd ops-platform
```

Tạo file cấu hình, rồi điền mật khẩu, khóa bí mật, tên miền và `ANTHROPIC_API_KEY`:

```bash
cp .env.example .env
```

Khởi động. Container `web` tự tạo bảng, nhóm quyền và mẫu quy trình:

```bash
docker compose up -d
```

Tạo tài khoản quản trị đầu tiên:

```bash
docker compose exec web python manage.py createsuperuser
```

Truy cập `https://<tên-miền>/`. Trang quản trị nằm ở `/quan-tri/`.

### Nạp dữ liệu ban đầu từ Excel

Lưu từng sheet thành CSV UTF-8 rồi chạy theo thứ tự: nhân viên, khách hàng, phân công. Thêm `--thu` để kiểm tra trước. Nếu có dòng lỗi thì không dòng nào được lưu, và lệnh báo đúng số dòng lỗi.

```bash
docker compose exec web python manage.py nhap_du_lieu nhan_vien /data/nhan_vien.csv --thu
```

```bash
docker compose exec web python manage.py nhap_du_lieu nhan_vien /data/nhan_vien.csv
```

```bash
docker compose exec web python manage.py nhap_du_lieu khach_hang /data/khach_hang.csv
```

```bash
docker compose exec web python manage.py nhap_du_lieu phan_cong /data/phan_cong.csv
```

Các cột của từng file được ghi ở đầu file `web/core/management/commands/nhap_du_lieu.py`. Tài khoản tạo từ CSV có mật khẩu ngẫu nhiên. Quản trị đặt mật khẩu cho từng người trong mục *Người dùng*.

## Việc chạy tự động (cấu hình trong n8n)

| Khi nào | Lệnh | Kết quả |
|---|---|---|
| 06:00 ngày 1 hằng tháng | `docker exec htc-worker python -m htc_ops.cli sinh-lich --nam <năm> --thang <tháng trước>` | Việc tháng/quý/năm cho mọi khách |
| 06:05 ngày 1 hằng tháng | `docker compose exec web python manage.py sinh_phi` | Phí dịch vụ tháng này theo hợp đồng |
| Có file mới trong `data/inbox/<MST>/` | `docker exec htc-worker python -m htc_ops.cli nhap-hoa-don --mst <MST> ... --ai --smartpro ...` | Hóa đơn, cảnh báo, nhận xét của Claude, file Excel SmartPro |
| 08:00 hằng ngày | SQL: việc chưa xong có hạn ≤ hôm nay + 5 | Tin nhắn Zalo/Telegram cho từng nhân viên |
| Thứ Hai hằng tuần | SQL trên view `v_tai_cong_viec` và báo cáo công nợ | Báo cáo cho quản lý |

Lệnh `nhap-hoa-don` trả mã thoát `0` nếu ổn, `2` nếu cần người xem (cảnh báo mức cao, file lỗi hoặc không có hóa đơn), `1` nếu lỗi hệ thống.

## Kết nối SmartPro

Sửa `worker/config/smartpro_mapping.yaml` cho **đúng tên và thứ tự cột** trong mẫu Excel nhập liệu của SmartPro. Tiêu đề hiện có chỉ là mẫu. Nếu SmartPro có API hoặc cho truy cập cơ sở dữ liệu, giai đoạn sau có thể đẩy thẳng dữ liệu vào SmartPro.

## Những điểm nghiệp vụ cần xác nhận trước khi chạy thật

1. Hạn đóng BHXH (`BHXH_HAN_THANG_SAU`) và danh sách ngày nghỉ lễ (`NGAY_LE`).
2. Mẫu quy trình và bước checklist: sửa trong *Mẫu quy trình* cho đúng cách làm của công ty, chọn loại việc nào bắt buộc duyệt.
3. Bảng quyền theo vai trò: xem trong `web/core/management/commands/khoi_tao.py`.
4. Bot chỉ tải dữ liệu của khách có giấy ủy quyền. Mật khẩu cổng thuế để trong kho mật khẩu, không lưu trong hệ thống này.

## Kiểm thử

Cần một PostgreSQL trống, đặt địa chỉ vào biến `DATABASE_URL`.

```bash
cd ops-platform/web && python manage.py test core
```

```bash
cd ops-platform/worker && python -m pytest -q
```

## Lộ trình tiếp theo

1. **Thông báo:** dựng các luồng n8n nhắc hạn và nhắc nợ qua Zalo OA / Telegram; gửi email thông báo phí cho khách.
2. **Kho chứng từ:** lưu và tìm file theo MST/năm/tháng; đính kèm vào công việc.
3. **Bot thuedientu và BHXH:** tải tờ khai, giấy nộp tiền, thông báo của cơ quan thuế; Claude đọc thông báo rồi tạo việc.
4. **KPI nhân viên:** tỷ lệ đúng hạn, số việc bị trả lại, năng suất theo tháng.
5. **Khách hàng mới thành lập và CRM cho sale.**
6. **Cổng cho khách hàng:** gửi chứng từ, xem tiến độ, xem công nợ.
