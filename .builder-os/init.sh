#!/bin/bash
set -e
cd "$(dirname "$0")/.."
.venv/bin/python -m pytest tests -q
.venv/bin/python evals/run_evals.py
