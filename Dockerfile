FROM python:3.10.18-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    AGE_GODOT=/usr/local/bin/godot \
    AGE_GAMES_DIR=/data/games \
    AGE_HOST=0.0.0.0 \
    AGE_PORT=8731

RUN apt-get update && apt-get install -y --no-install-recommends \
        unzip \
        libfontconfig1 \
        ca-certificates \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Install Godot 4.8 headless Linux x86_64 for replay regression validation
RUN curl --http1.1 --retry 5 --retry-all-errors -fsSL \
        https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip \
        -o /tmp/godot.zip \
    && unzip -q /tmp/godot.zip -d /tmp/godot \
    && mv /tmp/godot/Godot_v4.8-stable_linux.x86_64 /usr/local/bin/godot \
    && chmod +x /usr/local/bin/godot \
    && rm -rf /tmp/godot /tmp/godot.zip \
    && /usr/local/bin/godot --headless --version

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY . /app
RUN chmod +x /app/docker-entrypoint.sh \
    && cp -a /app/games /app/games-seed \
    && /usr/local/bin/godot --headless --path /app --import

EXPOSE 8731

ENTRYPOINT ["/app/docker-entrypoint.sh"]
