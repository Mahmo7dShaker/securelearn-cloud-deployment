FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --retries 10 --timeout 120 -r requirements.txt

COPY app ./app
COPY content ./content
COPY database ./database
COPY scripts ./scripts

RUN useradd -r -u 10001 appuser && chown -R appuser /app
USER appuser

EXPOSE 5000
HEALTHCHECK --interval=15s --timeout=5s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health')"

# Apply pending additive migrations before Gunicorn accepts traffic.
CMD ["sh", "-c", "python scripts/migrate.py && exec gunicorn --bind 0.0.0.0:5000 'app:create_app()'"]
