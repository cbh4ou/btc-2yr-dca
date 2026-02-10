# Build stage with Rust toolchain for performance wheels
FROM rust:1.75-slim-bookworm AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3-pip \
    python3-venv \
    && rm -rf /var/lib/apt/lists/*

# Install UV with system packages flag
RUN pip3 install --break-system-packages uv

# Copy dependency files and README
COPY pyproject.toml .python-version README.md ./

# Create virtual environment and install dependencies
RUN uv venv /app/.venv
RUN uv pip install --no-cache -e .

# Production stage - minimal image
FROM python:3.14.3-slim-bookworm AS production

WORKDIR /app

# Install runtime dependencies only
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY src/ ./src/

# Create directories for state and data
RUN mkdir -p /app/data /app/logs

# Set environment
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app/src:$PYTHONPATH"
ENV PYTHONUNBUFFERED=1

# Run the bot
CMD ["python", "-m", "btc_dca_bot.main"]
