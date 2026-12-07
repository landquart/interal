#!/usr/bin/env python3
"""Independent all-row audit for lexical and one typed comparison bound."""
import argparse, itertools, json, sqlite3
from pathlib import Path
from apply_ru_reporter_and_maneuver_bounds import STAGE, BASE, PIN, TABS, KEY, MANU, REF
from reconcile_national_formation import canon, digest, require

def audit(old,now,lane,packet):
    require(digest(old)==BASE[lane] and digest(packet)==PIN,'independent input lock mismatch')
    cases=json.loads(packet.read_bytes())['projections'][lane]
    lex={c['lexeme']:c for c in cases.values() if c['lexeme']}
    scopes={s['scope'] for c in cases.values() for s in c['admitted_scopes']}
    models={s['model'] for c in cases.values() for s in c['admitted_scopes']}
    permitted={'ipm_lexeme':lex,'stage643_frequency_replay':lex,'ipm_lexeme_source':lex,
               'binding':scopes,'direct_preferred_model':scopes,'stage643_membership_ipm':scopes,
               'stage643_model_rank':models,'stage643_working_rank':models}
    preserved=[];counts={}
    with sqlite3.connect(now.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as old',(old.resolve().as_uri()+'?mode=ro',))
        defs={k:v for k,v in db.execute("select name,sql from old.sqlite_schema where name not like 'sqlite_%'")}
        new={k:v for k,v in db.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
        require(new.keys()-defs.keys()=={STAGE} and all(new[k]==v for k,v in defs.items()),'unplanned schema drift')
        for t, in db.execute("select name from old.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
            q='"'+t+'"'; n=0
            for a,b in itertools.zip_longest(db.execute('select * from old.'+q),db.execute('select * from main.'+q)):
                if a==b:continue
                require(a is not None and b is not None and (
                    (t in permitted and a[0]==b[0] and a[0] in permitted[t]) or
                    (t=='stage643_current_recorded_pool' and a[:2]==b[:2] and a[1] in models)),'unrelated row changed: '+t)
                n+=1
                if t=='ipm_lexeme':
                    require(a[:3]==b[:3] and a[3]<=b[3]<=b[4]<=a[4],'not a narrower lexical interval')
                elif t=='ipm_lexeme_source':
                    require(a[:4]==b[:4] and a[6:8]==b[6:8] and a[6] is None,'unapproved point or scope in source observations')
                    oldp,newp=map(json.loads,(a[-1],b[-1]))
                    expect=lex[a[0]]['frequency_evidence'][a[1]]
                    require(list(a[4:6])==expect['prior_IPM'] and b[4]==expect['new_IPM'][0] and (b[5]==expect['new_IPM'][1] or abs(b[5]-expect['new_IPM'][1])<2e-6) and
                            newp['proofs'][:-1]==oldp['proofs'] and not newp['proofs'][-1]['sense_IPM_certified'],'existing source evidence drift')
                elif t=='stage643_membership_ipm':
                    require(a[:3]==b[:3] and a[5:7]==b[5:7] and a[5] is None,'source membership finding changed rather than bound')
                elif t=='binding':
                    require(a[:2]==b[:2] and a[4]==b[4] and a[2]<=b[2]<=b[3]<=a[3],'binding or interval changed unexpectedly')
                elif t in TABS:
                    aa,bb=map(json.loads,(a[-1],b[-1]))
                    require(not bb['global_certified'] and not bb['coverage_complete'],'global claim unrelated to scope')
                    require(all(aa[k]==bb[k] for k in ('open_prior_competitors','open_internal_competitors','open_external_competitors')),'other competition dropped')
                    floor=max(x['F'][0] for x in bb['documented_candidates'])
                    pos=sorted(x['lexeme'] for x in bb['documented_candidates'] if x['F'][1]>=floor)
                    require(pos==bb['possible_documented_representatives'] and
                            bb['documented_representative']==(pos[0] if len(pos)==1 else None),'invalid strict interval dominance')
                    for ca,cb in zip(aa['documented_candidates'],bb['documented_candidates'],strict=True):
                        if cb['lexeme'] not in lex:require(ca==cb,'independent documented competitor changed')
                elif t=='stage643_current_recorded_pool':
                    aa,bb=map(json.loads,(a[-1],b[-1]))
                    require(not bb['global_certified'] and not bb['coverage_complete'],'unproven completeness')
                    for ca,cb in zip(aa['recorded_competitors'],bb['recorded_competitors'],strict=True):
                        if ca!=cb: require(a[1]==MANU and ca[:3]==cb[:3] and ca[:2]==['external',REF] and cb[-1]<ca[-1],'unrelated comparison changed')
                    win=bb['strict_recorded_representative']
                    if win:
                        require(all(bb['representative_F_lower']>v[-1] for v in bb['recorded_competitors']),'not strictly above recorded competitor')
            if n: counts[t]=n
            else:preserved.append(t)
        r={m:json.loads(p)[KEY] for m,p in db.execute('select model,payload from stage643_model_rank') if m in models}
        require(not any(r.values()),'no new leader from partial comparison clearing')
    return dict(lane=lane,input_sha256=digest(old),output_sha256=digest(now),table_changes=counts,original_tables_unchanged=sorted(preserved),
                exact_rank_results=r,source_point_changes=0,production_changed=False,global_certified=0)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('now',type=Path)
    p.add_argument('lane',choices=tuple(BASE));p.add_argument('packet',type=Path)
    a=p.parse_args();print(canon(audit(a.old,a.now,a.lane,a.packet)))
