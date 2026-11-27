from datetime import date
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

from htc_ops import invoice_xml, tax_calendar
from htc_ops.smartpro_export import tai_mapping, xuat_excel

FIX = Path(__file__).parent / "fixtures"
CFG = Path(__file__).parent.parent / "config" / "smartpro_mapping.yaml"


def test_doc_hoa_don_va_namespace():
    hds = [h for h, _, e in invoice_xml.doc_thu_muc(FIX) if not e]
    assert len(hds) == 2
    h1 = next(h for h in hds if h.so_hd == "123")
    assert h1.mst_ban == "0300000001" and h1.tong_tien == Decimal("8800000")
    assert h1.ngay_lap == date(2026, 11, 5) and h1.ma_cqt and h1.thue_suat == ["10%"]
    h2 = next(h for h in hds if h.so_hd == "45")
    assert h2.mst_mua == "0109999999"  # đọc được dù có namespace


def test_quy_tac():
    hds = [h for h, _, e in invoice_xml.doc_thu_muc(FIX) if not e]
    hds.append(hds[0])  # tạo trùng
    cbs = invoice_xml.kiem_tra(hds, "0101234567", "mua_vao", date(2026, 11, 1), date(2026, 11, 30),
                               mst_rui_ro={"0300000002"})
    ma = {c.ma_quy_tac for c in cbs}
    assert {"R01_SAI_MST", "R02_LECH_TONG", "R03_TIEN_MAT", "R04_TRUNG", "R05_THIEU_MA_CQT",
            "R06_THUE_SUAT", "R07_NGOAI_KY", "R08_NCC_RUI_RO"} <= ma
    tm = [c for c in cbs if c.ma_quy_tac == "R03_TIEN_MAT"]
    assert {c.muc_do for c in tm} == {"cao", "thap"}


def test_lich_thue_quy_4_va_nam():
    kh = [tax_calendar.KhachHang(1, "0101234567", "KH A", "thang", "quy", True, 12, 7)]
    ds = {(c.loai, c.ky): c.han_chot for c in tax_calendar.sinh_cong_viec_thang(kh, 2026, 12)}
    # 20/01/2027 là thứ Tư
    assert ds[("TK_GTGT", "2026-12")] == date(2027, 1, 20)
    # 31/01/2027 là Chủ nhật -> lùi sang thứ Hai 01/02/2027
    assert ds[("TK_TNCN", "2026-Q4")] == date(2027, 2, 1)
    assert ds[("TAM_NOP_TNDN", "2026-Q4")] == date(2027, 2, 1)  # 30/01/2027 là thứ Bảy
    assert ds[("QT_TNDN", "2026")] == date(2027, 3, 31)
    assert ("BHXH", "2026-12") in ds and ("BCTC", "2026") in ds


def test_lich_khong_quy_giua_ky():
    kh = [tax_calendar.KhachHang(1, "x", "KH", "quy", "quy")]
    loai = {c.loai for c in tax_calendar.sinh_cong_viec_thang(kh, 2026, 11)}
    assert loai == {"TAI_HOA_DON"}


def test_ngay_le():
    le = {date(2027, 1, 20)}
    kh = [tax_calendar.KhachHang(1, "x", "KH", "thang", "khong")]
    ds = {c.loai: c.han_chot for c in tax_calendar.sinh_cong_viec_thang(kh, 2026, 12, le)}
    assert ds["TK_GTGT"] == date(2027, 1, 21)


def test_xuat_smartpro(tmp_path):
    hds = [h for h, _, e in invoice_xml.doc_thu_muc(FIX) if not e]
    out = xuat_excel(hds, "mua_vao", tai_mapping(CFG), tmp_path / "mua.xlsx")
    ws = load_workbook(out).active
    assert ws.cell(1, 1).value == "Ngày hóa đơn"
    assert ws.max_row == 3
