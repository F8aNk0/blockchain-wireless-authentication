
FROM python:3.12-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends iptables && \
    rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir eth-account==0.13.7

WORKDIR /app

