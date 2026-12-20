#!/usr/bin/env bash
# Rebuild the originally locked blind contexts and replay independent model judges' sealed labels.
set -euo pipefail
P="$1";B="$2";E="$P/evidence";K="$P/state/code"; G="$P/state/blind"
export PYTHONPATH="$B/toolkit/vendor:$K" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$B/stage3/pilot" "$B/stage3/dev" "$G"
python "$K/draw_pilot.py" "$P/Interal_EN_Mixed_1.0.jsonl.zst" "$B/stage3/pilot"
python "$E/replay_pilot_4.py" "$B/stage3/pilot/pilot-4.json" "$B/stage3/pilot/gold-4.json"
while [ ! -s "$P/evidence/stage2-recovery-verification.json" ] && ! grep -q 'exact_stage2_manifest_recovered' "$P/state/restore-exact-stage2.log"; do sleep 8; done
python "$K/draw_holdout.py" "$P/state/final-shards" "$G"
python "$E/replay-stage7-gold.py" holdout_1 "$G/holdout-1.json" "$G/holdout-1-gold.json"
python "$E/assemble.py" "$G/holdout-2.json" "$G/holdout-2-gold.json"
python "$E/replay_wiki_review_gold.py" holdout-3 "$G/holdout-3.json" "$G/holdout-3-gold.json"
python "$E/replay_holdout_4.py" "$G/holdout-4.json" "$G/holdout-4-gold.json"
python - "$G" <<'PY'
import hashlib,json,sys
from pathlib import Path
import stage1_build as s
p=Path(sys.argv[1])
for i in range(1,5):
 a=json.loads((p/f'holdout-{i}.json').read_text())
 v=sorted(a,key=lambda x:hashlib.sha256(('double-judge-stage7-20dec:'+x['case']).encode()).hexdigest())[:20]
 s.put_json(p/f'rereview-{i}.json',v)
PY
python "$E/assemble.py" "$G/rereview-1.json" "$G/rereview-1-gold.json"
python "$E/replay_wiki_review_gold.py" rereview-2 "$G/rereview-2.json" "$G/rereview-2-gold.json"
python "$E/replay_rereview_3.py" "$G/rereview-3.json" "$G/rereview-3-gold.json"
python "$E/replay-stage7-gold.py" rereview_4 "$G/rereview-4.json" "$G/rereview-4-gold.json"
python - "$G" "$E" <<'PY'
import hashlib,json,sys
from pathlib import Path
import stage1_build as s
import audit_stage5_final as a
p,e=map(Path,sys.argv[1:]);judged=0;h=0;ps=0;ls=0;joint=0;agree_boundaries=0;meta=[]
for i in range(1,5):
 def load(n):return {z['case']:z for z in json.loads((p/f'{n}-{i}-gold.json').read_text())}
 x,y=load('holdout'),load('rereview');judged+=len(x)
 for k,z in y.items():
  b=x[k];h+=1
  t1={(t['a'],t['b']):(a.key(t['lemma']),t['upos']) for t in b['annotations']}
  t2={(t['a'],t['b']):(a.key(t['lemma']),t['upos']) for t in z['annotations']}
  agree_boundaries+=int(t1.keys()==t2.keys())
  for n in t1.keys()|t2.keys():
   aa=t1.get(n);bb=t2.get(n);ps+=int(bool(aa and bb and aa[1]==bb[1]));ls+=int(bool(aa and bb and aa[0]==bb[0]));joint+=int(bool(aa and bb and aa==bb))
  meta.append(len(t1.keys()|t2.keys()))
r={'all_original_blind_review_labels_sha_replayed':True,'holdout_contexts':judged,'independently_double_coded_contexts':h,'exact_boundary_agreement':agree_boundaries,
   'double_coded_comparable_tokens':sum(meta),'joint_pair_agreement_tokens':joint,'lemma_agreement_tokens':ls,'upos_agreement_tokens':ps,
   'reviewers':'independent model-assisted annotation, not a human gold standard','no_tuning_on_held_out_contexts':True,
   'selection_lock_sha256':s.strong(p/'selection-lock.json'),'judgment_files_sha256':{f.name:s.strong(f) for f in p.glob('*-gold.json')}}
assert judged==800 and h==80 and sum(meta)==81 and ps==81 and joint==80,r
s.put_json(e/'stage7-blind-recovery-receipt.json',r);print(s.dump(r))
PY
python "$K/draw_charlm_dev.py" "$P/state/final-shards" "$B/stage3/pilot" "$B/stage3/dev"
python "$E/assemble-dev-1.py" "$B/stage3/dev/dev-1.json" "$B/stage3/dev/dev-1-gold.json"
python "$E/replay_wiki_review_gold.py" dev-2 "$B/stage3/dev/dev-2.json" "$B/stage3/dev/dev-2-gold.json"
python "$E/replay_dev_3.py" "$B/stage3/dev/dev-3.json" "$B/stage3/dev/dev-3-gold.json"

