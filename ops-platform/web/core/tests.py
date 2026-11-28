from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import (CongViec, HopDong, KhachHang, NhanVien, PhanCong, ThanhToan, ThongBaoPhi, VaiTro)
from .permissions import khach_hang_duoc_xem
from .services.billing import cong_no_theo_tuoi, noi_dung_nhac_no, sinh_phi_thang


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("khoi_tao", verbosity=0)

        def nv(ma, vai_tro, truong_nhom=None):
            u = User.objects.create_user(ma.lower(), password="MatKhau@12345")
            return NhanVien.objects.create(user=u, ma_nv=ma, ho_ten=ma, vai_tro=vai_tro, truong_nhom=truong_nhom)

        cls.tn = nv("TN1", VaiTro.TRUONG_NHOM)
        cls.kt1 = nv("KT1", VaiTro.KE_TOAN, cls.tn)
        cls.kt2 = nv("KT2", VaiTro.KE_TOAN)
        cls.ql = nv("QL1", VaiTro.QUAN_LY)
        cls.kh1 = KhachHang.objects.create(mst="0101234567", ten="KH Một")
        cls.kh2 = KhachHang.objects.create(mst="0101234568", ten="KH Hai")
        PhanCong.objects.create(khach_hang=cls.kh1, nhan_vien=cls.kt1)
        PhanCong.objects.create(khach_hang=cls.kh2, nhan_vien=cls.kt2)

    def login(self, nv):
        self.client.force_login(nv.user)


class PhanQuyenTest(Base):
    def test_pham_vi_khach_hang(self):
        self.assertEqual(list(khach_hang_duoc_xem(self.kt1.user)), [self.kh1])
        self.assertEqual(list(khach_hang_duoc_xem(self.tn.user)), [self.kh1])  # khách của thành viên nhóm
        self.assertEqual(khach_hang_duoc_xem(self.ql.user).count(), 2)

    def test_nghi_viec_khoa_tai_khoan_va_nhom(self):
        self.assertTrue(self.kt1.user.groups.filter(name="Kế toán").exists())
        self.kt2.dang_lam = False
        self.kt2.save()
        self.kt2.user.refresh_from_db()
        self.assertFalse(self.kt2.user.is_active)

    def test_ke_toan_khong_xem_duoc_khach_nguoi_khac(self):
        self.login(self.kt1)
        r = self.client.get(reverse("admin:core_khachhang_changelist"))
        self.assertContains(r, "KH Một")
        self.assertNotContains(r, "KH Hai")
        r = self.client.get(reverse("admin:core_khachhang_change", args=[self.kh2.id]))
        self.assertNotEqual(r.status_code, 200)

    def test_ke_toan_khong_vao_cong_no(self):
        self.login(self.kt1)
        self.assertEqual(self.client.get(reverse("cong_no")).status_code, 403)
        self.login(self.ql)
        self.assertEqual(self.client.get(reverse("cong_no")).status_code, 200)


class DuyetCongViecTest(Base):
    def setUp(self):
        self.cv = CongViec.objects.create(kieu="quy_trinh", khach_hang=self.kh1, nhan_vien=self.kt1, loai="TK_GTGT", ky="2026-11",
                                          tieu_de="GTGT 11/2026", han_chot=date(2026, 12, 21))

    def _post(self, trang_thai):
        url = reverse("admin:core_congviec_change", args=[self.cv.id])
        self.client.get(url)  # tạo checklist từ mẫu khi mở lần đầu
        items = list(self.cv.checklist.all())
        data = {"khach_hang": self.kh1.id, "nhan_vien": self.kt1.id, "loai": "TK_GTGT", "ky": "2026-11",
                "tieu_de": "GTGT 11/2026", "han_chot": "2026-12-21", "trang_thai": trang_thai, "ghi_chu": "",
                "kieu": "quy_trinh", "uu_tien": 2, "mo_ta": "",
                "checklist-TOTAL_FORMS": len(items), "checklist-INITIAL_FORMS": len(items),
                "checklist-MIN_NUM_FORMS": 0, "checklist-MAX_NUM_FORMS": 1000}
        for i, it in enumerate(items):
            data.update({f"checklist-{i}-id": it.id, f"checklist-{i}-cong_viec": self.cv.id,
                         f"checklist-{i}-thu_tu": it.thu_tu, f"checklist-{i}-noi_dung": it.noi_dung,
                         f"checklist-{i}-xong": "on"})
        return self.client.post(url, data)

    def test_checklist_tu_mau(self):
        self.login(self.kt1)
        self.client.get(reverse("admin:core_congviec_change", args=[self.cv.id]))
        self.assertEqual(self.cv.checklist.count(), 7)

    def test_ke_toan_khong_tu_hoan_thanh(self):
        self.login(self.kt1)
        r = self._post("hoan_thanh")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "cần trưởng nhóm duyệt")
        self.cv.refresh_from_db()
        self.assertNotEqual(self.cv.trang_thai, "hoan_thanh")
        self.assertEqual(self._post("cho_duyet").status_code, 302)

    def test_truong_nhom_duyet(self):
        self.login(self.tn)
        self.assertEqual(self._post("hoan_thanh").status_code, 302)
        self.cv.refresh_from_db()
        self.assertEqual(self.cv.trang_thai, "hoan_thanh")
        self.assertEqual(self.cv.nguoi_duyet, self.tn)
        self.assertIsNotNone(self.cv.hoan_thanh_luc)

    def test_checklist_chua_xong_khong_hoan_thanh(self):
        from .models import MauQuyTrinh
        MauQuyTrinh.objects.filter(loai="TK_GTGT").update(can_duyet=False)
        self.login(self.kt1)
        self.client.get(reverse("admin:core_congviec_change", args=[self.cv.id]))
        self.cv.checklist.update(xong=False)
        url = reverse("admin:core_congviec_change", args=[self.cv.id])
        items = list(self.cv.checklist.all())
        data = {"khach_hang": self.kh1.id, "nhan_vien": self.kt1.id, "loai": "TK_GTGT", "ky": "2026-11",
                "tieu_de": "GTGT 11/2026", "han_chot": "2026-12-21", "trang_thai": "hoan_thanh", "ghi_chu": "",
                "kieu": "quy_trinh", "uu_tien": 2, "mo_ta": "",
                "checklist-TOTAL_FORMS": len(items), "checklist-INITIAL_FORMS": len(items),
                "checklist-MIN_NUM_FORMS": 0, "checklist-MAX_NUM_FORMS": 1000}
        for i, it in enumerate(items):
            data.update({f"checklist-{i}-id": it.id, f"checklist-{i}-cong_viec": self.cv.id,
                         f"checklist-{i}-thu_tu": it.thu_tu, f"checklist-{i}-noi_dung": it.noi_dung})
        self.client.post(url, data)
        self.cv.refresh_from_db()
        self.assertEqual(self.cv.trang_thai, "dang_lam")
        # tick đủ thì hoàn thành được (không cần duyệt)
        self.assertEqual(self._post("hoan_thanh").status_code, 302)
        self.cv.refresh_from_db()
        self.assertEqual(self.cv.trang_thai, "hoan_thanh")

    def test_trang_viec_cua_toi(self):
        self.login(self.kt1)
        r = self.client.get(reverse("viec_cua_toi"))
        self.assertContains(r, "GTGT 11/2026")


class ThuPhiTest(Base):
    def setUp(self):
        self.hd_thang = HopDong.objects.create(khach_hang=self.kh1, so_hop_dong="HD01", goi_dich_vu="Trọn gói",
                                               ngay_ky=date(2026, 1, 1), tu_ngay=date(2026, 1, 1),
                                               phi_thang=Decimal(2_000_000))
        self.hd_quy = HopDong.objects.create(khach_hang=self.kh2, so_hop_dong="HD02", goi_dich_vu="Báo cáo thuế",
                                             ngay_ky=date(2026, 3, 1), tu_ngay=date(2026, 3, 1),
                                             phi_thang=Decimal(1_000_000), chu_ky_thu="quy")
        HopDong.objects.create(khach_hang=self.kh2, so_hop_dong="HD03", goi_dich_vu="Cũ", ngay_ky=date(2025, 1, 1),
                               tu_ngay=date(2025, 1, 1), den_ngay=date(2025, 12, 31), phi_thang=Decimal(500_000))

    def test_sinh_phi_khong_trung(self):
        self.assertEqual(sinh_phi_thang(2026, 10), (2, 0))  # tháng + đầu quý; HĐ03 đã hết hạn
        self.assertEqual(sinh_phi_thang(2026, 10), (0, 2))
        q = ThongBaoPhi.objects.get(hop_dong=self.hd_quy)
        self.assertEqual((q.ky, q.so_tien, q.han_thanh_toan), ("2026-Q4", 3_000_000, date(2026, 10, 10)))
        self.assertEqual(sinh_phi_thang(2026, 11), (1, 0))  # giữa quý: chỉ HĐ tháng

    def test_thanh_toan_va_tuoi_no(self):
        sinh_phi_thang(2026, 8)
        sinh_phi_thang(2026, 10)
        t8 = ThongBaoPhi.objects.get(hop_dong=self.hd_thang, ky="2026-08")
        ThanhToan.objects.create(thong_bao_phi=t8, ngay=date(2026, 8, 15), so_tien=Decimal(500_000))
        t8.refresh_from_db()
        self.assertEqual(t8.trang_thai, "mot_phan")
        t10 = ThongBaoPhi.objects.get(hop_dong=self.hd_thang, ky="2026-10")
        ThanhToan.objects.create(thong_bao_phi=t10, ngay=date(2026, 10, 5), so_tien=Decimal(2_000_000))
        t10.refresh_from_db()
        self.assertEqual(t10.trang_thai, "da_thu")

        ds = {c.mst: c for c in cong_no_theo_tuoi(date(2026, 11, 27))}
        kh1 = ds["0101234567"]
        self.assertEqual(kh1.tong, 1_500_000)               # chỉ còn nợ kỳ 08
        self.assertEqual(kh1.theo_tuoi["tren_90"], 1_500_000)  # hạn 10/08 -> quá hạn 109 ngày
        self.assertIn("1.500.000 đồng", noi_dung_nhac_no(kh1))

    def test_bao_cao_cong_no_hien_thi(self):
        sinh_phi_thang(2026, 10)
        self.login(self.ql)
        r = self.client.get(reverse("cong_no") + f"?den_ngay=2026-11-27&nhac={self.kh1.id}")
        self.assertContains(r, "KH Một")
        self.assertContains(r, "Nội dung nhắc nợ")


class NhapDuLieuTest(TestCase):
    def test_nhap_csv(self):
        import tempfile, os
        from django.core.management.base import CommandError
        d = tempfile.mkdtemp()
        def f(name, text):
            p = os.path.join(d, name); open(p, "w", encoding="utf-8").write(text); return p
        call_command("nhap_du_lieu", "nhan_vien", f("nv.csv",
            "ma_nv,ho_ten,email,vai_tro,ma_truong_nhom,ten_dang_nhap\nTN1,Trưởng nhóm,tn@x.vn,truong_nhom,,tn1\n"
            "KT1,Kế toán 1,kt1@x.vn,ke_toan,TN1,kt1\n"), verbosity=0)
        self.assertEqual(NhanVien.objects.get(ma_nv="KT1").truong_nhom.ma_nv, "TN1")
        self.assertTrue(User.objects.get(username="kt1").is_staff)
        call_command("nhap_du_lieu", "khach_hang", f("kh.csv",
            "mst,ten,ky_ke_khai_gtgt,co_bhxh\n0101234567,KH A,thang,có\n0101234568,KH B,quy,\n"), verbosity=0)
        call_command("nhap_du_lieu", "phan_cong", f("pc.csv", "mst,ma_nv,vai_tro\n0101234567,KT1,chinh\n"), verbosity=0)
        self.assertTrue(KhachHang.objects.get(mst="0101234567").co_bhxh)
        self.assertEqual(PhanCong.objects.count(), 1)
        # Dòng lỗi -> không lưu gì cả
        with self.assertRaises(CommandError):
            call_command("nhap_du_lieu", "khach_hang", f("loi.csv", "mst,ten\n0109999999,OK\n12345,Sai MST\n"),
                         verbosity=0)
        self.assertFalse(KhachHang.objects.filter(mst="0109999999").exists())


class LoaiVaUuTienTest(Base):
    def _them(self, **kw):
        data = {"kieu": "thuong", "uu_tien": 2, "tieu_de": "Việc", "mo_ta": "", "khach_hang": "",
                "nhan_vien": self.kt1.id, "han_chot": "2026-12-15", "trang_thai": "moi", "loai": "", "ky": "",
                "ghi_chu": "", "checklist-TOTAL_FORMS": 0, "checklist-INITIAL_FORMS": 0,
                "checklist-MIN_NUM_FORMS": 0, "checklist-MAX_NUM_FORMS": 1000}
        data.update(kw)
        return self.client.post(reverse("admin:core_congviec_add"), data)

    def test_khan_cap_luon_dung_dau_sau_do_theo_han(self):
        CongViec.objects.create(kieu="thuong", nhan_vien=self.kt1, tieu_de="Thường hạn sớm", han_chot=date(2026, 12, 1))
        CongViec.objects.create(kieu="thuong", nhan_vien=self.kt1, tieu_de="Khẩn cấp hạn muộn",
                                han_chot=date(2026, 12, 30), uu_tien=CongViec.UuTien.KHAN_CAP)
        CongViec.objects.create(kieu="thuong", nhan_vien=self.kt1, tieu_de="Thường hạn muộn", han_chot=date(2026, 12, 20))
        self.assertEqual([c.tieu_de for c in CongViec.objects.filter(nhan_vien=self.kt1)],
                         ["Khẩn cấp hạn muộn", "Thường hạn sớm", "Thường hạn muộn"])
        self.login(self.kt1)
        r = self.client.get(reverse("viec_cua_toi"))
        self.assertContains(r, "Khẩn cấp / Gấp – làm trước (1)")

    def test_giao_viec_thuong_noi_bo(self):
        self.login(self.tn)
        r = self._them(tieu_de="Chuẩn bị hồ sơ thanh tra", uu_tien=1)
        self.assertEqual(r.status_code, 302, r.content[:3000])
        cv = CongViec.objects.get(tieu_de="Chuẩn bị hồ sơ thanh tra")
        self.assertEqual((cv.kieu, cv.uu_tien, cv.nguoi_giao, cv.loai), ("thuong", 1, self.tn, "KHAC"))
        self.assertEqual(cv.checklist.count(), 0)
        # Người được giao thấy, kế toán khác không thấy
        self.login(self.kt1)
        self.assertContains(self.client.get(reverse("viec_cua_toi")), "Chuẩn bị hồ sơ thanh tra")
        self.login(self.kt2)
        self.assertNotContains(self.client.get(reverse("admin:core_congviec_changelist")), "Chuẩn bị hồ sơ thanh tra")
        # Việc thường không cần duyệt: kế toán tự hoàn thành
        self.login(self.kt1)
        url = reverse("admin:core_congviec_change", args=[cv.id])
        data = {"kieu": "thuong", "uu_tien": 1, "tieu_de": cv.tieu_de, "mo_ta": "", "khach_hang": "",
                "nhan_vien": self.kt1.id, "han_chot": "2026-12-15", "trang_thai": "hoan_thanh", "loai": "KHAC",
                "ky": "", "ghi_chu": "", "checklist-TOTAL_FORMS": 0, "checklist-INITIAL_FORMS": 0,
                "checklist-MIN_NUM_FORMS": 0, "checklist-MAX_NUM_FORMS": 1000}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        cv.refresh_from_db()
        self.assertEqual(cv.trang_thai, "hoan_thanh")

    def test_nhieu_viec_thuong_cung_khach_khong_bi_trung(self):
        self.login(self.kt1)
        for t in ("Gọi khách xin bảng lương", "Gửi lại hóa đơn"):
            self.assertEqual(self._them(tieu_de=t, khach_hang=self.kh1.id).status_code, 302)
        self.assertEqual(CongViec.objects.filter(khach_hang=self.kh1, kieu="thuong").count(), 2)

    def test_viec_quy_trinh_phai_co_mau_va_ky(self):
        self.login(self.tn)
        r = self._them(kieu="quy_trinh", khach_hang=self.kh1.id, loai="KHONG_CO", ky="")
        self.assertContains(r, "phải chọn một mẫu quy trình")
        self.assertContains(r, "cần ghi kỳ")
        r = self._them(kieu="quy_trinh", khach_hang=self.kh1.id, loai="BCTC", ky="2026", tieu_de="BCTC 2026")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(CongViec.objects.get(tieu_de="BCTC 2026").checklist.count(), 5)

    def test_thao_tac_nang_khan_cap(self):
        cv = CongViec.objects.create(kieu="thuong", khach_hang=self.kh1, nhan_vien=self.kt1, tieu_de="X",
                                     han_chot=date(2026, 12, 9))
        self.login(self.tn)
        self.client.post(reverse("admin:core_congviec_changelist"),
                         {"action": "danh_dau_khan_cap", "_selected_action": [cv.id]})
        cv.refresh_from_db()
        self.assertEqual(cv.uu_tien, CongViec.UuTien.KHAN_CAP)


class DanhSachSuaNhanhTest(Base):
    def test_sua_nhanh_trang_thai_tren_danh_sach_van_kiem_tra_duyet(self):
        cv = CongViec.objects.create(kieu="quy_trinh", khach_hang=self.kh1, nhan_vien=self.kt1, loai="TK_GTGT",
                                     ky="2026-11", tieu_de="GTGT", han_chot=date(2026, 12, 21))
        self.login(self.kt1)
        url = reverse("admin:core_congviec_changelist")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post(url, {"form-TOTAL_FORMS": 1, "form-INITIAL_FORMS": 1, "form-MIN_NUM_FORMS": 0,
                               "form-MAX_NUM_FORMS": 1000, "form-0-id": cv.id, "form-0-trang_thai": "hoan_thanh",
                               "_save": "Lưu"})
        cv.refresh_from_db()
        self.assertNotEqual(cv.trang_thai, "hoan_thanh")
