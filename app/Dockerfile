# ── Build stage ──────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# Install dependencies into a prefix so we can copy them cleanly
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ── Runtime stage ─────────────────────────────────────────────────────────────
FROM python:3.12-slim

# PyMuPDF needs libmupdf shared objects; the slim image ships libstdc++
# which is enough — no extra apt install required for MuPDF bundled wheels.

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application source
COPY . .

# Non-root user (mirrors Stratus distroless UID convention)
RUN adduser --disabled-password --gecos "" --uid 65534 appuser
USER appuser

EXPOSE 8080

# Two uvicorn workers: enough for a demo workload while staying single-process
# friendly for Kubernetes rolling updates (SIGTERM → graceful drain).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "2"]
