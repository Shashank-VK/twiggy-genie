#!/bin/bash
set -e
cd "$(dirname "$0")/.."
export TWIGGY_DB_PATH="$(mktemp -d)/verify.db"
.venv/bin/python -m pytest tests -q
.venv/bin/python evals/run_evals.py
