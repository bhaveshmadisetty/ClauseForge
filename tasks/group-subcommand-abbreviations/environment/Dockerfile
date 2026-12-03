FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git patch less ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
# Pinned base commit; history wiped so the agent cannot see upstream's future.
RUN git clone -q https://github.com/pallets/click.git . \
    && git checkout -q c06d2d0a6aee6bcc50bd8257be2a4a592f4e75d0 \
    && rm -rf .git && git init -q && git add -A \
    && git -c user.email=factory@local -c user.name=factory commit -qm base
RUN pip install --no-cache-dir -e . pytest==8.3.3
