"""Dòng lệnh để n8n (hoặc lịch cron) gọi.

  python -m htc_ops.cli sinh-lich --nam 2026 --thang 11
  python -m htc_ops.cli nhap-hoa-don --mst 0101234567 --chieu mua_vao --thu-muc /data/inbox/0101234567 \
        --tu 2026-11-01 --den 2026-11-30 [--ai] [--smartpro /data/out/0101234567_2026-11_mua.xlsx]

Mỗi lệnh in ra JSON tóm tắt (stdout) để n8n đọc và gửi thông báo.
Mã thoát: 0 = thành công, 2 = thành công nhưng có cảnh báo/lỗi file, 1 = lỗi.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from . import invoice_xml, tax_calendar

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


def _ngay_le() -> set[date]:
    raw = os.environ.get("NGAY_LE", "")  # vd: 2027-01-01,2027-02-05,...
    return {date.fromisoformat(s.strip()) for s in raw.split(",") if s.strip()}


def cmd_sinh_lich(a) -> int:
    from . import db

    with db.ket_noi() as conn:
        khs = db.doc_khach_hang(conn)
        ds = tax_calendar.sinh_cong_viec_thang(
            khs, a.nam, a.thang, _ngay_le(),
            bhxh_han_thang_sau=os.environ.get("BHXH_HAN_THANG_SAU", "1") == "1",
        )
        moi = db.ghi_cong_viec(conn, ds)
        db.ghi_lan_chay(conn, "sinh_lich", "thanh_cong", moi, f"Kỳ {a.nam}-{a.thang:02d}: {len(khs)} khách")
    print(json.dumps({"khach_hang": len(khs), "cong_viec_sinh": len(ds), "cong_viec_moi": moi}, ensure_ascii=False))
    return 0


def cmd_nhap_hoa_don(a) -> int:
    hds, loi_file = [], []
    for hd, path, err in invoice_xml.doc_thu_muc(Path(a.thu_muc)):
        if err:
            loi_file.append({"file": path, "loi": err})
        else:
            hds.append(hd)
    tu = date.fromisoformat(a.tu) if a.tu else None
    den = date.fromisoformat(a.den) if a.den else None
    rui_ro = set()
    if a.ds_rui_ro and Path(a.ds_rui_ro).exists():
        rui_ro = {l.strip() for l in Path(a.ds_rui_ro).read_text(encoding="utf-8").splitlines() if l.strip()}
    cbs = invoice_xml.kiem_tra(hds, a.mst, a.chieu, tu, den, rui_ro)

    ket_qua: dict = {
        "mst": a.mst, "chieu": a.chieu, "so_hoa_don": len(hds),
        "tong_tien": str(sum((h.tong_tien or 0) for h in hds)),
        "loi_file": loi_file,
        "canh_bao": [{"ma": c.ma_quy_tac, "muc_do": c.muc_do, "noi_dung": c.noi_dung} for c in cbs],
    }

    if a.ai and hds:
        from .ai_review import danh_gia_ky
        try:
            ket_qua["ai"] = danh_gia_ky(a.ten or a.mst, a.mst, f"{a.tu}..{a.den}", a.chieu, hds, cbs)
        except Exception as e:  # AI lỗi không chặn luồng chính; ghi lại để người xử lý
            ket_qua["ai_loi"] = f"{type(e).__name__}: {e}"

    if a.smartpro and hds:
        from .smartpro_export import tai_mapping, xuat_excel
        mapping = tai_mapping(Path(a.mapping or CONFIG_DIR / "smartpro_mapping.yaml"))
        ket_qua["file_smartpro"] = str(xuat_excel(hds, a.chieu, mapping, Path(a.smartpro)))

    if os.environ.get("DATABASE_URL"):
        from . import db
        with db.ket_noi() as conn:
            row = conn.execute("SELECT id FROM khach_hang WHERE mst = %s", (a.mst,)).fetchone()
            if not row:
                raise SystemExit(f"MST {a.mst} chưa có trong bảng khach_hang")
            ids = db.ghi_hoa_don(conn, row[0], a.chieu, a.nguon, hds)
            db.ghi_canh_bao(conn, row[0], cbs, ids)
            trang_thai = "thieu_du_lieu" if not hds else ("can_nguoi_xu_ly" if loi_file else "thanh_cong")
            db.ghi_lan_chay(conn, "nhap_hoa_don", trang_thai, len(hds),
                            f"{len(cbs)} cảnh báo, {len(loi_file)} file lỗi", row[0])

    print(json.dumps(ket_qua, ensure_ascii=False, indent=2))
    return 2 if (loi_file or any(c.muc_do == "cao" for c in cbs) or not hds) else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="htc_ops")
    sub = p.add_subparsers(dest="lenh", required=True)

    s = sub.add_parser("sinh-lich", help="Sinh công việc theo lịch thuế cho tất cả khách")
    s.add_argument("--nam", type=int, required=True)
    s.add_argument("--thang", type=int, required=True)
    s.set_defaults(func=cmd_sinh_lich)

    n = sub.add_parser("nhap-hoa-don", help="Đọc thư mục XML/ZIP, kiểm tra, (AI), xuất SmartPro")
    n.add_argument("--mst", required=True)
    n.add_argument("--ten")
    n.add_argument("--chieu", choices=["mua_vao", "ban_ra"], default="mua_vao")
    n.add_argument("--thu-muc", required=True)
    n.add_argument("--tu")
    n.add_argument("--den")
    n.add_argument("--nguon", default="tinhoc119")
    n.add_argument("--ds-rui-ro", default=str(CONFIG_DIR / "mst_rui_ro.txt"))
    n.add_argument("--ai", action="store_true", help="Gọi Claude nhận xét kỳ")
    n.add_argument("--smartpro", help="Đường dẫn file Excel xuất cho SmartPro")
    n.add_argument("--mapping")
    n.set_defaults(func=cmd_nhap_hoa_don)

    a = p.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
