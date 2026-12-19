#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python restore.py
pip install --no-deps es_core_news_lg-3.8.0-py3-none-any.whl
mkdir -p out libs
for f in lib*.deb;do dpkg-deb -x "$f" libs;done
bash flinstall.sh
bash models.sh
( source env.sh;python flbatch.py >flfinal.log;python flspeed.py >fs.log )
bash evaluate.sh
