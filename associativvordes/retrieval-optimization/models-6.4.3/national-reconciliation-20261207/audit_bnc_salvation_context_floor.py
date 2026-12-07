#!/usr/bin/env python3
"""Independent preservation and ranking audit for exact BNC context evidence."""
import argparse,itertools,json,sqlite3
from pathlib import Path
from apply_bnc_salvation_context_floor import BASE,PROOF,S
from reconcile_national_formation import canon,digest,require
TABS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
def run(old,now,lane,packet):
    require(digest(old)==BASE[lane] and digest(packet)==PROOF,'input or proof diverges')
    ps=[json.loads(line) for line in packet.read_text().splitlines()]
    targets={'lex':{r['base']['lexeme'] for r in ps},'scope':{r['base']['membership'] for r in ps},'model':{r['base']['model'] for r in ps}}
    d={}
    unchanged=[]
    with sqlite3.connect(now.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={k:v for k,v in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        new={k:v for k,v in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(new==defs,'schema changed')
        for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            q='"'+t+'"'; counts=0
            for a,b in itertools.zip_longest(db.execute('select * from old.'+q),db.execute('select * from main.'+q)):
                if a==b:continue
                require(a is not None and b is not None and (a[0]==b[0]),'identity changed')
                counts+=1
                if t=='ipm_lexeme':
                    require(a[0] in targets['lex'] and a[:3]==b[:3] and a[3]<b[3]<=b[4]<=a[4],'not a documented tighter candidate range')
                elif t=='ipm_lexeme_source':
                    require(a[:4]==b[:4] and a[0] in targets['lex'] and a[1]==S and a[4]<b[4]<=b[5]==a[5] and a[6:8]==b[6:8] and a[6] is None,'unapproved point or scope in source observations')
                    oldp,newp=map(json.loads,(a[-1],b[-1]))
                    require(newp['proofs'][:-1]==oldp['proofs'] and not newp['sense_IPM_certified'],'source provenance changed')
                elif t=='stage643_membership_ipm':
                    require(a[:3]==b[:3] and a[0] in targets['scope'] and a[1]==S and a[3]<b[3]<=b[4]==a[4] and a[5:7]==b[5:7] and a[5] is None,'source membership finding changed rather than floor')
                elif t in ('binding','direct_preferred_model'):
                    require(a[0] in targets['scope'] and a[:2]==b[:2] and all(x==y for x,y in zip(a[2:3],b[2:3])) if t=='direct_preferred_model' else a[0] in targets['scope'] and a[:2]==b[:2],'binding or permission drift')
                elif t=='stage643_frequency_replay':
                    aa,bb=map(json.loads,(a[-1],b[-1]))
                    require(a[0] in targets['lex'] and aa['F'][0]<bb['F'][0]<=bb['F'][1]<=aa['F'][1],'not a narrower replay interval')
                elif t in TABS:
                    aa,bb=map(json.loads,(a[-1],b[-1]))
                    require(a[0] in targets['model'] and not bb['global_certified'] and not bb['coverage_complete'],'unproven completeness')
                    require(all(aa[k]==bb[k] for k in ('open_prior_competitors','open_internal_competitors','open_external_competitors')),'other competition dropped')
                    floor=max(x['F'][0] for x in bb['documented_candidates'])
                    pos=sorted(x['lexeme'] for x in bb['documented_candidates'] if x['F'][1]>=floor)
                    require(pos==bb['possible_documented_representatives'] and
                            bb['documented_representative']==(pos[0] if len(pos)==1 else None),'invalid strict interval dominance')
                    for ca,cb in zip(aa['documented_candidates'],bb['documented_candidates'],strict=True):
                        if cb['lexeme'] not in targets['lex']:require(ca==cb,'independent documented competitor modified')
                elif t=='stage643_current_recorded_pool':
                    aa,bb=map(json.loads,(a[-1],b[-1]))
                    require(a[:2]==b[:2] and a[1] in targets['model'] and aa['recorded_competitors']==bb['recorded_competitors']
                            and not bb['global_certified'] and not bb['coverage_complete'],'recorded competitor corpus or certification changed')
                    if bb['strict_recorded_representative']:
                        require(all(bb['representative_F_lower']>v[-1] for v in bb['recorded_competitors']),'not strictly above recorded competitor')
                else:raise ValueError('unrelated table modified: '+t)
            if counts:d[t]=counts
            else:unchanged.append(t)
    return dict(lane=lane,input_sha256=digest(old),output_sha256=digest(now),table_changes=d,original_tables_unchanged=sorted(unchanged),
                source_points_added=0,production_changed=False,global_certified=0)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('now',type=Path)
    p.add_argument('lane',choices=tuple(BASE));p.add_argument('packet',type=Path)
    a=p.parse_args();print(canon(run(a.old,a.now,a.lane,a.packet)))
