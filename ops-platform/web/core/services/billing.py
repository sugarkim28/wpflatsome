"""Sinh phí dịch vụ theo hợp đồng và tính công nợ theo tuổi nợ."""
from __future__ import annotations

import calendar
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from django.db import transaction
from django.db.models import Q, Sum

from ..models import HopDong, ThongBaoPhi


def _ky_va_he_so(hd: HopDong, nam: int, thang: int) -> tuple[str, int] | None:
    """Trả về (kỳ phí, số tháng tính phí) nếu tháng này phải lập phí cho hợp đồng, ngược lại None."""
    if hd.chu_ky_thu == HopDong.ChuKy.THANG:
        return f"{nam}-{thang:02d}", 1
    if hd.chu_ky_thu == HopDong.ChuKy.QUY:
        return (f"{nam}-Q{(thang - 1) // 3 + 1}", 3) if thang in (1, 4, 7, 10) else None
    if hd.chu_ky_thu == HopDong.ChuKy.NAM:
        return (str(nam), 12) if thang == hd.tu_ngay.month else None
    return None


@transaction.atomic
def sinh_phi_thang(nam: int, thang: int, ngay_lap: date | None = None) -> tuple[int, int]:
    """Lập phí cho mọi hợp đồng hiệu lực trong tháng. Chạy lại không tạo trùng. Trả về (mới, bỏ qua)."""
    dau = date(nam, thang, 1)
    cuoi = date(nam, thang, calendar.monthrange(nam, thang)[1])
    hds = HopDong.objects.filter(trang_thai=HopDong.TrangThai.HIEU_LUC, tu_ngay__lte=cuoi).filter(
        Q(den_ngay__isnull=True) | Q(den_ngay__gte=dau)).select_related("khach_hang")
    moi = bo_qua = 0
    for hd in hds:
        kq = _ky_va_he_so(hd, nam, thang)
        if kq is None:
            continue
        ky, he_so = kq
        ngay_han = min(hd.ngay_han_thanh_toan or 10, cuoi.day)
        _, created = ThongBaoPhi.objects.get_or_create(
            hop_dong=hd, ky=ky,
            defaults=dict(khach_hang=hd.khach_hang, so_tien=hd.phi_thang * he_so,
                          ngay_lap=ngay_lap or dau, han_thanh_toan=date(nam, thang, ngay_han)),
        )
        moi += created
        bo_qua += not created
    return moi, bo_qua


NHOM_TUOI = ("trong_han", "d1_30", "d31_60", "d61_90", "tren_90")


@dataclass
class CongNoKhach:
    khach_hang_id: int
    ten: str
    mst: str
    tong: Decimal = Decimal(0)
    theo_tuoi: dict[str, Decimal] = field(default_factory=lambda: {k: Decimal(0) for k in NHOM_TUOI})


def _nhom(so_ngay_qua_han: int) -> str:
    if so_ngay_qua_han <= 0:
        return "trong_han"
    if so_ngay_qua_han <= 30:
        return "d1_30"
    if so_ngay_qua_han <= 60:
        return "d31_60"
    if so_ngay_qua_han <= 90:
        return "d61_90"
    return "tren_90"


def cong_no_theo_tuoi(den_ngay: date, khach_hang_qs=None) -> list[CongNoKhach]:
    qs = (ThongBaoPhi.objects.exclude(trang_thai__in=[ThongBaoPhi.TrangThai.DA_THU, ThongBaoPhi.TrangThai.HUY])
          .filter(ngay_lap__lte=den_ngay)
          .select_related("khach_hang")
          .annotate(da_thu_sum=Sum("thanh_toan__so_tien", filter=Q(thanh_toan__ngay__lte=den_ngay))))
    if khach_hang_qs is not None:
        qs = qs.filter(khach_hang__in=khach_hang_qs)
    ket_qua: dict[int, CongNoKhach] = {}
    for tbp in qs:
        con_no = tbp.so_tien - (tbp.da_thu_sum or 0)
        if con_no <= 0:
            continue
        kh = tbp.khach_hang
        cn = ket_qua.setdefault(kh.id, CongNoKhach(kh.id, kh.ten, kh.mst))
        cn.tong += con_no
        cn.theo_tuoi[_nhom((den_ngay - tbp.han_thanh_toan).days)] += con_no
    return sorted(ket_qua.values(), key=lambda c: c.tong, reverse=True)


def tong_hop(ds: list[CongNoKhach]) -> dict[str, Decimal]:
    t: dict[str, Decimal] = defaultdict(Decimal)
    for c in ds:
        t["tong"] += c.tong
        for k, v in c.theo_tuoi.items():
            t[k] += v
    return dict(t)


def vnd(x: Decimal) -> str:
    return f"{x:,.0f}".replace(",", ".")


def noi_dung_nhac_no(cn: CongNoKhach, so_tai_khoan: str = "") -> str:
    qua_han = cn.tong - cn.theo_tuoi["trong_han"]
    dong = [f"Kính gửi Quý công ty {cn.ten} (MST {cn.mst}),",
            f"Phí dịch vụ kế toán còn phải thanh toán: {vnd(cn.tong)} đồng"
            + (f", trong đó {vnd(qua_han)} đồng đã quá hạn." if qua_han > 0 else ".")]
    if so_tai_khoan:
        dong.append(f"Quý công ty vui lòng chuyển khoản vào tài khoản: {so_tai_khoan}.")
    dong.append("Nếu đã thanh toán, xin bỏ qua thông báo này. Trân trọng cảm ơn.")
    return "\n".join(dong)
