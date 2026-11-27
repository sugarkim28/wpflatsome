"""Xuất hóa đơn ra file Excel theo mẫu nhập liệu của SmartPro.

Tên cột và thứ tự cột lấy từ config/smartpro_mapping.yaml. Hãy sửa file đó cho khớp
đúng mẫu Excel "nhập khẩu" mà phiên bản SmartPro của công ty đang dùng. Code không
cố định tên cột nào của SmartPro.
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

import yaml
from openpyxl import Workbook

from .invoice_xml import HoaDon


def tai_mapping(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    for chieu in ("mua_vao", "ban_ra"):
        if not (cfg.get(chieu) or {}).get("cot"):
            raise ValueError(f"smartpro_mapping.yaml thiếu danh sách cột cho '{chieu}'")
    return cfg


def xuat_excel(hoa_dons: list[HoaDon], chieu: str, mapping: dict, out: Path) -> Path:
    cfg = mapping.get(chieu) or mapping
    wb = Workbook()
    ws = wb.active
    ws.title = cfg.get("ten_sheet", "Sheet1")
    cot = cfg["cot"]
    ws.append([c["tieu_de"] for c in cot])
    for hd in hoa_dons:
        d = asdict(hd)
        row = []
        for c in cot:
            if "co_dinh" in c:
                row.append(c["co_dinh"])
                continue
            v = d.get(c["truong"])
            if v is not None and c.get("dinh_dang") == "ngay":
                v = v.strftime(cfg.get("dinh_dang_ngay", "%d/%m/%Y"))
            elif v is not None and c.get("dinh_dang") == "so":
                v = float(v)
            elif isinstance(v, list):
                v = ", ".join(v)
            row.append(v)
        ws.append(row)
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return out
