FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOST=0.0.0.0 PORT=8000 DEMO_MODE=0 DB_PATH=/data/relay.db
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir -p /data
COPY agent.py app.py brands.json phrases.py run.py tms.py ./
COPY static ./static
EXPOSE 8000
CMD ["python","run.py"]
