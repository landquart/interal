#!/usr/bin/env python3
"""Bind existing owner decisions to native or reviewed documentary readings.
No global lexical merge, independent label, or automatic membership promotion.
"""
import argparse, hashlib, json, sqlite3, unicodedata
from pathlib import Path
PIN = '15cc7e662b8125ca14619ecb7b497269f7e4ceea7ddc3dce1ce195c7eb7181db'

def sha(b): return hashlib.sha256(b).hexdigest()
def canon(x): return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
def check(x, reason):
    if not x: raise ValueError(reason)
def key(row): return tuple(row[k] for k in ('family_id','element_id','target','language','lemma','reading_id'))
def compile_scopes(db, supplement):
    check(sha(db.read_bytes()) == PIN, 'dual reading store pin')
    data = json.loads(supplement.read_text())
    families = {r[2]:r for r in data['families']}
    check(len(families) == len(data['families']), 'duplicate family metadata')
    reviewed = {r['task']:r for r in data['readings']}
    check(len(reviewed) == len(data['readings']), 'duplicate documentary review')
    d=sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    results=[]
    for t,f,g,l,w,decision,locator,gloss,status in d.execute('select * from owner_task order by id'):
        fi,ei,form,meaning,kind=families[f]
        check((form,meaning)==(f,g) and kind=='root','exact family meaning')
        exact=d.execute("select edition,reading_id from all_owner_reading where task_id=? and status='exact_owner_scope'",(t,)).fetchall()
        if exact:
            check(len(exact)==1 and t not in reviewed, 'native scope conflict')
            edition,rid=exact[0]; prefix='de_' if edition=='de' else ''
            r=d.execute(f'select a.language,a.word,a.pos,a.line,a.raw_sha256,r.slot,r.glosses from {prefix}article a join {prefix}reading r using(line) where r.id=?',(rid,)).fetchone()
            check(r is not None and r[:2]==(l,w) and gloss in json.loads(r[6]),'native source identity')
            evidence={'type':'native_reading','edition':edition,'line':r[3],'slot':r[5],'raw_sha256':r[4],'pos':r[2],'gloss':gloss,'original_locator':locator}
        else:
            x=reviewed.pop(t)
            check((x['family'],x['target'],x['language'],x['lemma'],x['decision'])==(f,g,l,w,decision),'documentary scope mismatch')
            check(x['entry'].startswith('https://') and x['locator'] and x['meaning'] and x['sources'] and x['raw_source_sha256'] is None,'documentary evidence')
            rid='documentary:reading:'+sha(canon({k:x[k] for k in ('publisher','entry','locator','language','lemma','pos','meaning')}))
            evidence={'type':'reviewed_documentary_summary','receipt_sha256':sha(canon(x)),'documentary_review':x,'raw_source_sha256':None}
        results.append({'task':t,'family_id':fi,'element_id':ei,'kind':kind,'form':form,'target':g,'language':l,'lemma':w,'reading_id':rid,'owner_decision':decision,'authority':'project_owner','evidence':evidence,'canonical_lexeme_id':None,'canonical_sense_id':None,'head_id':None,'A':None,'P':None,'automatic_promotion':False})
    check(not reviewed,'unused review'); d.close()
    check(len(results)==16 and len({key(r) for r in results})==16,'owner scope uniqueness')
    return results

def lookup(rows, query):
    hits=[r for r in rows if key(r)==tuple(query)]
    check(len(hits)<=1,'ambiguous decision'); return hits[0]['owner_decision'] if hits else None

def verify(rows):
    counts={'include':0,'exclude':0}; negative=0
    for r in rows:
        k=key(r); check(lookup(rows,k)==r['owner_decision'],'owner decision');counts[r['owner_decision']]+=1
        for i in range(len(k)):
            bad=list(k);bad[i]+=':other';check(lookup(rows,bad) is None,'scope spillover');negative+=1
        for other in rows:
            if key(other)!=k:
                bad=(*k[:-1],other['reading_id']);check(lookup(rows,bad) is None,'different source reading');negative+=1
    check(counts=={'include':9,'exclude':7},'owner decision count')
    return {'decisions':counts,'exact_native':sum(r['evidence']['type']=='native_reading' for r in rows),'reviewed_documentary':sum(r['evidence']['type']=='reviewed_documentary_summary' for r in rows),'scope_negative_controls':negative,'confirmed_new_memberships':0,'independent_quality':None}

def main():
    p=argparse.ArgumentParser();p.add_argument('db',type=Path);p.add_argument('supplement',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    rows=compile_scopes(a.db,a.supplement);tests=verify(rows)
    payload={'schema':'stage61-owner-scoped-ledger/1','source_store_sha256':PIN,'supplement_sha256':sha(a.supplement.read_bytes()),'rows':rows,'tests':tests,'scientific_acceptance':False,'production_changed':False}
    raw=canon(payload)+b'\n';a.output.parent.mkdir(parents=True,exist_ok=True);tmp=a.output.with_suffix('.partial');tmp.write_bytes(raw);tmp.replace(a.output)
    print(json.dumps({'sha256':sha(raw),'bytes':len(raw),**tests},ensure_ascii=False))
if __name__=='__main__':main()
