FROM python:3.9-slim

WORKDIR /app

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy ML models and source first (rarely changes)
COPY ml/models/ /app/ml/models/
COPY ml/src/ /app/ml/src/
COPY ml/data/raw/ /app/ml/data/raw/

# Copy backend requirements and install
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy backend source
COPY backend/ /app/backend/

WORKDIR /app/backend

# Create data directory
RUN mkdir -p /app/data

ENV DATABASE_URL=sqlite:////app/data/failsafe.db
ENV ML_MODEL_PATH=/app/ml/models
ENV PYTHONPATH=/app/backend

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
