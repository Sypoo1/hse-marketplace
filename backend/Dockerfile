FROM python:3.13-slim

WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    UV_NO_BUILD=1 UV_CONCURRENT_BUILDS=1 UV_CONCURRENT_INSTALLS=2 \
    UV_CONCURRENT_DOWNLOADS=4 UV_HTTP_TIMEOUT=120 \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    PATH="/srv/.venv/bin:$PATH"

RUN pip install --no-cache-dir --only-binary=:all: uv==0.13.15
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache && install -d -o 10001 -g 10001 /srv/uploads
COPY app/core/config.py app/core/config.py
COPY app/services/ranking.py app/services/ranking.py
COPY app/scripts/train.py app/scripts/train.py
RUN python -m app.scripts.train && install -d -o 10001 -g 10001 /srv/schedule
COPY alembic.ini ./
COPY alembic/ alembic/
COPY app/ app/

USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
