from django.db import migrations

SQL = """
CREATE OR REPLACE VIEW v_tai_cong_viec AS
SELECT nv.id AS nhan_vien_id, nv.ho_ten,
       (SELECT COUNT(DISTINCT pc.khach_hang_id) FROM phan_cong pc
         WHERE pc.nhan_vien_id = nv.id AND pc.den_ngay IS NULL) AS so_khach,
       COUNT(cv.id) AS viec_dang_mo,
       COUNT(cv.id) FILTER (WHERE cv.han_chot < CURRENT_DATE) AS viec_tre_han,
       COUNT(cv.id) FILTER (WHERE cv.han_chot BETWEEN CURRENT_DATE AND CURRENT_DATE + 5) AS viec_sap_den_han
FROM nhan_vien nv
LEFT JOIN cong_viec cv ON cv.nhan_vien_id = nv.id AND cv.trang_thai NOT IN ('hoan_thanh','huy')
WHERE nv.dang_lam
GROUP BY nv.id, nv.ho_ten;
"""


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [migrations.RunSQL(SQL, "DROP VIEW IF EXISTS v_tai_cong_viec;")]
