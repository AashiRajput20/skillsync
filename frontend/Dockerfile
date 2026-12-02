FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    SKILLSYNC_API_URL=http://backend:8000

RUN useradd --create-home --uid 1000 app

WORKDIR /app

COPY requirements-frontend.txt .
RUN pip install -r requirements-frontend.txt

# Copied into /app so Streamlit finds .streamlit/config.toml next to app.py
COPY --chown=app:app frontend/ /app/

USER app
EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]