"""Ghi dữ liệu vào PostgreSQL (chỉ dùng khi có DATABASE_URL)."""
from __future__ import annotations

import os
from contextlib import contextmanager

from .invoice_xml import CanhBao, HoaDon
from .tax_calendar import CongViec, KhachHang


@contextmanager
def ket_noi():
    import psycopg  # cài trong image worker

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        yield conn


def doc_khach_hang(conn) -> list[KhachHang]:
    rows = conn.execute(
        """SELECT kh.id, kh.mst, kh.ten, kh.ky_ke_khai_gtgt, kh.ky_ke_khai_tncn, kh.co_bhxh,
                  kh.thang_ket_thuc_nam_tc,
                  (SELECT nhan_vien_id FROM phan_cong pc WHERE pc.khach_hang_id = kh.id
                     AND pc.vai_tro = 'chinh' AND pc.den_ngay IS NULL LIMIT 1)
           FROM khach_hang kh WHERE kh.trang_thai = 'dang_phuc_vu'"""
    ).fetchall()
    return [KhachHang(*r) for r in rows]


def ghi_cong_viec(conn, ds: list[CongViec]) -> int:
    n = 0
    for cv in ds:
        cur = conn.execute(
            """INSERT INTO cong_viec (khach_hang_id, nhan_vien_id, loai, ky, tieu_de, han_chot)
               VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (khach_hang_id, loai, ky) WHERE kieu = 'quy_trinh' DO NOTHING""",
            (cv.khach_hang_id, cv.nhan_vien_id, cv.loai, cv.ky, cv.tieu_de, cv.han_chot),
        )
        n += cur.rowcount
    return n


def ghi_hoa_don(conn, khach_hang_id: int, chieu: str, nguon: str, hds: list[HoaDon]) -> dict[tuple, int]:
    ids: dict[tuple, int] = {}
    for h in hds:
        row = conn.execute(
            """INSERT INTO hoa_don (khach_hang_id, chieu, mau_so, ky_hieu, so_hd, ngay_lap, mst_ban, ten_ban,
                   mst_mua, ten_mua, hinh_thuc_tt, tien_truoc_thue, tien_thue, tong_tien, ma_cqt, nguon, duong_dan_file)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT (khach_hang_id, chieu, mst_ban, mau_so, ky_hieu, so_hd)
               DO UPDATE SET ma_cqt = EXCLUDED.ma_cqt, duong_dan_file = EXCLUDED.duong_dan_file
               RETURNING id""",
            (khach_hang_id, chieu, h.mau_so, h.ky_hieu, h.so_hd, h.ngay_lap, h.mst_ban, h.ten_ban,
             h.mst_mua, h.ten_mua, h.hinh_thuc_tt, h.tien_truoc_thue, h.tien_thue, h.tong_tien,
             h.ma_cqt, nguon, h.duong_dan_file),
        ).fetchone()
        ids[h.khoa] = row[0]
    return ids


def ghi_canh_bao(conn, khach_hang_id: int, cbs: list[CanhBao], ids: dict[tuple, int]) -> None:
    for c in cbs:
        conn.execute(
            """INSERT INTO canh_bao (khach_hang_id, hoa_don_id, ma_quy_tac, muc_do, noi_dung) VALUES (%s,%s,%s,%s,%s)
               ON CONFLICT (hoa_don_id, ma_quy_tac) WHERE hoa_don_id IS NOT NULL DO NOTHING""",
            (khach_hang_id, ids.get(c.hoa_don.khoa) if c.hoa_don else None, c.ma_quy_tac, c.muc_do, c.noi_dung),
        )


def ghi_lan_chay(conn, tac_vu: str, trang_thai: str, so_ban_ghi: int = 0,
                 thong_diep: str = "", khach_hang_id: int | None = None) -> None:
    conn.execute(
        """INSERT INTO lan_chay (tac_vu, khach_hang_id, ket_thuc, trang_thai, so_ban_ghi, thong_diep)
           VALUES (%s,%s,now(),%s,%s,%s)""",
        (tac_vu, khach_hang_id, trang_thai, so_ban_ghi, thong_diep),
    )
