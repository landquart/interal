#!/usr/bin/env python3
"""Independent consistency audit for a directly rescanned 6.4.3 result."""
import argparse, collections, gzip, hashlib, json, sqlite3
from pathlib import Path
from contextlib import closing

def require(v,msg):
    if not v: raise ValueError(msg)
def read(p):
    with gzip.open(p,'rt',encoding='utf8') as f: yield from map(json.loads,f)
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)

def audit(result, original):
    receipt=json.loads((result/'full-scan-receipt.json').read_text())
    require(receipt['full_raw_bytes_rescanned'] and receipt['raw_sources_verified']==23 and receipt['raw_source_rows_scanned']==8250110,'raw source census')
    require(sha(original)==receipt['input_index_sha256'],'input pin')
    for name,digest in receipt['output_hashes'].items(): require(sha(result/name)==digest,'output pin '+name)
    with closing(sqlite3.connect(result/'index.sqlite')) as c, closing(sqlite3.connect(original.resolve().as_uri()+'?mode=ro',uri=True)) as old:
        require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity')
        cfg={i:json.loads(p)['lock'] for i,p in c.execute('select id,payload from ipm_source')}
        require(len(cfg)==23 and sum(x['records'] for x in cfg.values())==8250110,'lock census')
        # Source spelling ledger: complete fresh observations, no drift from pinned input.
        n=0
        for l,w,sid,p,q in c.execute('select a.language,a.word,a.source_id,a.payload,b.payload from ipm_spelling a left join stage643_spelling_rescan b using(language,word,source_id)'):
            require(q is not None,'missing fresh spelling');x=json.loads(q);require(x.pop('source_sha256')==cfg[sid]['sha256'],'source SHA drift')
            prev=json.loads(p);require(all(prev.get(k)==v for k,v in x.items()),'raw observation drift');n+=1
        require(n==58053 and c.execute('select count(*) from stage643_spelling_rescan').fetchone()[0]==n,'spelling census')
        # Per-lexeme pairs, raw observations, bounds, points and the output export.
        ipm={};states=collections.Counter();counts=collections.Counter();languages=collections.defaultdict(collections.Counter)
        for i,sid,l,w,lo,hi,point,sp,state,q in c.execute('select a.lexeme_id,a.source_id,a.language,a.word,a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,a.observed_spelling_ipm,a.state,b.payload from ipm_lexeme_source a left join stage643_ipm_rescan b using(lexeme_id,source_id)'):
            require(q is not None,'missing fresh pair');raw=json.loads(q);require(raw['source_sha256']==cfg[sid]['sha256'],'source pin');require(raw['observed_exact_spelling_IPM']==sp,'spelling IPM mismatch')
            require(lo>=raw['IPM'][0] and (raw['IPM'][1] is None or (hi is not None and hi<=raw['IPM'][1])) and (hi is None or lo<=hi),'lexical bound outside observation')
            require(point is None or (lo==hi==point),'point mismatch')
            key=i,sid;require(key not in ipm,'duplicate pair');ipm[key]={'IPM':[lo,hi],'state':state,'lexical_point_ipm':point,'raw_observation':raw}
            states[state]+=1;counts['pairs']+=1;counts['exact_spelling_IPM']+=sp is not None;counts['verified_lexical_points']+=point is not None;counts['equal_bounds']+=lo==hi;counts['unknown_upper']+=hi is None;counts['finite_upper']+=hi is not None
            g=languages[l];g['pairs']+=1;g['exact_spelling_IPM']+=sp is not None;g['verified_lexical_points']+=point is not None;g['unknown_upper']+=hi is None
        seen=set()
        for r in read(result/'all-lexeme-source-IPM.jsonl.gz'):
            key=r['lexeme'],r['source'];require(key in ipm and key not in seen and not r['conflict'],'export identity/conflict');require(all(r[k]==v for k,v in ipm[key].items()),'IPM export mismatch');seen.add(key)
        require(seen==set(ipm) and len(seen)==56650,'source pair census')
        # Compare actual numeric inputs, not JSON integer/float serialization.
        for t in ('ipm_lexeme_source','ipm_spelling','membership','binding','model','owner_model_resolution','residual','direct_model_review','stage643_working_formation'):
            q='select * from '+t+' order by 1,2' if t not in ('owner_model_resolution',) else 'select * from '+t+' order by 1'
            require(c.execute(q).fetchall()==old.execute(q).fetchall(),'unexpected prior row change '+t)
        fcount=0
        for i,r,p in c.execute('select a.id,b.payload,a.payload from ipm_lexeme a left join stage643_frequency_replay b on a.id=b.lexeme_id'):
            require(r is not None,'missing F projection');r=json.loads(r);p=json.loads(p)
            require(all(r[k]==p[k] for k in ('F','IPM','categories','source_F','typed_frequency','word','language')),'frequency projection mismatch')
            fcount+=1
        require(fcount==14440,'F census')
        # Materialized membership frequency frame: exact identity and values.
        query='select b.membership_id,s.source_id,s.lexeme_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.observed_spelling_ipm,s.state from binding b join membership m on b.membership_id=m.id join ipm_lexeme_source s on m.lexeme_id=s.lexeme_id order by 1,2'
        bound=c.execute(query).fetchall();require(bound==c.execute('select * from stage643_membership_ipm order by scope,source_id').fetchall() and len(bound)==32859,'membership IPM mismatch')
        require(not c.execute('select 1 from binding b join membership m on b.membership_id=m.id join ipm_lexeme l on l.id=m.lexeme_id where b.F_lower!=l.F_lower or b.F_upper!=l.F_upper or b.typed_frequency!=json_extract(l.payload,\'$.typed_frequency\') limit 1').fetchone(),'binding F drift')
        ranks={}
        for table,name in [('stage643_model_rank','F-only-representatives.jsonl.gz'),('stage643_working_rank','working-F-only-representatives.jsonl.gz')]:
            prior={k:json.loads(p) for k,p in c.execute('select model,payload from '+table)};seen=set();k=collections.Counter()
            for r in read(result/name):
                mid=r['model'];require(mid in prior and mid not in seen,'rank identity');seen.add(mid);o=prior[mid];pool=r['candidates'];floor=max((v[0] for v in pool.values()),default=0);poss=sorted(i for i,v in pool.items() if v[1]>=floor);win=poss[0] if len(poss)==1 else None
                require(r['possible_representatives']==poss and r['representative_in_bound_pool']==win and r['F']==[floor,max((v[1] for v in pool.values()),default=0)],'ranking calculation mismatch')
                require(r['representative_in_bound_pool']==o['documented_representative'] and poss==o['possible_documented_representatives'] and r['F']==o['frequency_bounds'] and pool=={x['lexeme']:x['F'] for x in o['documented_candidates']},'rank projection mismatch')
                require(not r['global_certified'] and not o['global_certified'],'unsupported global certificate');k['models']+=1;k['unique']+=win is not None;k['multiple']+=len(poss)>1;k['empty']+=not poss;k['strict_recorded_pool']+=o['strict_representative_within_documented_and_recorded_residual_pool'] is not None;k['captured_prior_coverage']+=o['captured_representative_with_previous_coverage'] is not None
            require(seen==set(prior),'rank coverage');ranks[table]=dict(k)
        require(ranks['stage643_model_rank']['models']==3715 and ranks['stage643_working_rank']['models']==3716,'model census')
        return {'schema':'stage643-direct-raw-independent-audit/1','all_checks_passed':True,'raw_sources':23,'raw_rows':8250110,'spelling_observations':n,'frequency_counts':dict(counts),'states':dict(states),'by_language':{l:dict(g) for l,g in sorted(languages.items())},'F_recomputed_and_verified':fcount,'membership_IPM_assignments':len(bound),'rank_counts':ranks,'numeric_IPM_rows_changed':0,'raw_spelling_disagreements':0,'owner_decisions_changed':0,'production_changed':False,'global_certified':0,'stage_completed':False,'index_sha256':sha(result/'index.sqlite')}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('result',type=Path);p.add_argument('original',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();r=audit(a.result,a.original);s=json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+'\n';print(s,end='')
    if a.out:a.out.write_text(s,encoding='utf8')
