FROM python:3.11-slim

WORKDIR /app

# Install deps first so this layer is cached on code-only changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code and static data
COPY app/  app/
COPY data/ data/

# PYTHONPATH lets `from app import config` resolve from /app
ENV PYTHONPATH=/app

EXPOSE 8501

# --server.address 0.0.0.0 is required so the port is reachable outside the container
CMD ["streamlit", "run", "app/main.py", \
     "--server.port=8501", \
     "--server.address=0.0.0.0", \
     "--server.headless=true", \
     "--browser.gatherUsageStats=false"]
