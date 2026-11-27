from django.core.management.base import BaseCommand
from django.utils import timezone

from core.services.billing import sinh_phi_thang


class Command(BaseCommand):
    help = "Lập phí dịch vụ cho tháng theo hợp đồng đang hiệu lực (chạy ngày 1 hằng tháng; chạy lại không trùng)."

    def add_arguments(self, parser):
        parser.add_argument("--nam", type=int)
        parser.add_argument("--thang", type=int)

    def handle(self, *args, nam=None, thang=None, **kw):
        hom_nay = timezone.localdate()
        moi, bo_qua = sinh_phi_thang(nam or hom_nay.year, thang or hom_nay.month)
        self.stdout.write(f'{{"phi_moi": {moi}, "da_co": {bo_qua}}}')
