# ==========================
# 1️⃣ Base Image
# ==========================
FROM python:3.11-slim AS base

# Prevent Python from writing .pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Set working directory inside the container
WORKDIR /app

# ==========================
# 2️⃣ System Dependencies
# ==========================
# Install necessary system packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    curl \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# ==========================
# 3️⃣ Install Python Dependencies
# ==========================
COPY requirements.txt .

# Install dependencies efficiently
RUN pip install --no-cache-dir -r requirements.txt

# ==========================
# 4️⃣ Copy Application Code
# ==========================
COPY . .

# ==========================
# 5️⃣ Environment Variables
# ==========================
# These can be overridden by docker-compose or a .env file
ENV APP_ENV=production \
    PORT=8000

# ==========================
# 6️⃣ Security Best Practices
# ==========================
# Create a non-root user to run the app securely
RUN useradd -m appuser
USER appuser

# ==========================
# 7️⃣ Run the Application
# ==========================
# Use uvicorn for FastAPI with auto-reload off (production mode)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
