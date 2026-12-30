FROM python:3.14-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend backend
COPY data/review.csv data/
CMD ["uvicorn", "backend.app.api.main:app", "--host", "0.0.0.0"]
