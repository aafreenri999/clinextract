FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml requirements.lock README.md ./
COPY src ./src
COPY configs ./configs

RUN pip install --upgrade pip setuptools wheel \
    && pip install -r requirements.lock \
    && pip install --no-deps --no-build-isolation .

EXPOSE 8000

# M0 skeleton entrypoint; replaced with FastAPI + Gradio service in M5.
CMD ["python", "-c", "import clinextract; print(f'clinextract {clinextract.__version__} skeleton ready (API/UI added in M5)')"]
