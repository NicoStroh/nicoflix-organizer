
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# find für die Metadaten-Bereinigung installieren
RUN apt-get update && \
    apt-get install -y --no-install-recommends findutils && \
    rm -rf /var/lib/apt/lists/*

COPY app/ ./app/

CMD ["python", "-u", "app/main.py"]
