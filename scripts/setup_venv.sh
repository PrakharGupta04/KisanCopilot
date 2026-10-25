#!/usr/bin/env bash
set -e

echo "=== Setting up Python 3.11 venv for Kisan Copilot ==="

export PYENV_ROOT="$HOME/.pyenv"
if [ -d "$PYENV_ROOT" ]; then
    export PATH="$PYENV_ROOT/bin:$PATH"
    eval "$(pyenv init -)" || true
fi

VENV_DIR="$HOME/.venvs/kisan"
mkdir -p "$HOME/.venvs"

if [ ! -d "$VENV_DIR" ]; then
    echo "Creating virtual environment at $VENV_DIR using $(which python3)..."
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"
echo "Active Python: $(which python)"
python --version
pip --version

echo "Upgrading pip, setuptools, wheel..."
pip install --upgrade pip setuptools wheel

echo "Installing core dependencies (Pydantic, FastAPI, SQLAlchemy, asyncpg, redis, httpx, python-dotenv, groq)..."
pip install pydantic fastapi "uvicorn[standard]" sqlalchemy asyncpg psycopg2-binary redis httpx python-dotenv groq pytest pytest-asyncio

echo "Installing MCP SDK..."
pip install mcp

echo "Installing CrewAI..."
pip install crewai

echo "=== Python venv setup complete! ==="
