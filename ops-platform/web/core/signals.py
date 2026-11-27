"""Đồng bộ tài khoản đăng nhập với hồ sơ nhân viên: nhóm quyền theo vai trò, khóa khi nghỉ việc."""
from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import NhanVien, VaiTro

TEN_NHOM = dict(VaiTro.choices)


@receiver(post_save, sender=NhanVien)
def dong_bo_tai_khoan(sender, instance: NhanVien, **kwargs):
    user = instance.user
    if user is None:
        return
    nhom_vai_tro = Group.objects.filter(name__in=TEN_NHOM.values())
    user.groups.remove(*nhom_vai_tro)
    nhom = Group.objects.filter(name=TEN_NHOM[instance.vai_tro]).first()
    if nhom:
        user.groups.add(nhom)
    user.is_staff = True
    user.is_active = instance.dang_lam
    user.save(update_fields=["is_staff", "is_active"])
