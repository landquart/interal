#!/bin/bash
set -euo pipefail
python checkalignment.py >alignment.log
python score.py
python moremetrics.py
python validate.py
