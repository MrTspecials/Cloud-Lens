FROM python:3.12-slim
LABEL org.opencontainers.image.source="https://github.com/MrTspecials/Cloud-Lens"
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY tests ./tests
COPY pytest.ini .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]