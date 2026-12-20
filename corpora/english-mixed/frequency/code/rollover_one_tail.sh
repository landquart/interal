#!/usr/bin/env bash
# Keep one tail lane filled as other assignments end. Never add beyond the established four Stanza workers.
set -euo pipefail
P="$1";B="$2";F="$P/annotations/primary-cached";state="$P/state";LOG="$state/primary-tail-rollover.log"
export PYTHONPATH="$B/toolkit/vendor:$state/code" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
exec 8>"$state/primary-tail-rollover.lock"
if ! flock -n 8; then exit 0; fi
count() { find "$F" -maxdepth 1 -name 'annotations-*.json' -type f | wc -l; }
while ! grep -Eq 'finished_parallel_promotions' "$state/primary-parallel-promote-recovery.log" && ! grep -q '"failures":[1-9]' "$state/primary-parallel-recovery.log"; do
 [ "$(count)" -lt 545 ] || exit 0
 sleep 16
done
# Previously tested second tail lane is not restarted here.
if ! grep -q 'Extra worker ended' "$state/primary-tail-extra-supervisor.log"; then
 echo 'Waiting for the previous optional lane to terminate before optional rollover.'
 while ! grep -q 'Extra worker ended' "$state/primary-tail-extra-supervisor.log" && ! grep -q 'finished_parallel_promotions' "$state/primary-tail-extra-promote.log"; do
  [ "$(count)" -lt 545 ] || exit 0
  sleep 16
 done
fi
printf 'Prior tail assignment ended. Keeping one tail worker alongside the ongoing main resumption.\n'
for i in 1 2 3; do
 if [ "$(count)" -ge 525 ]; then exit 0; fi
 stable=0
 while ((stable<3)); do
  avail=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)
  if ((avail>=2250000)); then stable=$((stable+1)); else stable=0; fi
  if ((stable<3)); then sleep 10; fi
 done
 read -ra CHUNKS <<< "$(python - "$state/primary-shards/clean-manifest.json" "$F" <<'PY'
import json,sys;from pathlib import Path
p,d=map(Path,sys.argv[1:]);m=json.loads(p.read_bytes())['blocks'];pg=[]
state=p.parent.parent
range_path=state/'primary-tail-extra-second-range.txt'; results=state/'primary-tail-extra-second-promote.log'; control=state/'primary-tail-extra-second-supervisor.log'
reserved=set()
if range_path.exists() and (not results.exists() or 'finished_parallel_promotions' not in results.read_text()) and (not control.exists() or 'Extra worker ended' not in control.read_text()):
 reserved=set(map(int,range_path.read_text().split()[-1].split(',')))
for r in sorted(m,key=lambda t:(-t['preliminary_words'],t['block'])):
 k=f"annotations-{r['block']:04d}"
 if r['block'] in reserved or (d/(k+'.json')).exists() or (d/(k+'.jsonl.part')).exists():continue
 pg.append(r['block'])
if len(pg)>=24:print(*pg[-min(65,len(pg)//3+8):])
PY
)"
 if [ "${#CHUNKS[@]}" -eq 0 ]; then exit 0; fi
 Q="$P/annotations/primary-tail-rollover-$i";mkdir -p "$Q"
 RANGE=$(IFS=,; echo "${CHUNKS[*]}")
 printf 'Refilled independent tail lane, pass %s: %s non-overlapping chunks far from the main frontier.\n' "$i" "${#CHUNKS[@]}"
 python "$state/code/promote_primary_tail.py" "$state/primary-shards" "$Q" "$F" "$RANGE" > "$state/primary-tail-rollover-promote-$i.log" 2>&1 &
 PROMOTER=$!
 if python "$state/code/annotate_stage4.py" --in "$state/primary-shards" --out "$Q" --models "$B/toolkit/models" --model-lock "$P/evidence/models-lock.json" --engine stanza-fast --workers 1 --only-blocks "${CHUNKS[@]}" > "$state/primary-tail-rollover-$i.log" 2>&1; then
   wait "$PROMOTER"
 else
   kill "$PROMOTER" 2>/dev/null || true
   printf 'Rollover worker interrupted, safe completed checkpoints kept; the principal workers continue.\n'
   sleep 25
 fi
done

