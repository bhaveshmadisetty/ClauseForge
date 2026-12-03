FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends git patch ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
# Checkout base commit, then drop history/remote so the agent cannot see the future fix.
RUN git clone https://github.com/pallets/click.git . \
    && git checkout 874ca2bc1c30d93a4ac6e36a15ed685eafe89097 \
    && rm -rf .git && git init -q && git add -A \
    && git -c user.email=a@b -c user.name=base commit -qm base

# Project + pinned test deps (verifier reuses this image in separate mode).
RUN pip install --no-cache-dir -e . pytest==8.3.3
