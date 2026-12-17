# TrustLog application image (web panel + Celery worker). CPU only; the TrOCR model is optional:
#   docker build -t trustlog .                        -> oracle/stub recognizer (no ML dependencies)
#   docker build --build-arg WITH_MODEL=1 -t trustlog -> adds torch (CPU) + transformers
FROM python:3.11-slim
ARG WITH_MODEL=0
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN useradd --create-home --uid 10001 trustlog
WORKDIR /app
COPY requirements-app.txt requirements-model.txt ./
RUN pip install -r requirements-app.txt gunicorn==23.* \
 && if [ "$WITH_MODEL" = "1" ]; then pip install torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install transformers sentencepiece; fi
COPY trustlog ./trustlog
COPY src ./src
COPY results/calibration.json ./results/calibration.json
COPY dataset ./dataset
RUN mkdir -p /data/objects && chown -R trustlog /data   # named volumes inherit this owner
USER trustlog
ENV TRUSTLOG_STORAGE_DIR=/data/objects
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health')"
# --preload: the app (and the schema check) is created once before forking, so two workers never race on CREATE TABLE
CMD ["gunicorn", "--preload", "-w", "2", "-b", "0.0.0.0:8000", "trustlog.wsgi:app"]
