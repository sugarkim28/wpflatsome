# HTC Ops: MVP giai đoạn 1

Hệ thống vận hành nội bộ cho công ty dịch vụ kế toán, thuế, luật. Quy mô thiết kế: **500 khách hàng, 100 nhân viên**, phần mềm kế toán **SmartPro**.

Giai đoạn 1 gồm:

| Thành phần | Việc làm được |
|---|---|
| `db/schema.sql` | Khách hàng, nhân viên, phân công, công việc, hóa đơn, cảnh báo, nhật ký chạy, báo cáo tải công việc |
| Lịch thuế (`tax_calendar.py`) | Tự sinh việc tháng/quý/năm cho từng khách: GTGT, TNCN, tạm nộp TNDN, BCTC, quyết toán, BHXH, tải hóa đơn. Hạn rơi vào ngày nghỉ thì lùi sang ngày làm việc kế tiếp. Chạy lại không tạo trùng. |
| Kiểm tra hóa đơn (`invoice_xml.py`) | Đọc XML/ZIP hóa đơn điện tử (từ tinhoc119 hoặc cổng hoadondientu) và chạy 8 quy tắc. Bảng quy tắc ở dưới. |
| Claude nhận xét (`ai_review.py`) | Đánh giá rủi ro của kỳ, chỉ ra bất thường mà quy tắc bỏ sót, liệt kê việc cần làm, soạn tin nhắc khách. Kế toán vẫn duyệt cuối. |
| Xuất SmartPro (`smartpro_export.py`) | Xuất Excel theo mẫu nhập liệu SmartPro. Cột cấu hình trong `worker/config/smartpro_mapping.yaml`. |
| Giao diện | NocoDB: bảng giống Excel, lọc theo nhân viên, phân quyền, có form |
| Điều phối | n8n: lịch chạy, theo dõi thư mục, gửi Zalo/Telegram/email |

### Quy tắc kiểm tra hóa đơn

| Mã | Nội dung | Mức |
|---|---|---|
| R01 | MST người mua/bán không khớp khách hàng | cao |
| R02 | Tiền trước thuế + tiền thuế lệch tổng thanh toán | trung bình |
| R03 | Hóa đơn mua vào từ 5 triệu đồng ghi thanh toán tiền mặt (Luật Thuế GTGT 2024) | cao, hoặc thấp nếu ghi "TM/CK" |
| R04 | Hóa đơn trùng | cao |
| R05 | Ký hiệu loại có mã nhưng thiếu mã của cơ quan thuế | cao |
| R06 | Thuế suất lạ | trung bình |
| R07 | Ngày lập ngoài kỳ | thấp |
| R08 | Người bán nằm trong danh sách rủi ro (`config/mst_rui_ro.txt`, mỗi dòng một MST) | cao |

## Cài đặt (máy chủ nội bộ hoặc VPS, 4 vCPU / 8 GB RAM / 200 GB là đủ cho quy mô này)

Các bước 1–3 chạy lần lượt:

```bash
cd ops-platform
```

```bash
cp .env.example .env
```

Sau đó điền mật khẩu và `ANTHROPIC_API_KEY` vào file `.env`, rồi khởi động:

```bash
docker compose up -d
```

- NocoDB: `http://<máy-chủ>:8080`. Kết nối tới DB `htc_ops`, tạo View cho từng vai trò, ví dụ "Việc của tôi" lọc theo `nhan_vien_id`, hay "Việc trễ hạn".
- n8n: `http://<máy-chủ>:5678`.

**Nạp dữ liệu ban đầu:** xuất danh sách 500 khách và 100 nhân viên từ Excel hiện có ra CSV, rồi dùng chức năng Import CSV của NocoDB vào các bảng `khach_hang`, `nhan_vien`, `phan_cong`. Cột `mst` phải đúng 10 số hoặc dạng `10 số-3 số`.

## Luồng n8n cần dựng

| # | Luồng | Kích hoạt | Lệnh gọi worker | Đầu ra |
|---|---|---|---|---|
| 1 | Sinh lịch thuế | Cron 06:00 ngày 1 hằng tháng | `docker exec htc-worker python -m htc_ops.cli sinh-lich --nam {{năm}} --thang {{tháng trước}}` | Việc mới trong NocoDB, tin Telegram cho trưởng nhóm |
| 2 | Nhập hóa đơn | Có file mới trong `data/inbox/<MST>/` (do tinhoc119 tải về) | `... nhap-hoa-don --mst <MST> --chieu mua_vao --thu-muc /data/inbox/<MST> --tu .. --den .. --ai --smartpro /data/out/<MST>_<kỳ>_mua.xlsx` | Hóa đơn và cảnh báo trong DB, file Excel SmartPro, tin nhắn cho kế toán phụ trách |
| 3 | Nhắc hạn | Cron 08:00 hằng ngày | SQL: việc chưa xong có `han_chot` ≤ hôm nay + 5 | Tin Zalo/Telegram cho từng nhân viên |
| 4 | Báo cáo tuần | Cron thứ Hai | SQL trên view `v_tai_cong_viec` | Báo cáo cho quản lý: ai quá tải, ai trễ |

Mã thoát của lệnh `nhap-hoa-don` dùng để rẽ nhánh trong n8n: `0` là ổn; `2` là có cảnh báo mức cao, có file lỗi hoặc không có hóa đơn nào, cần người xem; `1` là lỗi hệ thống, báo IT.

## Kết nối với SmartPro

- Mở mẫu Excel nhập liệu (chức năng nhập khẩu từ Excel) của phân hệ mua hàng và bán hàng trong SmartPro mà công ty đang dùng.
- Sửa `worker/config/smartpro_mapping.yaml` cho **đúng tên và thứ tự cột** của mẫu đó. Các tiêu đề hiện có trong file chỉ là mẫu.
- Mỗi khách hàng lưu `ma_smartpro` (mã công ty/dữ liệu trong SmartPro) để biết file xuất ra nhập vào đâu.
- Nếu SmartPro có API hoặc truy cập trực tiếp cơ sở dữ liệu (SQL Server), giai đoạn sau có thể đẩy thẳng vào SmartPro thay vì qua file Excel. Cần hỏi nhà cung cấp SmartPro.

## Chi phí và mô hình Claude

Mặc định dùng `claude-opus-5-5`, bật cơ chế tự chuyển mô hình dự phòng khi bị từ chối (fallbacks). Mỗi lượt nhận xét gửi tối đa 300 hóa đơn giá trị lớn nhất của một khách trong một kỳ. Với 500 khách × 2 chiều mỗi tháng, có thể giảm chi phí bằng cách đặt biến `CLAUDE_MODEL=claude-sonnet-5-5`. Nên đo thử chất lượng trên dữ liệu thật trước khi đổi.

## Những điểm nghiệp vụ cần xác nhận trước khi chạy thật

1. **Hạn đóng BHXH:** biến `BHXH_HAN_THANG_SAU`. Đối chiếu với Luật BHXH 2024 và văn bản hướng dẫn hiện hành.
2. **Ngày nghỉ lễ:** biến `NGAY_LE`, cập nhật mỗi năm.
3. **Giấy ủy quyền:** bot chỉ tải dữ liệu của khách có `co_uy_quyen = true`.
4. **Bảo mật:** mật khẩu cổng thuế, hóa đơn, BHXH để trong Vaultwarden. Bảng `khach_hang` chỉ lưu tên mục trong kho mật khẩu.

## Kiểm thử

```bash
cd ops-platform/worker && pip install -r requirements.txt && python -m pytest -q
```

## Giai đoạn tiếp theo

2. Bot thuedientu (tờ khai, giấy nộp tiền, thông báo của cơ quan thuế) và BHXH. Claude đọc thông báo của cơ quan thuế và tự tạo việc.
3. Thu thập doanh nghiệp mới thành lập và CRM cho sale.
4. Cổng thông tin cho khách hàng, dashboard cho quản lý.
