#!/usr/bin/env bash
set -e

echo "=== Installing PostgreSQL and Redis in WSL ==="
apt-get update -y
DEBIAN_FRONTEND=noninteractive apt-get install -y postgresql postgresql-contrib redis-server

echo "--- Starting PostgreSQL & Redis Services ---"
service postgresql start || true
service redis-server start || true

echo "--- Configuring PostgreSQL database & user ---"
su - postgres -c "psql -c \"CREATE USER kisan WITH PASSWORD 'kisan_pass';\" 2>/dev/null || echo 'User kisan already exists'"
su - postgres -c "psql -c \"CREATE DATABASE kisan_db OWNER kisan;\" 2>/dev/null || echo 'Database kisan_db already exists'"
su - postgres -c "psql -c \"GRANT ALL PRIVILEGES ON DATABASE kisan_db TO kisan;\" 2>/dev/null || true"

echo "--- Testing PostgreSQL Connection ---"
PGPASSWORD=kisan_pass psql -h localhost -U kisan -d kisan_db -c "SELECT version();"

echo "--- Testing Redis Connection ---"
redis-cli ping

echo "=== Database and Cache Setup Completed Successfully ==="
