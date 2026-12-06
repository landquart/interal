"""Reconcile source-locked raw profiles and exact residual scopes without mutating inputs."""
import argparse, collections, json, sqlite3
from pathlib import Path
from rank_closeout_frequency import read,dump,digest
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('index','frequency','out'): p.add_argument('--'+x,type=Path,required=True)
    a=p.parse_args(); c=read(a.index); f=read(a.frequency)
    profiles=dict(c.execute('select id,payload from ipm_lexeme'))
    assert len(profiles)==f.execute('select count(*) from lexeme').fetchone()[0]
    assert all(profiles[i]==x for i,x in f.execute('select id,payload from lexeme'))
    assert dict(c.execute('select id,payload from ipm_source'))==dict(f.execute('select id,payload from source'))
    sources=dict(((l,w,s),(lo,hi,o,st,json.loads(p))) for l,w,s,lo,hi,o,st,p in
          c.execute('select language,word,source_id,lower_ipm,upper_ipm,observed_ipm,state,payload from ipm_spelling'))
    assert len(sources)==sum(len(json.loads(x)['sources']) for x, in f.execute('select payload from spelling'))
    assert all(sources[l,w,s]==(*y['IPM'],y['observed_exact_spelling_IPM'],y['state'],y)
            for l,w,x in f.execute('select language,word,payload from spelling')
            for s,y in json.loads(x)['sources'].items())
    bound=set(i for i, in c.execute('select membership_id from binding'))
    owner={i:(status,target,json.loads(p)) for i,status,target,p in c.execute('select * from owner_model_resolution')}
    protected=set(i for i, in c.execute('select id from residual'))
    rows=[]; counts=collections.Counter()
    for i,p in f.execute('select scope,payload from pending order by scope'):
        if i in bound or (i in owner and owner[i][1]):continue
        r=json.loads(p)
        if r['id']!=i:raise ValueError('pending identity drift')
        if i in owner:
            status,target,evidence=owner[i]
            assert status=='reviewed_source_disagreement' and target is None and r['lexeme']==evidence['lexeme']
            r.update(authority='owner_model_reviewed_conflict',review_status=status,alternative_models=evidence['alternative_models'])
            counts['owner_conflicts']+=1
        else:
            assert r['authority']!='owner_model_pending'
            counts['protected' if i in protected else 'ordinary']+=1
        r['protected']=i in protected
        rows.append(r)
    dump(a.out,rows)
    print(json.dumps({'counts':dict(counts),'queue_sha256':digest(a.out),'ipm_lexemes_exact':len(profiles),
                      'ipm_spellings_exact':len(sources),'sources_exact':f.execute('select count(*) from source').fetchone()[0]}))
if __name__=='__main__':main()
