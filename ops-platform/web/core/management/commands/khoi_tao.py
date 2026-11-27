"""Tạo nhóm quyền theo vai trò và các mẫu quy trình mặc định. Chạy lại an toàn."""
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from core.models import BuocMau, MauQuyTrinh, VaiTro

M = "core"


def quyen(*specs):
    """'view:congviec' -> Permission. 'all:congviec' = view+add+change+delete."""
    ds = []
    for s in specs:
        hanh_dong, model = s.split(":")
        acts = ["view", "add", "change", "delete"] if hanh_dong == "all" else hanh_dong.split("+")
        ds += [f"{a}_{model}" for a in acts]
    return Permission.objects.filter(content_type__app_label=M, codename__in=ds)


QUYEN_THEO_VAI_TRO = {
    VaiTro.KE_TOAN: ["view+change:khachhang", "view:phancong", "view+add+change:congviec", "all:checklistitem",
                     "view:hoadon", "view+change:canhbao", "view:lanchay", "view:mauquytrinh", "view:buocmau",
                     "view:nhanvien"],
    VaiTro.TRUONG_NHOM: ["view+change:khachhang", "all:phancong", "all:congviec", "all:checklistitem", "view:hoadon",
                         "view+change:canhbao", "view:lanchay", "view:mauquytrinh", "view:buocmau", "view:nhanvien",
                         "view:hopdong", "view:thongbaophi", "view:thanhtoan"],
    VaiTro.SALE: ["view+add+change:khachhang", "all:hopdong", "view+add+change:thongbaophi", "view+add:thanhtoan",
                  "view:nhanvien"],
    VaiTro.QUAN_LY: ["all:khachhang", "all:phancong", "all:congviec", "all:checklistitem", "view:hoadon",
                     "all:canhbao", "view:lanchay", "all:mauquytrinh", "all:buocmau", "all:nhanvien", "all:phongban",
                     "all:hopdong", "all:thongbaophi", "all:thanhtoan"],
}

MAU = {
    "TK_GTGT": ("Lập tờ khai GTGT", True, ["Tải đủ hóa đơn mua vào/bán ra trong kỳ", "Xử lý cảnh báo hóa đơn",
                                          "Nhập/đối chiếu SmartPro", "Lập tờ khai, kiểm tra chỉ tiêu",
                                          "Trưởng nhóm soát xét", "Nộp tờ khai & lưu thông báo chấp nhận",
                                          "Gửi khách số thuế phải nộp"]),
    "TK_TNCN": ("Lập tờ khai TNCN", True, ["Nhận bảng lương từ khách", "Tính thuế TNCN",
                                          "Lập & nộp tờ khai", "Lưu thông báo chấp nhận"]),
    "TAM_NOP_TNDN": ("Tạm nộp TNDN quý", False, ["Ước tính lợi nhuận quý", "Báo khách số tạm nộp",
                                                 "Lưu giấy nộp tiền"]),
    "TAI_HOA_DON": ("Tải & đối chiếu hóa đơn", False, ["Kiểm tra số lượng hóa đơn đã tải", "Xử lý cảnh báo",
                                                        "Nhập SmartPro"]),
    "BHXH": ("Đóng BHXH", False, ["Cập nhật tăng/giảm lao động", "Đối chiếu số phải đóng", "Báo khách nộp tiền"]),
    "BCTC": ("Báo cáo tài chính năm", True, ["Khóa sổ, kết chuyển", "Lập BCTC", "Trưởng nhóm soát xét",
                                            "Khách ký duyệt", "Nộp BCTC"]),
    "QT_TNDN": ("Quyết toán TNDN", True, ["Rà soát chi phí không được trừ", "Lập tờ khai quyết toán",
                                         "Trưởng nhóm soát xét", "Nộp & lưu thông báo"]),
    "QT_TNCN": ("Quyết toán TNCN", True, ["Tổng hợp thu nhập cả năm", "Lập tờ khai quyết toán",
                                         "Nộp & lưu thông báo"]),
}


class Command(BaseCommand):
    help = "Khởi tạo nhóm quyền theo vai trò và mẫu quy trình mặc định"

    def handle(self, *args, **kw):
        ten = dict(VaiTro.choices)
        for vai_tro, specs in QUYEN_THEO_VAI_TRO.items():
            g, _ = Group.objects.get_or_create(name=ten[vai_tro])
            g.permissions.set(quyen(*specs))
        g, _ = Group.objects.get_or_create(name=ten[VaiTro.ADMIN])
        g.permissions.set(Permission.objects.all())
        so_mau = 0
        for loai, (ten_qt, can_duyet, buoc) in MAU.items():
            mau, created = MauQuyTrinh.objects.get_or_create(loai=loai, defaults={"ten": ten_qt, "can_duyet": can_duyet})
            if created:
                BuocMau.objects.bulk_create(BuocMau(mau=mau, thu_tu=i, noi_dung=b) for i, b in enumerate(buoc, 1))
                so_mau += 1
        self.stdout.write(f"Đã cập nhật {len(ten)} nhóm quyền, tạo {so_mau} mẫu quy trình mới.")
