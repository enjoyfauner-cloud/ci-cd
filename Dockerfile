# ---------- Этап 1: зависимости (общий для тестов и продакшена) ----------
FROM python:3.12-slim AS deps

WORKDIR /app

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Сначала копируем только requirements, чтобы кэш зависимостей работал
COPY requirements.txt requirements-dev.txt ./

# Устанавливаем runtime-зависимости в отдельный venv
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install -r requirements.txt

# ---------- Этап 2: тестирование ----------
FROM deps AS test

# Доставляем тестовые зависимости в тот же venv
COPY requirements-dev.txt ./
RUN pip install -r requirements-dev.txt

# Копируем код и тесты
COPY app ./app
COPY tests ./tests

# Запускаем pytest. Если тесты падают — сборка останавливается здесь.
RUN pytest -v

# ---------- Этап 3: production (финальный) ----------
FROM python:3.12-slim AS production

WORKDIR /app

# Копируем готовый venv из этапа deps (там только runtime-зависимости)
COPY --from=deps /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Копируем только код приложения (без тестов)
COPY app ./app

# Безопасность: не запускаем от root
RUN useradd -r -u 10001 appuser
USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]