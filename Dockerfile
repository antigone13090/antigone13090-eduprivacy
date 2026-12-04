FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 EDU_PRIVACY_STATE=/data/registre
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-fra && rm -rf /var/lib/apt/lists/* \
    && groupadd -g 10001 edu && useradd --no-log-init -m -u 10001 -g edu edu \
    && install -d -o edu -g edu -m 700 /data
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
COPY frontend/dist ./frontend/dist
COPY docs ./docs
USER edu
EXPOSE 8765
CMD ["python", "-m", "uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8765", "--no-access-log", "--workers", "1"]
