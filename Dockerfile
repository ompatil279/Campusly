FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATABASE=/data/campusly.db
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 -M campus && mkdir /data && chown campus /data
COPY *.py [0-9][0-9][0-9].sql ./
COPY web ./web
USER campus
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/options', timeout=3)"
CMD ["python","-m","uvicorn","server:app","--host","0.0.0.0","--port","8000","--workers","1","--no-access-log"]
