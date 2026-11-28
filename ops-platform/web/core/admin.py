from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils import timezone

from . import models as m
from .templatetags.htc import vnd
from .permissions import duoc_duyet, khach_hang_duoc_xem, nhan_vien_cua, xem_toan_bo

admin.site.site_header = "HTC Ops – Quản lý dịch vụ kế toán"
admin.site.site_title = "HTC Ops"
admin.site.index_title = "Danh mục quản lý"
admin.site.index_template = "admin/htc_index.html"


def _vnd(x):
    return f"{vnd(x)} đ"


class TheoKhachHangMixin:
    """Lọc dữ liệu theo khách hàng người dùng được xem; giới hạn ô chọn khách hàng."""
    duong_dan_kh = "khach_hang"

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if xem_toan_bo(request.user):
            return qs
        return qs.filter(**{f"{self.duong_dan_kh}__in": khach_hang_duoc_xem(request.user)})

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "khach_hang":
            kwargs["queryset"] = khach_hang_duoc_xem(request.user)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


# ------------------------------------------------------------------ Nhân sự

@admin.register(m.PhongBan)
class PhongBanAdmin(admin.ModelAdmin):
    search_fields = ["ten"]


@admin.register(m.NhanVien)
class NhanVienAdmin(admin.ModelAdmin):
    list_display = ["ma_nv", "ho_ten", "vai_tro", "phong_ban", "truong_nhom", "dang_lam", "so_khach"]
    list_filter = ["vai_tro", "phong_ban", "dang_lam"]
    search_fields = ["ma_nv", "ho_ten", "email"]
    autocomplete_fields = ["user", "truong_nhom"]

    @admin.display(description="Số khách đang phụ trách")
    def so_khach(self, obj):
        return obj.phan_cong.filter(den_ngay__isnull=True).values("khach_hang").distinct().count()


# ------------------------------------------------------------------ Khách hàng

class PhanCongInline(admin.TabularInline):
    model = m.PhanCong
    extra = 0
    autocomplete_fields = ["nhan_vien"]


class HopDongInline(admin.TabularInline):
    model = m.HopDong
    extra = 0
    fields = ["so_hop_dong", "goi_dich_vu", "tu_ngay", "den_ngay", "phi_thang", "chu_ky_thu", "trang_thai"]
    show_change_link = True


@admin.register(m.KhachHang)
class KhachHangAdmin(TheoKhachHangMixin, admin.ModelAdmin):
    duong_dan_kh = "id"
    list_display = ["mst", "ten", "goi_dich_vu", "ky_ke_khai_gtgt", "co_bhxh", "trang_thai", "co_uy_quyen",
                    "ke_toan_chinh"]
    list_filter = ["trang_thai", "ky_ke_khai_gtgt", "co_bhxh", "co_uy_quyen", "phan_cong__nhan_vien"]
    search_fields = ["mst", "ten", "nguoi_lien_he"]
    inlines = [PhanCongInline, HopDongInline]
    fieldsets = [
        ("Thông tin doanh nghiệp", {"fields": ["mst", "ten", "dia_chi", "nguoi_lien_he", "email_lien_he", "zalo"]}),
        ("Dịch vụ", {"fields": ["goi_dich_vu", "ngay_bat_dau", "trang_thai", "co_uy_quyen", "ma_smartpro"]}),
        ("Cấu hình kê khai", {"fields": ["ky_ke_khai_gtgt", "ky_ke_khai_tncn", "co_bhxh", "thang_ket_thuc_nam_tc"]}),
        ("Kho mật khẩu (chỉ lưu tên mục, không lưu mật khẩu)",
         {"classes": ["collapse"], "fields": ["vault_item_hddt", "vault_item_thue", "vault_item_bhxh"]}),
        ("Khác", {"fields": ["ghi_chu"]}),
    ]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if xem_toan_bo(request.user):
            return qs
        return qs.filter(id__in=khach_hang_duoc_xem(request.user))

    @admin.display(description="Kế toán chính")
    def ke_toan_chinh(self, obj):
        pc = obj.phan_cong.filter(vai_tro="chinh", den_ngay__isnull=True).select_related("nhan_vien").first()
        return pc.nhan_vien.ho_ten if pc else "—"

    def get_inlines(self, request, obj):
        # Kế toán không xem/sửa hợp đồng – phí ở màn hình khách hàng
        if not (xem_toan_bo(request.user) or duoc_duyet(request.user)):
            return [PhanCongInline]
        return super().get_inlines(request, obj)


# ------------------------------------------------------------------ Quy trình & công việc

class BuocMauInline(admin.TabularInline):
    model = m.BuocMau
    extra = 1


@admin.register(m.MauQuyTrinh)
class MauQuyTrinhAdmin(admin.ModelAdmin):
    list_display = ["loai", "ten", "can_duyet"]
    inlines = [BuocMauInline]


class ChecklistInline(admin.TabularInline):
    model = m.ChecklistItem
    extra = 0
    fields = ["thu_tu", "noi_dung", "xong"]


class CongViecForm(forms.ModelForm):
    class Meta:
        model = m.CongViec
        fields = "__all__"
        widgets = {
            "tieu_de": forms.TextInput(attrs={"size": 80}),
            "ky": forms.TextInput(attrs={"size": 12, "placeholder": "2026-11"}),
            "mo_ta": forms.Textarea(attrs={"rows": 4, "cols": 80}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "loai" in self.fields:
            ds = [("", "— Không áp dụng (việc thường) —")] + [
                (q.loai, f"{q.loai} – {q.ten}") for q in m.MauQuyTrinh.objects.order_by("loai")]
            hien_tai = self.initial.get("loai") or getattr(self.instance, "loai", "")
            if hien_tai and hien_tai not in dict(ds):
                ds.append((hien_tai, hien_tai))  # vd KHAC của việc thường cũ
            self.fields["loai"].widget = forms.Select(choices=ds)

    def clean(self):
        data = super().clean()
        user = self.request.user
        kieu = data.get("kieu") or self.instance.kieu
        if kieu == m.CongViec.Kieu.QUY_TRINH:
            loai = data.get("loai") or self.instance.loai
            if "loai" in self.fields and not m.MauQuyTrinh.objects.filter(loai=loai).exists():
                self.add_error("loai", "Công việc quy trình phải chọn một mẫu quy trình đã có "
                                       f"({', '.join(m.MauQuyTrinh.objects.values_list('loai', flat=True))}).")
            if "ky" in self.fields and not (data.get("ky") or self.instance.ky):
                self.add_error("ky", "Công việc quy trình cần ghi kỳ (vd 2026-11).")
        if data.get("trang_thai") == m.CongViec.TrangThai.HOAN_THANH and kieu == m.CongViec.Kieu.QUY_TRINH:
            loai = data.get("loai") or self.instance.loai
            mau = m.MauQuyTrinh.objects.filter(loai=loai).first()
            if mau and mau.can_duyet and not duoc_duyet(user):
                raise ValidationError("Việc này cần trưởng nhóm duyệt. Hãy chuyển sang trạng thái 'Chờ duyệt'.")
        return data


@admin.register(m.CongViec)
class CongViecAdmin(TheoKhachHangMixin, admin.ModelAdmin):
    form = CongViecForm
    list_display = ["muc_uu_tien", "tieu_de", "kieu_ngan", "ten_khach", "nguoi_lam", "han", "trang_thai", "tien_do",
                    "con_lai"]
    list_display_links = ["tieu_de"]
    list_select_related = ["khach_hang", "nhan_vien"]
    list_filter = ["uu_tien", "kieu", "trang_thai", "loai", "ky", "nhan_vien", "han_chot"]
    list_editable = ["trang_thai"]
    search_fields = ["tieu_de", "mo_ta", "khach_hang__mst", "khach_hang__ten"]
    date_hierarchy = "han_chot"
    autocomplete_fields = ["khach_hang", "nhan_vien"]
    readonly_fields = ["tao_luc", "hoan_thanh_luc", "nguoi_duyet", "nguoi_giao", "nguon"]
    fieldsets = [
        (None, {"fields": ["kieu", "uu_tien", "tieu_de", "mo_ta", "khach_hang", "nhan_vien", "han_chot",
                           "trang_thai"]}),
        ("Công việc quy trình", {"fields": ["loai", "ky"], "classes": ["quy-trinh"],
                                 "description": "Chọn mẫu để hệ thống tự tạo checklist và bước duyệt."}),
        ("Theo dõi", {"classes": ["collapse"],
                      "fields": ["ghi_chu", "nguoi_giao", "nguoi_duyet", "nguon", "tao_luc", "hoan_thanh_luc"]}),
    ]
    inlines = [ChecklistInline]

    class Media:
        js = ["core/cong_viec.js"]
        css = {"all": ["core/cong_viec.css"]}

    actions = ["danh_dau_khan_cap", "ve_muc_thuong", "tao_checklist", "chuyen_cho_duyet", "duyet_hoan_thanh"]

    def get_queryset(self, request):
        qs = admin.ModelAdmin.get_queryset(self, request)
        if xem_toan_bo(request.user):
            return qs
        nv = nhan_vien_cua(request.user)
        # Việc của khách mình phụ trách + việc giao cho mình / do mình giao (kể cả việc nội bộ không gắn khách)
        from django.db.models import Q
        return qs.filter(Q(khach_hang__in=khach_hang_duoc_xem(request.user)) | Q(nhan_vien=nv) | Q(nguoi_giao=nv)
                         if nv else Q(pk__in=[])).distinct()

    @admin.display(description="Ưu tiên", ordering="uu_tien")
    def muc_uu_tien(self, obj):
        from django.utils.html import format_html
        if obj.uu_tien == m.CongViec.UuTien.KHAN_CAP:
            return format_html('<b style="color:#fff;background:#ba2121;padding:2px 8px;border-radius:10px">'
                               'Khẩn cấp</b>')
        return "Thường"

    @admin.display(description="Loại", ordering="kieu")
    def kieu_ngan(self, obj):
        return "Quy trình" if obj.kieu == m.CongViec.Kieu.QUY_TRINH else "Thường"

    @admin.display(description="Khách hàng", ordering="khach_hang__ten")
    def ten_khach(self, obj):
        return obj.khach_hang.ten if obj.khach_hang else "(nội bộ)"

    @admin.display(description="Người làm", ordering="nhan_vien__ho_ten")
    def nguoi_lam(self, obj):
        return obj.nhan_vien.ho_ten if obj.nhan_vien else "—"

    @admin.display(description="Hạn", ordering="han_chot")
    def han(self, obj):
        return obj.han_chot.strftime("%d/%m/%Y")

    @admin.action(description="🔥 Đánh dấu khẩn cấp / gấp")
    def danh_dau_khan_cap(self, request, queryset):
        n = queryset.update(uu_tien=m.CongViec.UuTien.KHAN_CAP)
        self.message_user(request, f"Đã nâng {n} việc lên mức khẩn cấp.")

    @admin.action(description="Đưa về mức thường")
    def ve_muc_thuong(self, request, queryset):
        n = queryset.update(uu_tien=m.CongViec.UuTien.THUONG)
        self.message_user(request, f"Đã đưa {n} việc về mức thường.")
    list_per_page = 50

    def get_form(self, request, obj=None, **kwargs):
        Form = super().get_form(request, obj, **kwargs)

        class F(Form):
            def __init__(s, *a, **kw):
                super().__init__(*a, **kw)
                s.request = request
        return F

    def get_changelist_form(self, request, **kwargs):
        # Sửa nhanh trạng thái trên danh sách cũng phải qua kiểm tra duyệt
        kwargs.setdefault("form", type("F", (CongViecForm,), {"request": request}))
        return super().get_changelist_form(request, **kwargs)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        obj = self.get_object(request, object_id)
        if obj is not None:
            obj.tao_checklist_tu_mau()  # việc do worker sinh bằng SQL: tạo checklist khi mở lần đầu
        return super().change_view(request, object_id, form_url, extra_context)

    def save_model(self, request, obj, form, change):
        if obj.trang_thai == m.CongViec.TrangThai.HOAN_THANH and not obj.hoan_thanh_luc:
            obj.hoan_thanh_luc = timezone.now()
            if duoc_duyet(request.user):
                obj.nguoi_duyet = nhan_vien_cua(request.user)
        if not change:
            obj.nguon = "thu_cong"
            obj.nguoi_giao = nhan_vien_cua(request.user)
            if obj.kieu == m.CongViec.Kieu.THUONG:
                obj.loai = obj.loai or "KHAC"
        super().save_model(request, obj, form, change)
        if not change:
            obj.tao_checklist_tu_mau()

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        obj = form.instance
        # Kiểm tra sau khi lưu inline để tính cả các ô vừa tick trên form
        if (obj.trang_thai == m.CongViec.TrangThai.HOAN_THANH and not duoc_duyet(request.user)
                and obj.checklist.filter(xong=False).exists()):
            m.CongViec.objects.filter(pk=obj.pk).update(trang_thai="dang_lam", hoan_thanh_luc=None)
            self.message_user(request, "Còn bước trong checklist chưa xong – việc được giữ ở trạng thái 'Đang làm'.",
                              messages.WARNING)

    @admin.display(description="Checklist")
    def tien_do(self, obj):
        tong = obj.checklist.count()
        return f"{obj.checklist.filter(xong=True).count()}/{tong}" if tong else "—"

    @admin.display(description="Còn lại", ordering="han_chot")
    def con_lai(self, obj):
        if obj.trang_thai in ("hoan_thanh", "huy"):
            return "—"
        d = (obj.han_chot - timezone.localdate()).days
        return f"⚠️ Trễ {-d} ngày" if d < 0 else ("Hôm nay" if d == 0 else f"{d} ngày")

    @admin.action(description="Tạo checklist từ mẫu quy trình")
    def tao_checklist(self, request, queryset):
        n = sum(1 for cv in queryset if cv.tao_checklist_tu_mau())
        self.message_user(request, f"Đã tạo checklist cho {n} việc.")

    @admin.action(description="Chuyển sang 'Chờ duyệt'")
    def chuyen_cho_duyet(self, request, queryset):
        n = queryset.exclude(trang_thai__in=["hoan_thanh", "huy"]).update(trang_thai="cho_duyet")
        self.message_user(request, f"Đã chuyển {n} việc sang chờ duyệt.")

    @admin.action(description="Duyệt & đánh dấu hoàn thành")
    def duyet_hoan_thanh(self, request, queryset):
        if not duoc_duyet(request.user):
            self.message_user(request, "Chỉ trưởng nhóm/quản lý được duyệt.", messages.ERROR)
            return
        n = queryset.filter(trang_thai="cho_duyet").update(
            trang_thai="hoan_thanh", hoan_thanh_luc=timezone.now(), nguoi_duyet=nhan_vien_cua(request.user))
        self.message_user(request, f"Đã duyệt {n} việc.")


# ------------------------------------------------------------------ Hóa đơn & cảnh báo (do máy nạp, chỉ xem)

class ChiXemMixin:
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(m.HoaDon)
class HoaDonAdmin(ChiXemMixin, TheoKhachHangMixin, admin.ModelAdmin):
    list_display = ["ngay_lap", "khach_hang", "chieu", "ky_hieu", "so_hd", "ten_ban", "tong_tien_vnd", "hinh_thuc_tt"]
    list_filter = ["chieu", "nguon", "ngay_lap"]
    search_fields = ["so_hd", "mst_ban", "ten_ban", "khach_hang__mst", "khach_hang__ten"]
    date_hierarchy = "ngay_lap"
    list_per_page = 100

    @admin.display(description="Tổng tiền", ordering="tong_tien")
    def tong_tien_vnd(self, obj):
        return _vnd(obj.tong_tien)


@admin.register(m.CanhBao)
class CanhBaoAdmin(TheoKhachHangMixin, admin.ModelAdmin):
    list_display = ["tao_luc", "khach_hang", "muc_do", "ma_quy_tac", "noi_dung", "trang_thai"]
    list_filter = ["trang_thai", "muc_do", "ma_quy_tac"]
    search_fields = ["noi_dung", "khach_hang__mst", "khach_hang__ten"]
    readonly_fields = ["khach_hang", "hoa_don", "ma_quy_tac", "muc_do", "noi_dung", "tao_luc"]
    actions = ["da_xu_ly", "bo_qua"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Đánh dấu đã xử lý")
    def da_xu_ly(self, request, queryset):
        self.message_user(request, f"Đã xử lý {queryset.update(trang_thai='da_xu_ly')} cảnh báo.")

    @admin.action(description="Bỏ qua")
    def bo_qua(self, request, queryset):
        self.message_user(request, f"Đã bỏ qua {queryset.update(trang_thai='bo_qua')} cảnh báo.")


@admin.register(m.LanChay)
class LanChayAdmin(ChiXemMixin, admin.ModelAdmin):
    list_display = ["bat_dau", "tac_vu", "khach_hang", "trang_thai", "so_ban_ghi", "thong_diep"]
    list_filter = ["trang_thai", "tac_vu"]


# ------------------------------------------------------------------ Hợp đồng – phí – thanh toán

@admin.register(m.HopDong)
class HopDongAdmin(TheoKhachHangMixin, admin.ModelAdmin):
    list_display = ["so_hop_dong", "khach_hang", "goi_dich_vu", "phi_thang_vnd", "chu_ky_thu", "tu_ngay",
                    "den_ngay", "trang_thai", "sap_het_han"]
    list_filter = ["trang_thai", "chu_ky_thu", "goi_dich_vu"]
    search_fields = ["so_hop_dong", "khach_hang__mst", "khach_hang__ten"]
    autocomplete_fields = ["khach_hang", "nguoi_phu_trach_kd"]

    @admin.display(description="Phí/tháng", ordering="phi_thang")
    def phi_thang_vnd(self, obj):
        return _vnd(obj.phi_thang)

    @admin.display(description="Hết hạn")
    def sap_het_han(self, obj):
        if not obj.den_ngay or obj.trang_thai != "hieu_luc":
            return "—"
        d = (obj.den_ngay - timezone.localdate()).days
        return f"⚠️ Đã hết hạn" if d < 0 else (f"⚠️ Còn {d} ngày" if d <= 30 else f"Còn {d} ngày")


class ThanhToanInline(admin.TabularInline):
    model = m.ThanhToan
    extra = 1
    fields = ["ngay", "so_tien", "hinh_thuc", "nguoi_ghi_nhan", "ghi_chu"]
    readonly_fields = ["nguoi_ghi_nhan"]


@admin.register(m.ThongBaoPhi)
class ThongBaoPhiAdmin(TheoKhachHangMixin, admin.ModelAdmin):
    list_display = ["khach_hang", "ky", "so_tien_vnd", "da_thu_vnd", "con_no_vnd", "han_thanh_toan", "trang_thai",
                    "so_hoa_don_phi"]
    list_filter = ["trang_thai", "ky", "han_thanh_toan"]
    search_fields = ["khach_hang__mst", "khach_hang__ten", "hop_dong__so_hop_dong"]
    autocomplete_fields = ["khach_hang", "hop_dong"]
    readonly_fields = ["trang_thai"]
    inlines = [ThanhToanInline]
    date_hierarchy = "han_thanh_toan"

    def save_formset(self, request, form, formset, change):
        for obj in formset.save(commit=False):
            if isinstance(obj, m.ThanhToan) and not obj.nguoi_ghi_nhan_id:
                obj.nguoi_ghi_nhan = nhan_vien_cua(request.user)
            obj.save()
        for obj in formset.deleted_objects:
            obj.delete()
        formset.save_m2m()

    @admin.display(description="Số tiền", ordering="so_tien")
    def so_tien_vnd(self, obj):
        return _vnd(obj.so_tien)

    @admin.display(description="Đã thu")
    def da_thu_vnd(self, obj):
        return _vnd(obj.da_thu)

    @admin.display(description="Còn nợ")
    def con_no_vnd(self, obj):
        return _vnd(obj.con_no)
