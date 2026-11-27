FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Container chạy thường trực để n8n gọi lệnh qua "docker exec htc-worker python -m htc_ops.cli ..."
CMD ["sleep", "infinity"]
