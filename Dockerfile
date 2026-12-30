FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 AGRILEAF_HOSTED=1
WORKDIR /app
COPY requirements-runtime.txt requirements-web.txt ./
# Use the same OpenCV version without desktop GUI libraries in Linux.
RUN sed -i 's/^opencv-python==/opencv-python-headless==/' requirements-runtime.txt \
    && python -m pip install --no-cache-dir --only-binary=:all: -r requirements-web.txt gunicorn==27.0.1 \
    && python -m pip check

COPY modules/ ./modules/
COPY configs/ ./configs/
COPY web/ ./web/
COPY main_pipeline.py web_demo.py ./
USER nobody
EXPOSE 8080
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "4", "--timeout", "120", "web_demo:app"]
