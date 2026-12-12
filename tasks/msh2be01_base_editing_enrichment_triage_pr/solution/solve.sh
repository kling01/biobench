#!/bin/bash
pip install openpyxl --quiet 2>/dev/null || pip3 install openpyxl --quiet 2>/dev/null
python3 "$(dirname "$0")/solve.py"
