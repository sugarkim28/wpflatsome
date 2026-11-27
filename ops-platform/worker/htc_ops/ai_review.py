"""Lớp AI: Claude đọc kết quả kiểm tra hóa đơn của một khách/kỳ và viết nhận xét cho kế toán.

Claude KHÔNG quyết định thay kế toán. Kết quả được ghi thành cảnh báo/việc cần làm để người duyệt.
Chỉ gửi dữ liệu cần thiết (số liệu hóa đơn, không gửi mật khẩu hay thông tin cá nhân không cần thiết).
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict

import anthropic

from .invoice_xml import CanhBao, HoaDon

MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")

SYSTEM = (
    "Bạn là trợ lý soát xét hóa đơn cho kế toán viên của một công ty dịch vụ kế toán – thuế tại Việt Nam. "
    "Bạn nhận tổng hợp hóa đơn của một khách hàng trong một kỳ và danh sách cảnh báo do bộ quy tắc tự động sinh ra. "
    "Hãy: (1) đánh giá mức độ rủi ro chung của kỳ; (2) gom các cảnh báo cùng nguyên nhân; "
    "(3) chỉ ra điểm bất thường mà quy tắc có thể bỏ sót (vd nhà cung cấp mới có giá trị lớn, hóa đơn dồn cuối kỳ, "
    "ngành hàng không khớp hoạt động của khách); (4) liệt kê việc kế toán cần làm, cụ thể và ngắn gọn. "
    "Chỉ dựa trên dữ liệu được cung cấp; nếu cần thêm thông tin thì nói rõ. Viết tiếng Việt."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "muc_do_rui_ro": {"type": "string", "enum": ["thap", "trung_binh", "cao"]},
        "tom_tat": {"type": "string"},
        "bat_thuong_bo_sung": {"type": "array", "items": {"type": "string"}},
        "viec_can_lam": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "noi_dung": {"type": "string"},
                    "uu_tien": {"type": "string", "enum": ["thap", "trung_binh", "cao"]},
                },
                "required": ["noi_dung", "uu_tien"],
                "additionalProperties": False,
            },
        },
        "thu_nhac_khach": {"type": "string", "description": "Nội dung nhắc khách bổ sung chứng từ, rỗng nếu không cần"},
    },
    "required": ["muc_do_rui_ro", "tom_tat", "bat_thuong_bo_sung", "viec_can_lam", "thu_nhac_khach"],
    "additionalProperties": False,
}


def _tom_tat_hoa_don(hds: list[HoaDon], gioi_han: int = 300) -> list[dict]:
    # Sắp theo giá trị giảm dần để phần quan trọng luôn nằm trong giới hạn gửi đi.
    hds = sorted(hds, key=lambda h: h.tong_tien or 0, reverse=True)
    return [
        {k: (str(v) if v is not None else None) for k, v in asdict(h).items() if k != "duong_dan_file"}
        for h in hds[:gioi_han]
    ]


def danh_gia_ky(
    ten_khach: str, mst: str, ky: str, chieu: str,
    hoa_dons: list[HoaDon], canh_baos: list[CanhBao],
    client: anthropic.Anthropic | None = None,
) -> dict:
    client = client or anthropic.Anthropic()
    payload = {
        "khach_hang": {"ten": ten_khach, "mst": mst},
        "ky": ky,
        "chieu": chieu,
        "so_hoa_don": len(hoa_dons),
        "tong_gia_tri": str(sum((h.tong_tien or 0) for h in hoa_dons)),
        "hoa_don_lon_nhat": _tom_tat_hoa_don(hoa_dons),
        "canh_bao_quy_tac": [
            {"ma": c.ma_quy_tac, "muc_do": c.muc_do, "noi_dung": c.noi_dung} for c in canh_baos
        ],
    }
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM,
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude từ chối xử lý yêu cầu này – chuyển kế toán xem thủ công")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Phản hồi bị cắt do vượt max_tokens – giảm số hóa đơn gửi đi")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)
