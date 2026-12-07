#!/bin/bash
cd "$(dirname "$0")" || exit 1
python3 tests/run_cases.py && python3 tests/crosscheck.py
