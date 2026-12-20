# product-service - slim, non-root, healthchecked
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SERVICE_NAME=product-service PORT=5001
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && adduser --disabled-password --gecos "" appuser
COPY app.py common.py ./
USER appuser
EXPOSE 5001
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request,os; urllib.request.urlopen('http://localhost:'+os.environ['PORT']+'/health')"
CMD ["gunicorn","--bind","0.0.0.0:5001","--workers","2","--threads","4","--timeout","60","app:app"]
