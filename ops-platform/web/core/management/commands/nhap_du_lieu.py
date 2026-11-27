"""Nạp nhân viên / khách hàng / phân công từ CSV (UTF-8, dòng đầu là tiêu đề). Chạy lại sẽ cập nhật, không tạo trùng.

  python manage.py nhap_du_lieu nhan_vien  nhan_vien.csv
      cột: ma_nv,ho_ten,email,dien_thoai,vai_tro,ma_truong_nhom,ten_dang_nhap
  python manage.py nhap_du_lieu khach_hang khach_hang.csv
      cột: mst,ten,dia_chi,nguoi_lien_he,email_lien_he,zalo,ky_ke_khai_gtgt,ky_ke_khai_tncn,co_bhxh,goi_dich_vu,ma_smartpro
  python manage.py nhap_du_lieu phan_cong  phan_cong.csv
      cột: mst,ma_nv,vai_tro            (vai_tro: chinh | phu | kiem_soat)
Thêm --thu để kiểm tra file mà không ghi gì.
"""
import csv
import secrets

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import KhachHang, NhanVien, PhanCong, VaiTro

CO = {"1", "x", "co", "có", "true", "yes"}


class Command(BaseCommand):
    help = __doc__

    def add_arguments(self, p):
        p.add_argument("loai", choices=["nhan_vien", "khach_hang", "phan_cong"])
        p.add_argument("file")
        p.add_argument("--thu", action="store_true", help="Chạy thử, không lưu")

    def handle(self, loai, file, thu=False, **kw):
        with open(file, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        loi, moi, cap_nhat = [], 0, 0
        try:
            with transaction.atomic():
                for i, r in enumerate(rows, start=2):
                    r = {k.strip(): (v or "").strip() for k, v in r.items() if k}
                    try:
                        created = getattr(self, f"_{loai}")(r)
                        moi += created
                        cap_nhat += not created
                    except (ValidationError, KeyError, ValueError, NhanVien.DoesNotExist,
                            KhachHang.DoesNotExist) as e:
                        loi.append(f"Dòng {i}: {e}")
                if loi or thu:
                    raise _Rollback
        except _Rollback:
            pass
        for l in loi:
            self.stderr.write(l)
        trang_thai = "CHẠY THỬ – chưa lưu" if thu and not loi else ("CÓ LỖI – không lưu dòng nào" if loi else "Đã lưu")
        self.stdout.write(f"{trang_thai}: {moi} mới, {cap_nhat} cập nhật, {len(loi)} lỗi / {len(rows)} dòng")
        if loi:
            raise CommandError("Sửa các dòng lỗi rồi chạy lại.")

    def _nhan_vien(self, r):
        vai_tro = r.get("vai_tro") or VaiTro.KE_TOAN
        if vai_tro not in VaiTro.values:
            raise ValueError(f"vai_tro '{vai_tro}' không hợp lệ ({', '.join(VaiTro.values)})")
        nv, created = NhanVien.objects.update_or_create(ma_nv=r["ma_nv"], defaults=dict(
            ho_ten=r["ho_ten"], email=r.get("email") or None, dien_thoai=r.get("dien_thoai") or None, vai_tro=vai_tro))
        if r.get("ma_truong_nhom"):
            nv.truong_nhom = NhanVien.objects.get(ma_nv=r["ma_truong_nhom"])
        if r.get("ten_dang_nhap") and nv.user is None:
            # Mật khẩu ngẫu nhiên; nhân viên dùng "Quên mật khẩu"/quản trị đặt lại trước khi đăng nhập lần đầu
            nv.user = User.objects.create_user(r["ten_dang_nhap"], email=nv.email or "",
                                               password=secrets.token_urlsafe(16))
        nv.save()
        return created

    def _khach_hang(self, r):
        kh = KhachHang.objects.filter(mst=r["mst"]).first() or KhachHang(mst=r["mst"])
        created = kh.pk is None
        kh.ten = r["ten"]
        for f in ("dia_chi", "nguoi_lien_he", "email_lien_he", "zalo", "goi_dich_vu", "ma_smartpro"):
            if r.get(f):
                setattr(kh, f, r[f])
        for f in ("ky_ke_khai_gtgt", "ky_ke_khai_tncn"):
            if r.get(f):
                setattr(kh, f, r[f].lower())
        if r.get("co_bhxh"):
            kh.co_bhxh = r["co_bhxh"].lower() in CO
        kh.full_clean()
        kh.save()
        return created

    def _phan_cong(self, r):
        kh = KhachHang.objects.get(mst=r["mst"])
        nv = NhanVien.objects.get(ma_nv=r["ma_nv"])
        vai_tro = r.get("vai_tro") or "chinh"
        if vai_tro == "chinh":  # mỗi khách chỉ một kế toán chính đang phụ trách
            from django.utils import timezone
            PhanCong.objects.filter(khach_hang=kh, vai_tro="chinh", den_ngay__isnull=True).exclude(
                nhan_vien=nv).update(den_ngay=timezone.localdate())
        _, created = PhanCong.objects.get_or_create(khach_hang=kh, nhan_vien=nv, vai_tro=vai_tro, den_ngay=None)
        return created


class _Rollback(Exception):
    pass
