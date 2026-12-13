"""Partition a verified D407 review into provisional choices and outstanding work."""
from pathlib import Path
from collections import Counter
import json,sys

def write(file,data):
    print(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')),file=file)

def export(src,dst):
    dst.mkdir()
    for table,n,leaders in [('stage643_model_rank',4008,2249),('stage643_working_rank',4009,2250)]:
        path=dst/table
        path.mkdir()
        counts=Counter()
        seen=set()
        with (path/'provisional.jsonl').open('w') as choices,(path/'review.jsonl').open('w') as queue:
            for row in map(json.loads,(src/(table+'.jsonl')).open()):
                model=row['model']
                assert model not in seen and not row['global_certified']
                seen.add(model)
                bounds=row['bounds']
                candidates=sorted(k for k,(_,hi) in bounds.items() if not any(lo>hi for lo,_ in bounds.values()))
                assert candidates==row['possible']
                leader=candidates[0] if len(candidates)==1 else None
                assert leader==row['documented']
                if leader is not None:
                    floor=bounds[leader][0]
                    assert all(c[-1]>=floor for c in row['retained'])
                    state='recorded_competition' if row['retained'] else 'check_coverage'
                    write(choices,dict(model=model,language=row['language'],lexeme=leader,F=bounds[leader],
                                       reason=state,global_certified=False))
                else:
                    state='overlap' if candidates else 'empty'
                    if not candidates: print('EMPTY',table,model)
                counts[state]+=1
                write(queue,dict(model=model,language=row['language'],reason=state,possible=candidates,
                                 retained=row['retained'],global_certified=False))
        assert len(seen)==n and counts['check_coverage']+counts['recorded_competition']==leaders
        assert counts['empty']==1 and counts['overlap']==1758
        print(table,dict(counts))
        with (path/'counts.json').open('w') as f: write(f,counts)
if __name__=='__main__': export(*map(Path,sys.argv[1:]))
