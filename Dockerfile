# Multi-stage build for optimized Python FastAPI application with Alpine
FROM python:3.11-alpine as builder

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install build dependencies for Alpine
RUN apk add --no-cache \
    build-base \
    gcc \
    g++ \
    musl-dev \
    libffi-dev \
    openssl-dev \
    linux-headers \
    curl \
    wget \
    git \
    pkgconfig \
    && rm -rf /var/cache/apk/*

# Create and activate virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements.txt

# Production stage
FROM python:3.11-alpine

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8080 \
    HOST=0.0.0.0 \
    PYTHONPATH=/app

# Install runtime dependencies for Alpine
RUN apk add --no-cache \
    curl \
    ca-certificates \
    libffi \
    openssl \
    && rm -rf /var/cache/apk/*

# Copy virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv

# Create application directory
WORKDIR /app

# Create non-root user (Alpine style)
RUN addgroup -g 1000 appuser && \
    adduser -D -u 1000 -G appuser appuser

# Copy application code and all required files
COPY --chown=appuser:appuser app/ ./app/

# Copy all knowledge base files
COPY --chown=appuser:appuser knowledge-base.json ./
COPY --chown=appuser:appuser knowledge-base-extended.json ./
COPY --chown=appuser:appuser knowledge-base-dynamic.json ./
COPY --chown=appuser:appuser knowledge-base-rooms-rates.json ./

# Copy data directory with additional knowledge bases
COPY --chown=appuser:appuser data/ ./data/

# Copy additional configuration files
COPY --chown=appuser:appuser analytics_data.json ./
COPY --chown=appuser:appuser swagger.yaml ./
COPY --chown=appuser:appuser postman-collection-knowledge.json ./

# Create necessary directories and set permissions
RUN mkdir -p cache logs tmp && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8080

# Health check with proper timeout for startup
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8080/api/health || exit 1

# Start application with proper signal handling
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--log-level", "info"]