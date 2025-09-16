FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY validating-webhook.py .
# The pod will mount the tls secret at /tls
CMD ["python", "validating-webhook.py"]