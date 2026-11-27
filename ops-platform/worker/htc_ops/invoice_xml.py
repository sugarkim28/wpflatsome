"""Đọc hóa đơn điện tử XML (định dạng theo TT78/2021 & QĐ 1450/QĐ-TCT) và kiểm tra bằng quy tắc.

Không phụ thuộc namespace: so khớp theo tên thẻ cục bộ, nên đọc được file
từ cổng hoadondientu, từ tinhoc119 hoặc từ nhà cung cấp hóa đơn.
"""
from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterator
from xml.etree import ElementTree as ET

# Từ 01/7/2025 (Luật Thuế GTGT 48/2024/QH15): hàng hóa, dịch vụ mua vào từ 5 triệu đồng
# phải thanh toán không dùng tiền mặt mới được khấu trừ thuế GTGT đầu vào.
NGUONG_KHONG_TIEN_MAT = Decimal("5000000")
THUE_SUAT_HOP_LE = {"0%", "5%", "8%", "10%", "KCT", "KKKNT", "KHAC"}


@dataclass
class HoaDon:
    mau_so: str = ""
    ky_hieu: str = ""
    so_hd: str = ""
    ngay_lap: date | None = None
    mst_ban: str = ""
    ten_ban: str = ""
    mst_mua: str = ""
    ten_mua: str = ""
    hinh_thuc_tt: str = ""
    tien_truoc_thue: Decimal | None = None
    tien_thue: Decimal | None = None
    tong_tien: Decimal | None = None
    ma_cqt: str = ""
    thue_suat: list[str] = field(default_factory=list)
    duong_dan_file: str = ""

    @property
    def khoa(self) -> tuple[str, str, str, str]:
        return (self.mst_ban, self.mau_so, self.ky_hieu, self.so_hd)


@dataclass
class CanhBao:
    ma_quy_tac: str
    muc_do: str  # thap | trung_binh | cao
    noi_dung: str
    hoa_don: HoaDon | None = None


def _vnd(x: Decimal) -> str:
    return f"{x:,.0f}".replace(",", ".")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find(el: ET.Element | None, *path: str) -> ET.Element | None:
    for name in path:
        if el is None:
            return None
        el = next((c for c in el if _local(c.tag) == name), None)
    return el


def _text(el: ET.Element | None, *path: str) -> str:
    found = _find(el, *path)
    return (found.text or "").strip() if found is not None else ""


def _num(s: str) -> Decimal | None:
    if not s:
        return None
    try:
        return Decimal(s.replace(",", ""))
    except InvalidOperation:
        return None


def _date(s: str) -> date | None:
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None


def doc_hoa_don(xml_bytes: bytes, duong_dan: str = "") -> HoaDon:
    root = ET.fromstring(xml_bytes)
    hdon = root if _local(root.tag) == "HDon" else next(
        (e for e in root.iter() if _local(e.tag) == "HDon"), root)
    dl = _find(hdon, "DLHDon")
    tt = _find(dl, "TTChung")
    nd = _find(dl, "NDHDon")
    ttoan = _find(nd, "TToan")
    thue_suat = sorted({(e.text or "").strip() for e in hdon.iter()
                        if _local(e.tag) == "TSuat" and (e.text or "").strip()})
    return HoaDon(
        mau_so=_text(tt, "KHMSHDon"),
        ky_hieu=_text(tt, "KHHDon"),
        so_hd=_text(tt, "SHDon"),
        ngay_lap=_date(_text(tt, "NLap")),
        hinh_thuc_tt=_text(tt, "HTTToan"),
        mst_ban=_text(nd, "NBan", "MST"),
        ten_ban=_text(nd, "NBan", "Ten"),
        mst_mua=_text(nd, "NMua", "MST"),
        ten_mua=_text(nd, "NMua", "Ten"),
        tien_truoc_thue=_num(_text(ttoan, "TgTCThue")),
        tien_thue=_num(_text(ttoan, "TgTThue")),
        tong_tien=_num(_text(ttoan, "TgTTTBSo")),
        ma_cqt=_text(hdon, "MCCQT"),
        thue_suat=thue_suat,
        duong_dan_file=duong_dan,
    )


def doc_thu_muc(thu_muc: Path) -> Iterator[tuple[HoaDon | None, str, str | None]]:
    """Duyệt *.xml và *.zip trong thư mục. Trả về (hóa đơn, đường dẫn, lỗi)."""
    for p in sorted(thu_muc.rglob("*")):
        if p.suffix.lower() == ".xml":
            yield _doc_an_toan(p.read_bytes(), str(p))
        elif p.suffix.lower() == ".zip":
            try:
                with zipfile.ZipFile(p) as z:
                    for name in z.namelist():
                        if name.lower().endswith(".xml"):
                            yield _doc_an_toan(z.read(name), f"{p}!{name}")
            except zipfile.BadZipFile as e:
                yield None, str(p), f"File ZIP hỏng: {e}"


def _doc_an_toan(data: bytes, path: str) -> tuple[HoaDon | None, str, str | None]:
    try:
        hd = doc_hoa_don(data, path)
        if not hd.so_hd:
            return None, path, "Không tìm thấy số hóa đơn (SHDon) – có thể không phải file hóa đơn"
        return hd, path, None
    except ET.ParseError as e:
        return None, path, f"XML lỗi định dạng: {e}"


def kiem_tra(
    hoa_dons: list[HoaDon],
    mst_khach: str,
    chieu: str = "mua_vao",
    tu_ngay: date | None = None,
    den_ngay: date | None = None,
    mst_rui_ro: set[str] | None = None,
) -> list[CanhBao]:
    """Chạy bộ quy tắc trên danh sách hóa đơn của một khách hàng trong một kỳ."""
    mst_rui_ro = mst_rui_ro or set()
    cb: list[CanhBao] = []
    da_thay: dict[tuple, HoaDon] = {}
    for hd in hoa_dons:
        ten = f"HĐ {hd.ky_hieu}-{hd.so_hd} ({hd.ten_ban or hd.mst_ban})"
        mst_doi_chieu = hd.mst_mua if chieu == "mua_vao" else hd.mst_ban
        if mst_doi_chieu and mst_doi_chieu != mst_khach:
            cb.append(CanhBao("R01_SAI_MST", "cao",
                              f"{ten}: MST {'người mua' if chieu == 'mua_vao' else 'người bán'} "
                              f"là {mst_doi_chieu}, không khớp khách hàng {mst_khach}", hd))
        if None not in (hd.tien_truoc_thue, hd.tien_thue, hd.tong_tien):
            lech = abs(hd.tien_truoc_thue + hd.tien_thue - hd.tong_tien)
            if lech > Decimal("10"):
                cb.append(CanhBao("R02_LECH_TONG", "trung_binh",
                                  f"{ten}: tiền trước thuế + thuế lệch tổng thanh toán {_vnd(lech)}đ "
                                  "(kiểm tra chiết khấu/phí khác)", hd))
        httt = hd.hinh_thuc_tt.upper().replace(" ", "")
        if chieu == "mua_vao" and hd.tong_tien is not None and hd.tong_tien >= NGUONG_KHONG_TIEN_MAT:
            if httt in {"TM", "TIỀNMẶT", "TIENMAT"}:
                cb.append(CanhBao("R03_TIEN_MAT", "cao",
                                  f"{ten}: {_vnd(hd.tong_tien)}đ ghi thanh toán tiền mặt – "
                                  "không đủ điều kiện khấu trừ GTGT nếu thực tế trả tiền mặt", hd))
            elif "TM" in httt:
                cb.append(CanhBao("R03_TIEN_MAT", "thap",
                                  f"{ten}: {_vnd(hd.tong_tien)}đ hình thức '{hd.hinh_thuc_tt}' – "
                                  "cần lưu chứng từ chuyển khoản", hd))
        if hd.khoa in da_thay:
            cb.append(CanhBao("R04_TRUNG", "cao", f"{ten}: trùng hóa đơn đã có", hd))
        else:
            da_thay[hd.khoa] = hd
        if hd.ky_hieu[:1] == "C" and not hd.ma_cqt:
            cb.append(CanhBao("R05_THIEU_MA_CQT", "cao",
                              f"{ten}: ký hiệu loại có mã nhưng thiếu mã của CQT (MCCQT)", hd))
        la = [ts for ts in hd.thue_suat if ts.upper() not in THUE_SUAT_HOP_LE]
        if la:
            cb.append(CanhBao("R06_THUE_SUAT", "trung_binh",
                              f"{ten}: thuế suất lạ {', '.join(la)}", hd))
        if hd.ngay_lap and ((tu_ngay and hd.ngay_lap < tu_ngay) or (den_ngay and hd.ngay_lap > den_ngay)):
            cb.append(CanhBao("R07_NGOAI_KY", "thap",
                              f"{ten}: ngày lập {hd.ngay_lap:%d/%m/%Y} ngoài kỳ đang xử lý", hd))
        if hd.mst_ban in mst_rui_ro:
            cb.append(CanhBao("R08_NCC_RUI_RO", "cao",
                              f"{ten}: người bán {hd.mst_ban} nằm trong danh sách rủi ro/ngừng hoạt động", hd))
    return cb


def doc_zip_bytes(data: bytes) -> list[HoaDon]:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return [doc_hoa_don(z.read(n), n) for n in z.namelist() if n.lower().endswith(".xml")]
