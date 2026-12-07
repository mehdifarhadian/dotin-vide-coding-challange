#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PYTHONDONTWRITEBYTECODE=1
exec python3 src/main.py "$1" "$2"
