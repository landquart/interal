#!/usr/bin/env python3
"""Independent protected schema, row, and exact rank-evidence preservation check."""
import argparse, itertools, json, sqlite3
from pathlib import Path
from reconcile_national_formation import canon, digest, require
from integrate_national_competitor_evidence import load
T='stage643_national_competitor_evidence'
BASE={'less':'9b51ae8952c1f4d3907dee4f66af593ad34537123729bf904d74a56a00de27e5','cond':'60f84a2319a4ae9868661770fa08e8a0a32ac6a8f79098513307e9bcdb6a6cc1'}
P='a6b775ca24305a55dec80c9f5b960bd0e4c312e5fa7e5b4026f3e75160e15e1c'

def audit(old,now,packet,lane):
    import hashlib
    require(digest(old)==BASE[lane] and digest(packet)==P,'input checkpoint changed')
    expected={(e['model'],e['reference'],a['dictionary_sense']):(a,e) for a in load(packet)
              for e in a['exact_competitor_links'] if e['projection']==lane}
    require(len(expected)==(30 if lane=='less' else 9),'wrong documentary input size')
    with sqlite3.connect(now.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={k:v for k,v in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        new={k:v for k,v in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(new==defs,'schema changed')
        preserve=[]
        for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            if t==T:continue
            q='"'+t+'"'
            require(all(a==b for a,b in itertools.zip_longest(db.execute('select * from old.'+q),db.execute('select * from main.'+q))),
                    'non-proof table changed '+t)
            preserve.append(t)
        prior={row[:3]:row[3] for row in db.execute('select * from old.'+T)}
        all_new={row[:3]:row[3] for row in db.execute('select * from main.'+T)}
        require(all(all_new[k]==p for k,p in prior.items()) and all_new.keys()-prior.keys()==expected.keys(),'proof set changed unexpectedly')
        for k,(a,e) in sorted(expected.items()):
            v=json.loads(all_new[k]);m,ref,ss=k
            w=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
            r=json.loads(w)
            require(hashlib.sha256(w.encode()).hexdigest()==e['pool_sha256'] and
                    r['recorded_competitors'][e['source_rank_ordinal']]==e['source_rank_record'] and
                    ref==a['word']+'\t'+a['pos'] and not any(v[z] for z in ('admitted','frequency_changed','other_senses_excluded_or_decided')),
                    'exact proof scope mismatch: '+ref)
    return dict(lane=lane,input_sha256=digest(old),output_sha256=digest(now),
                proof_packet_sha256=P,exact_comparison_links=len(expected),preserved_existing_proofs=len(prior),
                all_original_other_tables_unchanged=len(preserve),membership_or_frequency_or_rank_changes=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('now',type=Path)
    p.add_argument('packet',type=Path);p.add_argument('lane',choices=tuple(BASE));a=p.parse_args()
    print(canon(audit(a.old,a.now,a.packet,a.lane)))
