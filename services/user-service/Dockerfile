# user-service - slim, non-root, healthchecked
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 SERVICE_NAME=user-service PORT=5003
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && adduser --disabled-password --gecos "" appuser
COPY app.py common.py ./
USER appuser
EXPOSE 5003
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request,os; urllib.request.urlopen('http://localhost:'+os.environ['PORT']+'/health')"
CMD ["gunicorn","--bind","0.0.0.0:5003","--workers","2","--threads","4","--timeout","60","app:app"]
