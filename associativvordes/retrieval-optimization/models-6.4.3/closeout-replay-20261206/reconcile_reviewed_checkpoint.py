#!/usr/bin/env python3
"""Resume two exact reviewed replays atomically; repeats do not rebuild unchanged evidence."""
import argparse, concurrent.futures, fcntl, hashlib, json, os, subprocess
from pathlib import Path

CHECKS=('index.sqlite','remaining.jsonl.gz','applied/receipt.json','rank/receipt.json',
        'rank/model-audit.jsonl.gz','rank/pending-ranking-impact.jsonl.gz',
        'rank/heritage-rank-scenarios.json','plan/plan.json','plan/work.jsonl.gz')

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def canonical(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def main(a):
    own=Path(__file__).resolve().parent
    runner=own.parent/'replay_stage643_closeout.sh'
    inputs=[p.resolve(strict=True) for p in (a.index,a.owner,a.frequency,a.lexique,a.lexik)]
    evidence={}
    for path in sorted(own.iterdir()):
        if path.is_file() and (path.suffix=='.py' or '.gz' in path.name or 'aliases' in path.name or path.name=='model-packets.tsv'):
            if path.name.startswith('applied-scope-ids'):continue
            evidence[path.name]=sha(path)
    for path in sorted(own.parent.iterdir()):
        if path.is_file() and (path.suffix=='.py' or path==runner or path.name in (
            'serial-graph-manifest.json.gz.b64.txt','reviewed-anchor-delta1.jsonl.gz.b64.txt',
            'reviewed-anchor-delta2.jsonl.gz.b64.txt','mass-documentary-delta.jsonl.gz','owner-model-review.jsonl.gz',
            'cross-source-model-frontier-ranking.jsonl.gz')):
            evidence['../'+path.name]=sha(path)
    key=hashlib.sha256(canonical({'files':evidence,'locked_inputs':list(map(sha,inputs))}).encode()).hexdigest()
    a.state.mkdir(parents=True,exist_ok=True)
    with (a.state/'lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        work=a.state/key;work.mkdir(exist_ok=True)
        sealed=work/'replay-verification.json'
        if sealed.is_file():
            record=json.loads(sealed.read_text())
            if record['key']!=key or any(sha(work/'A'/p)!=h for p,h in record['outputs'].items()):
                raise ValueError('verified checkpoint contents drifted')
            print(canonical(dict(state='unchanged',key=key,checkpoint=str(work/'A'))))
            return
        def replay(lane):
            target=work/lane
            if target.is_dir():
                if any(not (target/name).is_file() for name in CHECKS):
                    raise ValueError('existing replay is incomplete; staged outputs left untouched')
                return
            with (work/(lane+'.log')).open('wb') as log:
                subprocess.run(['bash',str(runner),*map(str,inputs),str(target.resolve())],stdout=log,stderr=subprocess.STDOUT,check=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(replay,('A','B')))
        checks={name:sha(work/'A'/name) for name in CHECKS}
        if checks!={name:sha(work/'B'/name) for name in CHECKS}:
            raise ValueError('replay parity failed; both outputs retained for diagnosis')
        meta=json.loads((work/'A'/'rank'/'receipt.json').read_text())
        record={'key':key,'outputs':checks,'checkpoint':str(work/'A'),'production_changed':False,
                'accepted_as_complete':False,'counts':meta['counts']}
        tmp=sealed.with_suffix('.tmp')
        tmp.write_text(canonical(record)+'\n')
        os.replace(tmp,sealed)
        print(canonical(dict(state='verified_replay',**record)))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('index','owner','frequency','lexique','lexik','state'):
        p.add_argument('--'+n,type=Path,required=True)
    main(p.parse_args())
