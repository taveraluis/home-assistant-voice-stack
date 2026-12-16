#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker compose exec -T asr python -B check.py
docker compose exec -T piper .venv/bin/python3 test_voices.py
docker compose exec -T piper .venv/bin/python3 /check.py --test
docker compose exec -T piper sha256sum -c - < piper/voices.sha256
sh smoke.sh
