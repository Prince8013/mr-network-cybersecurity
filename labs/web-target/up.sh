#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
docker compose up -d --build
echo "الهدف شغال على http://127.0.0.1:8081 — للإيقاف: docker compose down"
