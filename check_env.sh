#!/usr/bin/env bash
set -e

echo "=== ENVIRONMENT AUDIT ==="
echo "User: $(whoami)"
echo "Home: $HOME"

# Pyenv setup
export PYENV_ROOT="$HOME/.pyenv"
if [ -d "$PYENV_ROOT" ]; then
    export PATH="$PYENV_ROOT/bin:$PATH"
    eval "$(pyenv init -)" || true
fi

echo "--- Python ---"
which python3 || true
python3 --version || true
which pip || true
pip --version || true

echo "--- Pyenv Versions ---"
pyenv versions 2>/dev/null || echo "pyenv command not active"

echo "--- Node / NPM ---"
which node || true
node --version 2>/dev/null || echo "Node not found"
npm --version 2>/dev/null || echo "NPM not found"

echo "--- Services ---"
which psql 2>/dev/null || echo "PostgreSQL not installed"
which redis-cli 2>/dev/null || echo "Redis not installed"
which docker 2>/dev/null || echo "Docker CLI not found in WSL"

echo "=== AUDIT COMPLETE ==="
