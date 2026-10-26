FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RAG_ENABLED=false \
    RAG_DEBUG_SOURCES=false

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Only what the app reads at runtime. Copying an allowlist (rather than ".")
# means local secrets such as .env can never end up in the image.
COPY app.py ./
COPY src ./src
COPY web ./web
COPY data/cases ./data/cases

EXPOSE 8080
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers", "--forwarded-allow-ips", "*"]
