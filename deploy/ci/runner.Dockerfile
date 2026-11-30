# Образ раннера avgrebenkin.com для конвейера на сервере: только Python (скрипты проверки — stdlib).
# Конвейер собирает его сам из main, когда этот файл меняется (метка с хешем Dockerfile).
# Требования общего compose конвейера: пользователь с uid 1000 и HOME=/home/ci.
FROM python:3.12-slim-bookworm

RUN apt-get update \
 && apt-get install -y --no-install-recommends git make ca-certificates \
 && rm -rf /var/lib/apt/lists/*

RUN useradd --uid 1000 --create-home --shell /bin/bash ci \
 && install -d -o ci -g ci /work

ENV HOME=/home/ci \
    PYTHONDONTWRITEBYTECODE=1 \
    CI=true

USER ci
WORKDIR /work
CMD ["sleep", "infinity"]
