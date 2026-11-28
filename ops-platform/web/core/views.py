from datetime import date, timedelta

from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.utils import timezone

from .models import CanhBao, CongViec, HopDong
from .permissions import duoc_duyet, khach_hang_duoc_xem, nhan_vien_cua, xem_toan_bo
from .services.billing import NHOM_TUOI, cong_no_theo_tuoi, noi_dung_nhac_no, tong_hop

DANG_MO = ["moi", "dang_lam", "cho_khach", "cho_duyet"]


@staff_member_required
def viec_cua_toi(request):
    hom_nay = timezone.localdate()
    nv = nhan_vien_cua(request.user)
    viec = CongViec.objects.filter(trang_thai__in=DANG_MO).select_related("khach_hang", "nhan_vien")
    if nv is not None:
        viec = viec.filter(nhan_vien=nv)
    elif not request.user.is_superuser:
        viec = viec.none()
    cho_duyet = CongViec.objects.none()
    if duoc_duyet(request.user):
        cho_duyet = CongViec.objects.filter(trang_thai="cho_duyet",
                                            khach_hang__in=khach_hang_duoc_xem(request.user)).select_related(
            "khach_hang", "nhan_vien")
    ctx = {
        **admin.site.each_context(request),
        "title": "Việc của tôi",
        "nhan_vien": nv,
        "khan_cap": viec.filter(uu_tien=CongViec.UuTien.KHAN_CAP),
        "tre_han": viec.filter(han_chot__lt=hom_nay),
        "sap_den_han": viec.filter(han_chot__gte=hom_nay, han_chot__lte=hom_nay + timedelta(days=5)),
        "cho_khach": viec.filter(trang_thai="cho_khach"),
        "toi_da_giao": CongViec.objects.filter(trang_thai__in=DANG_MO, nguoi_giao=nv).exclude(nhan_vien=nv)
                       .select_related("khach_hang", "nhan_vien")[:100] if nv else [],
        "tat_ca": viec[:200],
        "cho_duyet": cho_duyet[:100],
        "canh_bao": CanhBao.objects.filter(trang_thai="mo", muc_do="cao",
                                           khach_hang__in=khach_hang_duoc_xem(request.user))
                    .select_related("khach_hang")[:50],
        "hd_sap_het_han": HopDong.objects.filter(trang_thai="hieu_luc", den_ngay__isnull=False,
                                                 den_ngay__lte=hom_nay + timedelta(days=30),
                                                 khach_hang__in=khach_hang_duoc_xem(request.user))
                          .select_related("khach_hang") if (xem_toan_bo(request.user) or duoc_duyet(request.user))
                          else [],
    }
    return render(request, "core/viec_cua_toi.html", ctx)


@staff_member_required
def bao_cao_cong_no(request):
    if not (xem_toan_bo(request.user) or duoc_duyet(request.user)):
        raise PermissionDenied
    try:
        den_ngay = date.fromisoformat(request.GET.get("den_ngay", ""))
    except ValueError:
        den_ngay = timezone.localdate()
    ds = cong_no_theo_tuoi(den_ngay, None if xem_toan_bo(request.user) else khach_hang_duoc_xem(request.user))
    chon = request.GET.get("nhac")
    nhac = next((noi_dung_nhac_no(c) for c in ds if str(c.khach_hang_id) == chon), None)
    ctx = {
        **admin.site.each_context(request),
        "title": "Công nợ phí dịch vụ theo tuổi nợ",
        "den_ngay": den_ngay,
        "ds": ds,
        "tong": tong_hop(ds),
        "nhom": NHOM_TUOI,
        "nhac": nhac,
    }
    return render(request, "core/cong_no.html", ctx)
