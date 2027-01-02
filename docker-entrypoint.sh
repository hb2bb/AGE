#!/bin/sh
set -eu

mkdir -p /data/games /root/.config/age-studio

# Seed built-in games and copy newly added assets (e.g. cover.js) without overwriting existing files
for dir in /app/games-seed/*; do
    name=$(basename "$dir")
    if [ ! -e "/data/games/$name" ]; then
        cp -a "$dir" "/data/games/$name"
    else
        cp -an "$dir/." "/data/games/$name/"
    fi
done

# Initialize default AI settings to DeepSeek on first run
if [ ! -f /root/.config/age-studio/ai.json ]; then
    cat > /root/.config/age-studio/ai.json <<'EOF'
{"provider":"deepseek","chat":"deepseek-flash","code":"deepseek-v4-pro","codexModel":"","reserve":0}
EOF
fi

exec python -u /app/agent/webstudio.py --no-open --host "${AGE_HOST:-0.0.0.0}" --port "${AGE_PORT:-8731}"
