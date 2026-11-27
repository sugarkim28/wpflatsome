FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN DJANGO_SECRET_KEY=build python manage.py collectstatic --noinput -v0
# Khi khởi động: cập nhật cấu trúc DB, nhóm quyền, mẫu quy trình rồi chạy web
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py khoi_tao && gunicorn htc_web.wsgi -b 0.0.0.0:8000 -w 4 --timeout 60"]
