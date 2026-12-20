#!/usr/bin/env bash
# Independent optional tail worker: no model change; monitor its own process group only.
set -euo pipefail
P="$1";B="$2";F="$P/annotations/primary-cached"; Q="$P/annotations/primary-tail-extra-second"
export PYTHONPATH="$B/toolkit/vendor:$P/state/code" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$Q"
exec 8>"$Q/run.lock"
if ! flock -n 8; then exit 0; fi
sample() { awk '/^MemAvailable:/{print $2}' /proc/meminfo; }
stable=0
while ((stable<3)); do
 avail=$(sample)
 if ((avail>=3250000)); then stable=$((stable+1)); else stable=0; fi
 if ((stable<3)); then sleep 12; fi
done
read -ra CHUNKS <<< "$(python - "$P/state/primary-shards/clean-manifest.json" "$F" <<'PY'
import json,sys;from pathlib import Path
p,d=map(Path,sys.argv[1:]);m=json.loads(p.read_bytes())['blocks']
l=[r['block'] for r in sorted(m,key=lambda t:(-t['preliminary_words'],t['block']))[-145:-70] if not (d/f"annotations-{r['block']:04d}.json").exists()]
print(*l)
PY
)"
if [ "${#CHUNKS[@]}" -eq 0 ]; then exit 0; fi
RANGE=$(IFS=,; echo "${CHUNKS[*]}")
printf 'Disjoint extra worker assigned %s blocks after 3 safe memory measurements\n' "${#CHUNKS[@]}"
printf 'priority-tail-middle %s\n' "$RANGE" > "$P/state/primary-tail-extra-second-range.txt"
python "$P/state/code/promote_primary_tail.py" "$P/state/primary-shards" "$Q" "$F" "$RANGE" >> "$P/state/primary-tail-extra-second-promote.log" 2>&1 &
PROMOTER=$!
setsid python "$P/state/code/annotate_stage4.py" --in "$P/state/primary-shards" --out "$Q" --models "$B/toolkit/models" --model-lock "$P/evidence/models-lock.json" --engine stanza-fast --workers 1 --only-blocks "${CHUNKS[@]}" >> "$P/state/primary-tail-extra-second.log" 2>&1 &
job=$!
was_low=0
while kill -0 "$job" 2>/dev/null; do
 avail=$(sample)
 if ((avail<750000)); then was_low=$((was_low+1)); else was_low=0; fi
 if ((was_low>=2)); then
  printf 'Additional worker paused to protect the principal run: memory %s KiB\n' "$avail"
  kill -TERM -- "-$job" 2>/dev/null || true
  break
 fi
 sleep 6
done
if wait "$job"; then wait "$PROMOTER"; else kill "$PROMOTER" 2>/dev/null || true; echo 'Extra worker ended; unchanged main workers can finish remaining inputs.'; fi

