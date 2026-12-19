#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c inputs.sha256
g++ -O3 -std=c++17 near.cpp -o near
python count.py >count.log
python test.py
python clean.py pilot >plog
python stream.py pilot | ./near >pilot_pairs.tsv
python split.py
python clean.py full >flog
python batch.py 2>batchlog | ./near >pairs.tsv 2>nearlog
python finish.py
sha256sum -c reference.sha256
python verify.py
python quality.py >quality.log
python paircheck.py >check.log
python stats.py >regions.log
