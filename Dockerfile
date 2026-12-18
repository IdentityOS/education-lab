FROM python:3.12-slim

ARG NATIVE_SDK_COMMIT=9e12b149b76a5c1ee57c694e3d5571194f2c56a6
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OPENBLAS_NUM_THREADS=1 \
    OMP_NUM_THREADS=1 \
    IEL_NATIVE_SDK_DIR=/app/native-sdk \
    IEL_WORKBENCH_HOME=/data \
    PYTHONPATH=/app:/app/native-sdk

RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN git clone https://github.com/IdentityOS/IdentityOS.git /app/native-sdk \
    && git -C /app/native-sdk checkout --detach "${NATIVE_SDK_COMMIT}" \
    && test "$(git -C /app/native-sdk rev-parse HEAD)" = "${NATIVE_SDK_COMMIT}"

WORKDIR /app
COPY . /app
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -e /app \
    && mkdir -p /data

VOLUME ["/data"]
EXPOSE 8765
CMD ["python", "-m", "workbench", "serve", "--host", "0.0.0.0", "--port", "8765"]
