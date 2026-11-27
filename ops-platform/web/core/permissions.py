"""Phân quyền theo dòng dữ liệu: ai được thấy khách hàng nào.

- Quản lý / Quản trị / superuser: toàn bộ.
- Kinh doanh: toàn bộ khách hàng (để làm hợp đồng, thu phí); không có quyền sửa công việc kế toán.
- Trưởng nhóm: khách của mình + khách của các thành viên trong nhóm.
- Kế toán: chỉ khách mình đang được phân công (kế toán chính/phụ/kiểm soát).
"""
from django.db.models import Q, QuerySet

from .models import KhachHang, NhanVien, VaiTro

XEM_TOAN_BO = {VaiTro.QUAN_LY, VaiTro.ADMIN, VaiTro.SALE}
DUOC_DUYET = {VaiTro.TRUONG_NHOM, VaiTro.QUAN_LY, VaiTro.ADMIN}


def nhan_vien_cua(user) -> NhanVien | None:
    if not user.is_authenticated:
        return None
    return getattr(user, "nhan_vien", None)


def xem_toan_bo(user) -> bool:
    nv = nhan_vien_cua(user)
    return user.is_superuser or bool(nv and nv.vai_tro in XEM_TOAN_BO)


def duoc_duyet(user) -> bool:
    nv = nhan_vien_cua(user)
    return user.is_superuser or bool(nv and nv.vai_tro in DUOC_DUYET)


def khach_hang_duoc_xem(user) -> QuerySet[KhachHang]:
    if xem_toan_bo(user):
        return KhachHang.objects.all()
    nv = nhan_vien_cua(user)
    if nv is None:
        return KhachHang.objects.none()
    dang_phu_trach = Q(phan_cong__den_ngay__isnull=True)
    dieu_kien = Q(phan_cong__nhan_vien=nv)
    if nv.vai_tro == VaiTro.TRUONG_NHOM:
        dieu_kien |= Q(phan_cong__nhan_vien__truong_nhom=nv)
    return KhachHang.objects.filter(dang_phu_trach & dieu_kien).distinct()
