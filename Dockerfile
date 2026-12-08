FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 HELPBOT_PACK=/app/knowledge_pack HELPBOT_DB=/app/data/cases.db
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY helpbot helpbot
COPY app.py admin.py ./
COPY knowledge_pack knowledge_pack
RUN useradd --create-home app && mkdir -p data && chown -R app /app
USER app
EXPOSE 8000 8501 8502
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request as u; u.urlopen('http://localhost:8000/health')" || exit 1
CMD ["uvicorn", "helpbot.api:app", "--host", "0.0.0.0", "--port", "8000"]
