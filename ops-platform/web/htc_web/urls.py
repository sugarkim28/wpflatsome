from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from django.views.generic import RedirectView

from core import views

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="viec_cua_toi", permanent=False)),
    path("viec-cua-toi/", views.viec_cua_toi, name="viec_cua_toi"),
    path("cong-no/", views.bao_cao_cong_no, name="cong_no"),
    path("quan-tri/", admin.site.urls),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
