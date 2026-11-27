"""Sinh công việc định kỳ theo lịch thuế cho từng khách hàng.

Căn cứ hạn (Luật Quản lý thuế 38/2019/QH14, Điều 44 và 55):
- Tờ khai tháng: chậm nhất ngày 20 của tháng tiếp theo.
- Tờ khai quý: chậm nhất ngày cuối cùng của tháng đầu quý tiếp theo.
- Tạm nộp TNDN quý: chậm nhất ngày 30 của tháng đầu quý tiếp theo.
- Quyết toán năm TNDN/TNCN, nộp BCTC cho cơ quan thuế: chậm nhất ngày cuối cùng
  của tháng thứ 3 kể từ ngày kết thúc năm tài chính.
Hạn rơi vào ngày nghỉ thì lùi sang ngày làm việc kế tiếp.

BHXH: hạn đóng lấy từ config (BHXH_HAN_THANG_SAU) để phòng quy định thay đổi.
Bộ phận nghiệp vụ cần xác nhận lại các hạn này trước khi chạy thật.
"""
from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable


@dataclass(frozen=True)
class KhachHang:
    id: int
    mst: str
    ten: str
    ky_ke_khai_gtgt: str = "quy"   # thang | quy | khong
    ky_ke_khai_tncn: str = "quy"
    co_bhxh: bool = False
    thang_ket_thuc_nam_tc: int = 12
    nhan_vien_id: int | None = None


@dataclass(frozen=True)
class CongViec:
    khach_hang_id: int
    nhan_vien_id: int | None
    loai: str
    ky: str
    tieu_de: str
    han_chot: date


def _cuoi_thang(nam: int, thang: int) -> date:
    return date(nam, thang, calendar.monthrange(nam, thang)[1])


def _thang_sau(nam: int, thang: int, n: int = 1) -> tuple[int, int]:
    t = thang - 1 + n
    return nam + t // 12, t % 12 + 1


def lui_ngay_nghi(d: date, ngay_le: set[date]) -> date:
    while d.weekday() >= 5 or d in ngay_le:
        d += timedelta(days=1)
    return d


def sinh_cong_viec_thang(
    khach_hangs: Iterable[KhachHang],
    nam: int,
    thang: int,
    ngay_le: set[date] | None = None,
    bhxh_han_thang_sau: bool = True,
) -> list[CongViec]:
    """Sinh các việc có kỳ kết thúc trong tháng (nam, thang).

    Chạy vào đầu tháng sau (vd 01/12 chạy cho kỳ 11). Nhờ ràng buộc UNIQUE
    (khach_hang_id, loai, ky) trong DB nên chạy lại không tạo trùng.
    """
    ngay_le = ngay_le or set()
    ns, ts = _thang_sau(nam, thang)
    ky_thang = f"{nam}-{thang:02d}"
    het_quy = thang % 3 == 0
    quy = (thang - 1) // 3 + 1
    ky_quy = f"{nam}-Q{quy}"
    han_thang = lui_ngay_nghi(date(ns, ts, 20), ngay_le)
    han_quy = lui_ngay_nghi(_cuoi_thang(ns, ts), ngay_le)
    han_tam_nop = lui_ngay_nghi(date(ns, ts, 30 if ts != 2 else calendar.monthrange(ns, 2)[1]), ngay_le)

    ds: list[CongViec] = []
    for kh in khach_hangs:
        def them(loai: str, ky: str, ten: str, han: date) -> None:
            ds.append(CongViec(kh.id, kh.nhan_vien_id, loai, ky, f"{ten} {ky} – {kh.ten}", han))

        for loai, ky_kk in (("TK_GTGT", kh.ky_ke_khai_gtgt), ("TK_TNCN", kh.ky_ke_khai_tncn)):
            ten = "Tờ khai GTGT" if loai == "TK_GTGT" else "Tờ khai TNCN"
            if ky_kk == "thang":
                them(loai, ky_thang, ten, han_thang)
            elif ky_kk == "quy" and het_quy:
                them(loai, ky_quy, ten, han_quy)

        if het_quy:
            them("TAM_NOP_TNDN", ky_quy, "Tạm nộp TNDN", han_tam_nop)

        # Tải và đối chiếu hóa đơn hằng tháng: hạn nội bộ ngày 10 tháng sau
        them("TAI_HOA_DON", ky_thang, "Tải & đối chiếu hóa đơn", lui_ngay_nghi(date(ns, ts, 10), ngay_le))

        if kh.co_bhxh:
            han_bhxh = _cuoi_thang(ns, ts) if bhxh_han_thang_sau else _cuoi_thang(nam, thang)
            them("BHXH", ky_thang, "Đóng BHXH", lui_ngay_nghi(han_bhxh, ngay_le))

        if thang == kh.thang_ket_thuc_nam_tc:
            nq, tq = _thang_sau(nam, thang, 3)
            han_qt = lui_ngay_nghi(_cuoi_thang(nq, tq), ngay_le)
            ky_nam = str(nam)
            them("BCTC", ky_nam, "BCTC năm", han_qt)
            them("QT_TNDN", ky_nam, "Quyết toán TNDN", han_qt)
            if kh.ky_ke_khai_tncn != "khong":
                them("QT_TNCN", ky_nam, "Quyết toán TNCN", han_qt)
    return ds
