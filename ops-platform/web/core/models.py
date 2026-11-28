"""Mô hình dữ liệu. Tên bảng/cột giữ nguyên như worker (htc_ops/db.py) đang đọc/ghi.

Các trường mà worker INSERT bằng SQL mà không truyền giá trị đều có db_default,
để mặc định nằm ở chính cơ sở dữ liệu.
"""
from decimal import Decimal

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q, Sum
from django.db.models.functions import Now


class VaiTro(models.TextChoices):
    KE_TOAN = "ke_toan", "Kế toán"
    TRUONG_NHOM = "truong_nhom", "Trưởng nhóm"
    SALE = "sale", "Kinh doanh"
    QUAN_LY = "quan_ly", "Quản lý"
    ADMIN = "admin", "Quản trị hệ thống"


class PhongBan(models.Model):
    id = models.AutoField(primary_key=True)
    ten = models.TextField("Tên phòng ban", unique=True)

    class Meta:
        db_table = "phong_ban"
        verbose_name = verbose_name_plural = "Phòng ban"

    def __str__(self):
        return self.ten


class NhanVien(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="nhan_vien", verbose_name="Tài khoản đăng nhập")
    ma_nv = models.TextField("Mã NV", unique=True)
    ho_ten = models.TextField("Họ tên")
    email = models.TextField(unique=True, null=True, blank=True)
    dien_thoai = models.TextField("Điện thoại", null=True, blank=True)
    phong_ban = models.ForeignKey(PhongBan, models.SET_NULL, null=True, blank=True, verbose_name="Phòng ban")
    vai_tro = models.TextField("Vai trò", choices=VaiTro.choices, default=VaiTro.KE_TOAN, db_default=VaiTro.KE_TOAN)
    truong_nhom = models.ForeignKey("self", models.SET_NULL, null=True, blank=True, related_name="thanh_vien",
                                    verbose_name="Trưởng nhóm")
    dang_lam = models.BooleanField("Đang làm", default=True, db_default=True)

    class Meta:
        db_table = "nhan_vien"
        verbose_name = verbose_name_plural = "Nhân viên"
        ordering = ["ho_ten"]

    def __str__(self):
        return f"{self.ho_ten} ({self.ma_nv})"


class KhachHang(models.Model):
    class KyKeKhai(models.TextChoices):
        THANG = "thang", "Tháng"
        QUY = "quy", "Quý"
        KHONG = "khong", "Không kê khai"

    class TrangThai(models.TextChoices):
        DANG_PHUC_VU = "dang_phuc_vu", "Đang phục vụ"
        TAM_DUNG = "tam_dung", "Tạm dừng"
        DA_NGUNG = "da_ngung", "Đã ngừng"

    id = models.AutoField(primary_key=True)
    mst = models.TextField("MST", unique=True, validators=[
        RegexValidator(r"^[0-9]{10}(-[0-9]{3})?$", "MST phải gồm 10 số hoặc 10 số-3 số")])
    ten = models.TextField("Tên doanh nghiệp")
    dia_chi = models.TextField("Địa chỉ", null=True, blank=True)
    nguoi_lien_he = models.TextField("Người liên hệ", null=True, blank=True)
    email_lien_he = models.TextField("Email liên hệ", null=True, blank=True)
    zalo = models.TextField("Zalo", null=True, blank=True)
    ky_ke_khai_gtgt = models.TextField("Kỳ kê khai GTGT", choices=KyKeKhai.choices, default="quy", db_default="quy")
    ky_ke_khai_tncn = models.TextField("Kỳ kê khai TNCN", choices=KyKeKhai.choices, default="quy", db_default="quy")
    co_bhxh = models.BooleanField("Có BHXH", default=False, db_default=False)
    thang_ket_thuc_nam_tc = models.IntegerField("Tháng kết thúc năm tài chính", default=12, db_default=12)
    goi_dich_vu = models.TextField("Gói dịch vụ", null=True, blank=True)
    ngay_bat_dau = models.DateField("Ngày bắt đầu", null=True, blank=True)
    trang_thai = models.TextField("Trạng thái", choices=TrangThai.choices, default="dang_phuc_vu",
                                  db_default="dang_phuc_vu")
    co_uy_quyen = models.BooleanField("Đã có giấy ủy quyền", default=False, db_default=False)
    vault_item_hddt = models.TextField("Mục kho mật khẩu – HĐĐT", null=True, blank=True)
    vault_item_thue = models.TextField("Mục kho mật khẩu – Thuế", null=True, blank=True)
    vault_item_bhxh = models.TextField("Mục kho mật khẩu – BHXH", null=True, blank=True)
    ma_smartpro = models.TextField("Mã SmartPro", null=True, blank=True)
    ghi_chu = models.TextField("Ghi chú", null=True, blank=True)

    class Meta:
        db_table = "khach_hang"
        verbose_name = verbose_name_plural = "Khách hàng"
        ordering = ["ten"]
        constraints = [models.CheckConstraint(condition=Q(thang_ket_thuc_nam_tc__gte=1, thang_ket_thuc_nam_tc__lte=12),
                                              name="kh_thang_ket_thuc_hop_le")]

    def __str__(self):
        return f"{self.ten} – {self.mst}"


class PhanCong(models.Model):
    class VaiTroPC(models.TextChoices):
        CHINH = "chinh", "Kế toán chính"
        PHU = "phu", "Kế toán phụ"
        KIEM_SOAT = "kiem_soat", "Kiểm soát"

    khach_hang = models.ForeignKey(KhachHang, models.CASCADE, related_name="phan_cong", verbose_name="Khách hàng")
    nhan_vien = models.ForeignKey(NhanVien, models.PROTECT, related_name="phan_cong", verbose_name="Nhân viên")
    vai_tro = models.TextField("Vai trò", choices=VaiTroPC.choices, default="chinh", db_default="chinh")
    tu_ngay = models.DateField("Từ ngày", db_default=Now())
    den_ngay = models.DateField("Đến ngày", null=True, blank=True, help_text="Để trống nếu vẫn đang phụ trách")

    class Meta:
        db_table = "phan_cong"
        verbose_name = verbose_name_plural = "Phân công"
        constraints = [models.UniqueConstraint(fields=["khach_hang", "nhan_vien", "vai_tro", "tu_ngay"],
                                               name="phan_cong_unique")]

    def __str__(self):
        return f"{self.nhan_vien} → {self.khach_hang.ten}"


class MauQuyTrinh(models.Model):
    """Mẫu checklist cho từng loại công việc (TK_GTGT, BCTC, ...)."""
    loai = models.TextField("Loại công việc", unique=True)
    ten = models.TextField("Tên quy trình")
    can_duyet = models.BooleanField("Cần trưởng nhóm duyệt trước khi hoàn thành", default=True)

    class Meta:
        db_table = "mau_quy_trinh"
        verbose_name = verbose_name_plural = "Mẫu quy trình"

    def __str__(self):
        return f"{self.loai} – {self.ten}"


class BuocMau(models.Model):
    mau = models.ForeignKey(MauQuyTrinh, models.CASCADE, related_name="buoc", verbose_name="Mẫu")
    thu_tu = models.PositiveIntegerField("Thứ tự", default=1)
    noi_dung = models.TextField("Nội dung bước")

    class Meta:
        db_table = "buoc_mau"
        ordering = ["thu_tu"]
        verbose_name = verbose_name_plural = "Bước mẫu"

    def __str__(self):
        return self.noi_dung


class CongViec(models.Model):
    class Kieu(models.TextChoices):
        QUY_TRINH = "quy_trinh", "Công việc quy trình"
        THUONG = "thuong", "Công việc thường"

    class UuTien(models.IntegerChoices):
        KHAN_CAP = 1, "🔥 Khẩn cấp / Gấp"
        THUONG = 2, "Thường"

    class TrangThai(models.TextChoices):
        MOI = "moi", "Mới"
        DANG_LAM = "dang_lam", "Đang làm"
        CHO_KHACH = "cho_khach", "Chờ khách gửi chứng từ"
        CHO_DUYET = "cho_duyet", "Chờ duyệt"
        HOAN_THANH = "hoan_thanh", "Hoàn thành"
        HUY = "huy", "Hủy"

    id = models.AutoField(primary_key=True)
    khach_hang = models.ForeignKey(KhachHang, models.CASCADE, null=True, blank=True, related_name="cong_viec",
                                   verbose_name="Khách hàng", help_text="Để trống nếu là việc nội bộ")
    nhan_vien = models.ForeignKey(NhanVien, models.SET_NULL, null=True, blank=True, related_name="cong_viec",
                                  verbose_name="Người làm")
    kieu = models.TextField("Loại công việc", choices=Kieu.choices, default=Kieu.THUONG, db_default=Kieu.QUY_TRINH,
                            help_text="Quy trình: theo mẫu, có checklist và bước duyệt. Thường: việc phát sinh, "
                                      "được giao trực tiếp.")
    uu_tien = models.PositiveSmallIntegerField("Mức ưu tiên", choices=UuTien.choices, default=UuTien.THUONG,
                                               db_default=UuTien.THUONG,
                                               help_text="Khẩn cấp: luôn đứng đầu danh sách. Thường: xếp theo hạn.")
    loai = models.TextField("Mẫu quy trình", blank=True, default="", db_default="",
                            help_text="Mã mẫu quy trình (TK_GTGT, BCTC…). Việc thường để trống.")
    ky = models.TextField("Kỳ", blank=True, default="", db_default="", help_text="vd 2026-11, 2026-Q4, 2026")
    tieu_de = models.TextField("Tiêu đề")
    mo_ta = models.TextField("Mô tả / yêu cầu", blank=True, default="", db_default="")
    han_chot = models.DateField("Hạn hoàn thành")
    nguoi_giao = models.ForeignKey(NhanVien, models.SET_NULL, null=True, blank=True, related_name="viec_da_giao",
                                   verbose_name="Người giao")
    trang_thai = models.TextField("Trạng thái", choices=TrangThai.choices, default="moi", db_default="moi")
    nguon = models.TextField("Nguồn", default="thu_cong", db_default="lich_thue")
    ghi_chu = models.TextField("Ghi chú", null=True, blank=True)
    tao_luc = models.DateTimeField("Tạo lúc", db_default=Now())
    hoan_thanh_luc = models.DateTimeField("Hoàn thành lúc", null=True, blank=True)
    nguoi_duyet = models.ForeignKey(NhanVien, models.SET_NULL, null=True, blank=True, related_name="+",
                                    verbose_name="Người duyệt")

    class Meta:
        db_table = "cong_viec"
        verbose_name = verbose_name_plural = "Công việc"
        ordering = ["uu_tien", "han_chot"]   # khẩn cấp trước, sau đó việc nào hạn sớm hơn đứng trước
        constraints = [models.UniqueConstraint(fields=["khach_hang", "loai", "ky"], condition=Q(kieu="quy_trinh"),
                                               name="cong_viec_unique_ky")]
        indexes = [models.Index(fields=["trang_thai", "uu_tien", "han_chot"]),
                   models.Index(fields=["nhan_vien", "trang_thai"])]

    def __str__(self):
        return self.tieu_de

    def tao_checklist_tu_mau(self) -> int:
        if self.kieu != self.Kieu.QUY_TRINH or self.checklist.exists():
            return 0
        mau = MauQuyTrinh.objects.filter(loai=self.loai).first()
        if not mau:
            return 0
        items = [ChecklistItem(cong_viec=self, thu_tu=b.thu_tu, noi_dung=b.noi_dung) for b in mau.buoc.all()]
        ChecklistItem.objects.bulk_create(items)
        return len(items)

    @property
    def can_duyet(self) -> bool:
        if self.kieu != self.Kieu.QUY_TRINH:
            return False
        mau = MauQuyTrinh.objects.filter(loai=self.loai).first()
        return bool(mau and mau.can_duyet)


class ChecklistItem(models.Model):
    cong_viec = models.ForeignKey(CongViec, models.CASCADE, related_name="checklist")
    thu_tu = models.PositiveIntegerField("Thứ tự", default=1)
    noi_dung = models.TextField("Nội dung")
    xong = models.BooleanField("Xong", default=False)

    class Meta:
        db_table = "checklist_item"
        ordering = ["thu_tu"]
        verbose_name = verbose_name_plural = "Checklist"

    def __str__(self):
        return self.noi_dung


class HoaDon(models.Model):
    id = models.BigAutoField(primary_key=True)
    khach_hang = models.ForeignKey(KhachHang, models.CASCADE, related_name="hoa_don", verbose_name="Khách hàng")
    chieu = models.TextField("Chiều", choices=[("mua_vao", "Mua vào"), ("ban_ra", "Bán ra")])
    mau_so = models.TextField("Mẫu số", null=True)
    ky_hieu = models.TextField("Ký hiệu", null=True)
    so_hd = models.TextField("Số HĐ")
    ngay_lap = models.DateField("Ngày lập", null=True)
    mst_ban = models.TextField("MST bán", null=True)
    ten_ban = models.TextField("Người bán", null=True)
    mst_mua = models.TextField("MST mua", null=True)
    ten_mua = models.TextField("Người mua", null=True)
    hinh_thuc_tt = models.TextField("HTTT", null=True)
    tien_truoc_thue = models.DecimalField("Trước thuế", max_digits=18, decimal_places=2, null=True)
    tien_thue = models.DecimalField("Thuế", max_digits=18, decimal_places=2, null=True)
    tong_tien = models.DecimalField("Tổng tiền", max_digits=18, decimal_places=2, null=True)
    ma_cqt = models.TextField("Mã CQT", null=True)
    nguon = models.TextField("Nguồn", db_default="tinhoc119")
    duong_dan_file = models.TextField("File", null=True)
    nap_luc = models.DateTimeField("Nạp lúc", db_default=Now())

    class Meta:
        db_table = "hoa_don"
        verbose_name = verbose_name_plural = "Hóa đơn"
        ordering = ["-ngay_lap"]
        constraints = [models.UniqueConstraint(fields=["khach_hang", "chieu", "mst_ban", "mau_so", "ky_hieu", "so_hd"],
                                               name="hoa_don_unique")]
        indexes = [models.Index(fields=["khach_hang", "ngay_lap"])]

    def __str__(self):
        return f"{self.ky_hieu}-{self.so_hd}"


class CanhBao(models.Model):
    MUC_DO = [("thap", "Thấp"), ("trung_binh", "Trung bình"), ("cao", "Cao")]
    TRANG_THAI = [("mo", "Đang mở"), ("da_xu_ly", "Đã xử lý"), ("bo_qua", "Bỏ qua")]

    id = models.BigAutoField(primary_key=True)
    khach_hang = models.ForeignKey(KhachHang, models.CASCADE, null=True, related_name="canh_bao",
                                   verbose_name="Khách hàng")
    hoa_don = models.ForeignKey(HoaDon, models.CASCADE, null=True, blank=True, verbose_name="Hóa đơn")
    ma_quy_tac = models.TextField("Quy tắc")
    muc_do = models.TextField("Mức độ", choices=MUC_DO)
    noi_dung = models.TextField("Nội dung")
    trang_thai = models.TextField("Trạng thái", choices=TRANG_THAI, default="mo", db_default="mo")
    tao_luc = models.DateTimeField("Tạo lúc", db_default=Now())

    class Meta:
        db_table = "canh_bao"
        verbose_name = verbose_name_plural = "Cảnh báo"
        ordering = ["-tao_luc"]
        constraints = [models.UniqueConstraint(fields=["hoa_don", "ma_quy_tac"], condition=Q(hoa_don__isnull=False),
                                               name="ux_canh_bao_hd")]

    def __str__(self):
        return self.noi_dung[:80]


class LanChay(models.Model):
    id = models.BigAutoField(primary_key=True)
    tac_vu = models.TextField("Tác vụ")
    khach_hang = models.ForeignKey(KhachHang, models.SET_NULL, null=True, blank=True, verbose_name="Khách hàng")
    bat_dau = models.DateTimeField("Bắt đầu", db_default=Now())
    ket_thuc = models.DateTimeField("Kết thúc", null=True)
    trang_thai = models.TextField("Trạng thái", db_default="dang_chay")
    so_ban_ghi = models.IntegerField("Số bản ghi", db_default=0)
    thong_diep = models.TextField("Thông điệp", null=True)
    anh_loi = models.TextField("Ảnh lỗi", null=True)

    class Meta:
        db_table = "lan_chay"
        verbose_name = verbose_name_plural = "Nhật ký chạy tự động"
        ordering = ["-bat_dau"]


# ---------------------------------------------------------------- Hợp đồng – thu phí – công nợ

class HopDong(models.Model):
    class ChuKy(models.TextChoices):
        THANG = "thang", "Hằng tháng"
        QUY = "quy", "Hằng quý (thu đầu quý)"
        NAM = "nam", "Hằng năm"

    class TrangThai(models.TextChoices):
        HIEU_LUC = "hieu_luc", "Đang hiệu lực"
        TAM_DUNG = "tam_dung", "Tạm dừng"
        KET_THUC = "ket_thuc", "Đã kết thúc"

    khach_hang = models.ForeignKey(KhachHang, models.CASCADE, related_name="hop_dong", verbose_name="Khách hàng")
    so_hop_dong = models.CharField("Số hợp đồng", max_length=64, unique=True)
    goi_dich_vu = models.CharField("Gói dịch vụ", max_length=200)
    ngay_ky = models.DateField("Ngày ký")
    tu_ngay = models.DateField("Hiệu lực từ")
    den_ngay = models.DateField("Hiệu lực đến", null=True, blank=True, help_text="Để trống nếu không thời hạn")
    phi_thang = models.DecimalField("Phí dịch vụ/tháng (VNĐ)", max_digits=14, decimal_places=0)
    chu_ky_thu = models.CharField("Chu kỳ thu", max_length=10, choices=ChuKy.choices, default=ChuKy.THANG)
    ngay_han_thanh_toan = models.PositiveSmallIntegerField("Hạn thanh toán (ngày trong tháng)", default=10)
    trang_thai = models.CharField("Trạng thái", max_length=10, choices=TrangThai.choices, default=TrangThai.HIEU_LUC)
    nguoi_phu_trach_kd = models.ForeignKey(NhanVien, models.SET_NULL, null=True, blank=True, related_name="+",
                                           verbose_name="Kinh doanh phụ trách")
    file_hop_dong = models.FileField("File hợp đồng", upload_to="hop_dong/%Y/", null=True, blank=True)
    ghi_chu = models.TextField("Ghi chú", blank=True)

    class Meta:
        db_table = "hop_dong"
        verbose_name = verbose_name_plural = "Hợp đồng"
        ordering = ["-ngay_ky"]

    def __str__(self):
        return f"{self.so_hop_dong} – {self.khach_hang.ten}"


class ThongBaoPhi(models.Model):
    class TrangThai(models.TextChoices):
        CHUA_THU = "chua_thu", "Chưa thu"
        MOT_PHAN = "mot_phan", "Thu một phần"
        DA_THU = "da_thu", "Đã thu đủ"
        HUY = "huy", "Hủy"

    hop_dong = models.ForeignKey(HopDong, models.PROTECT, related_name="thong_bao_phi", verbose_name="Hợp đồng")
    khach_hang = models.ForeignKey(KhachHang, models.CASCADE, related_name="thong_bao_phi", verbose_name="Khách hàng")
    ky = models.CharField("Kỳ phí", max_length=10)
    so_tien = models.DecimalField("Số tiền (VNĐ)", max_digits=14, decimal_places=0)
    ngay_lap = models.DateField("Ngày lập")
    han_thanh_toan = models.DateField("Hạn thanh toán")
    trang_thai = models.CharField("Trạng thái", max_length=10, choices=TrangThai.choices, default=TrangThai.CHUA_THU)
    so_hoa_don_phi = models.CharField("Số hóa đơn dịch vụ đã xuất", max_length=64, blank=True)
    ghi_chu = models.TextField("Ghi chú", blank=True)

    class Meta:
        db_table = "thong_bao_phi"
        verbose_name = verbose_name_plural = "Phí dịch vụ"
        ordering = ["-han_thanh_toan"]
        constraints = [models.UniqueConstraint(fields=["hop_dong", "ky"], name="thong_bao_phi_unique_ky")]

    def __str__(self):
        return f"{self.khach_hang.ten} – kỳ {self.ky}"

    @property
    def da_thu(self) -> Decimal:
        return self.thanh_toan.aggregate(s=Sum("so_tien"))["s"] or Decimal(0)

    @property
    def con_no(self) -> Decimal:
        return Decimal(0) if self.trang_thai == self.TrangThai.HUY else self.so_tien - self.da_thu

    def cap_nhat_trang_thai(self, save: bool = True) -> None:
        if self.trang_thai == self.TrangThai.HUY:
            return
        da_thu = self.da_thu
        self.trang_thai = (self.TrangThai.DA_THU if da_thu >= self.so_tien
                           else self.TrangThai.MOT_PHAN if da_thu > 0 else self.TrangThai.CHUA_THU)
        if save:
            self.save(update_fields=["trang_thai"])


class ThanhToan(models.Model):
    HINH_THUC = [("ck", "Chuyển khoản"), ("tm", "Tiền mặt"), ("khac", "Khác")]

    thong_bao_phi = models.ForeignKey(ThongBaoPhi, models.CASCADE, related_name="thanh_toan", verbose_name="Kỳ phí")
    ngay = models.DateField("Ngày thu")
    so_tien = models.DecimalField("Số tiền (VNĐ)", max_digits=14, decimal_places=0)
    hinh_thuc = models.CharField("Hình thức", max_length=6, choices=HINH_THUC, default="ck")
    nguoi_ghi_nhan = models.ForeignKey(NhanVien, models.SET_NULL, null=True, blank=True, related_name="+",
                                       verbose_name="Người ghi nhận")
    ghi_chu = models.CharField("Ghi chú", max_length=255, blank=True)

    class Meta:
        db_table = "thanh_toan"
        verbose_name = verbose_name_plural = "Thanh toán"
        ordering = ["-ngay"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.thong_bao_phi.cap_nhat_trang_thai()

    def delete(self, *args, **kwargs):
        tbp = self.thong_bao_phi
        super().delete(*args, **kwargs)
        tbp.cap_nhat_trang_thai()
