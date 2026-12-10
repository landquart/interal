#!/usr/bin/env python3
"""Compare every D337 residual source slot to exact original V181 and intervening snapshots.
No spelling-only join; preserve full historical source evidence and the original rescan.
A historical numeric value is an observation, not automatically a valid lexical IPM.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,json,sqlite3,sys,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha
sys.path.insert(0,str(H.parent/'ipm-recovery-d182-wikiforms'))
from replay import proper_scope
PINS={'V181':'79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff',
      'D336':'68a2ec1c2706104cce1ff7813235d58713ba7e7f7d2fd00f42ddfefe144eff27',
      'D337':'ccb5b493b41c40b8026a52f2830f0251acc2aa39c0c665c24b244ce9f344de2e'}
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as f:
        for x in rows:f.write((J(x)+'\n').encode())
def norm(w):return unicodedata.normalize('NFC',w)
def digest(x):return hashlib.sha256(J(x).encode()).hexdigest()
def load_snapshot(name,path,receipt=None):
    if name in PINS:need(sha(path)==PINS[name],'snapshot lock '+name)
    else:
        p=json.loads(receipt.read_text())
        need(p['checkpoint']==name and p['physical_sha256']==sha(path),'snapshot receipt '+name)
    db=ro(path)
    need(db.execute('pragma quick_check').fetchall()==[('ok',)],'snapshot integrity '+name)
    cfg={s:dict(language=l,category=k,sha256=h) for s,l,k,h in db.execute('SELECT id,language,category,sha256 FROM ipm_source')}
    return db,cfg
def source_row(db,i,s):
    r=db.execute('SELECT language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
    if not r:return None
    l,w,lo,hi,pt,st,ev=r
    return dict(language=l,word=w,IPM=[lo,hi],point=pt,state=st,evidence=json.loads(ev))
def table_exists(db,t):return db.execute('SELECT 1 FROM sqlite_master WHERE type=\'table\' AND name=?',(t,)).fetchone() is not None
def rescan(db,i,s):
    if not table_exists(db,'stage643_ipm_rescan'):return None
    x=db.execute('SELECT payload FROM stage643_ipm_rescan WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
    return json.loads(x[0]) if x else None
def snapshots(a):
    for name,p in [('V181',a.old),('D326',a.d326),('D329',a.d329),('D336',a.d336),('D337',a.current)]:
        yield name,load_snapshot(name,p,p.parent/'parent.json')
def run(a):
    a.out.mkdir(parents=True,exist_ok=False)
    snaps=dict(snapshots(a));old,oldcfg=snaps['V181'];current,cfg=snaps['D337']
    manifest=json.loads(a.manifest.read_text())
    need(len(cfg)==23 and len(oldcfg)==23,'source roster')
    need(current.execute('SELECT count(*) FROM ipm_lexeme_source').fetchone()==(56650,),'full pair census')
    pending=list(current.execute('SELECT lexeme_id,source_id,language,word FROM ipm_lexeme_source WHERE ipm_upper IS NULL ORDER BY source_id,lexeme_id'))
    need(len(pending)==802,'D337 residual census')
    # Independently re-read all original locked approved JSON lists used by V181.
    # No source migration, cutoff or normalization is guessed from filename.
    wanted=C.defaultdict(set);scopes={}
    for i,s,l,w in pending:
        sc=proper_scope(current,i,l,w)
        scopes[i,s]=sc
        wanted[s].update(norm(x) for x in (sc['words'] if sc else [w]))
    approved={};source_audit={}
    for s,ks in sorted(wanted.items()):
        p=a.approved/s
        need(p.is_file() and sha(p)==oldcfg[s]['sha256'],'original V181 approved file '+s)
        exact=C.defaultdict(list);folded=C.defaultdict(list)
        wantfold={x.casefold() for x in ks}
        raw=json.loads(p.read_bytes(),parse_float=D.Decimal)
        for k,r in raw.items():
            for w,v in r.items():
                nw=norm(w)
                if nw in ks:exact[nw].append([k,w,str(v)])
                if nw.casefold() in wantfold:folded[nw.casefold()].append([k,w,str(v)])
        approved[s]=(exact,folded)
        source_audit[s]=dict(sha256=sha(p),rows=len(raw),original_source_version=oldcfg[s]['sha256'],
                             current_source_version=cfg[s]['sha256'])
    need(table_exists(old,'ipm_previous_source_values') and table_exists(old,'ipm_original_lexeme_route'),'pre-reconstruction history preserved in V181')
    rows=[];stats=C.Counter();bysource=C.defaultdict(C.Counter);transitions=C.Counter();finite=[]
    for i,s,l,w in pending:
        h=[]
        for name,(db,scfg) in snaps.items():
            r=source_row(db,i,s)
            need(r is not None and (r['language'],r['word'])==(l,w),'canonical historical row identity '+name)
            sc=proper_scope(db,i,l,w)
            h.append(dict(checkpoint=name,source_sha256=scfg[s]['sha256'],scope=sc,
                          IPM=r['IPM'],point=r['point'],state=r['state'],evidence=r['evidence'],
                          rescan=rescan(db,i,s)))
        base=h[0];latest=h[-1];past=[x for x in h[:-1] if x['IPM'][1] is not None]
        v=old.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm,state FROM ipm_previous_source_values WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
        need(v is not None,'pre-reconstruction row')
        route=old.execute('SELECT payload FROM ipm_original_lexeme_route WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
        need(route is not None,'original reconstruction route')
        route=json.loads(route[0]);need(route['lexeme']==i and route['source']==s and route['word']==w,'route identity')
        pre=dict(checkpoint='pre-reconstruction',source_sha256=base['source_sha256'],IPM=list(v[:2]),point=v[2],observed_spelling_IPM=v[3],state=v[4],original_reconstruction_route=route)
        stats['pre_reconstruction_finite' if v[1] is not None else 'pre_reconstruction_unknown']+=1
        stats['pre_reconstruction_lexical_points']+=v[2] is not None
        stats['pre_reconstruction_spelling_observations']+=v[3] is not None
        if v[1] is not None:past.insert(0,pre)
        original_native=[]
        for k in sorted(set([w]+(latest['scope']['words'] if latest['scope'] else []))):
            ob=old.execute('SELECT payload FROM ipm_original_observation WHERE source_id=? AND word=?',(s,norm(k))).fetchone()
            if ob:original_native.append([k,json.loads(ob[0])])
        words=[norm(x) for x in (scopes[i,s]['words'] if scopes[i,s] else [w])]
        ex,fo=approved[s]
        er=[z for x in words for z in ex.get(x,[])]
        fr=[z for x in sorted(set(k.casefold() for k in words)) for z in fo.get(x,[])]
        if past:
            kind='historical_finite_value_lost'
            finite.append(dict(lexeme=i,source=s,word=w,history=[{k:x[k] for k in ('checkpoint','source_sha256','IPM','point','state')} for x in [pre]+h],
                               original_reconstruction_route=route,original_native_observations=original_native,original_exact_rows=er,original_casefold_rows=fr,scope_unchanged=all(x['scope']==latest['scope'] for x in h)))
        elif er:kind='original_exact_spelling_observation_but_no_historical_lexical_bound'
        elif fr:kind='original_case_variant_observation_but_no_historical_lexical_bound'
        else:kind='never_finite_in_checked_history_and_no_original_spelling_observation'
        stats[kind]+=1;bysource[s][kind]+=1
        bysource[s]['pre_reconstruction_'+('finite' if v[1] is not None else 'unknown')]+=1
        bysource[s]['original_reconstruction:'+route['state']]+=1
        stats['original_reconstruction:'+route['state']]+=1
        for x,y in zip(h,h[1:]):
            if x['IPM']!=y['IPM'] or x['state']!=y['state']:
                transitions[x['checkpoint']+'->'+y['checkpoint']]+=1
        if base['IPM'][1] is None:stats['V181_already_unknown']+=1
        else:stats['V181_finite']+=1
        if base['point'] is not None:stats['V181_lexical_points']+=1
        if base['source_sha256']!=latest['source_sha256']:stats['source_revision_changed']+=1
        if not latest['scope']:stats['canonical_scope_missing']+=1
        rows.append(dict(lexeme=i,source=s,language=l,word=w,history=h,pre_reconstruction=pre,original_native_observations=original_native,classification=kind,
                         original_exact_rows=er,original_casefold_rows=fr,
                         automatic_restoration_permitted=False,
                         reason='historical numeric claims must be checked against the exact native source and current scope'))
    gz(a.out/'history.jsonl.gz',rows)
    write(a.out/'historical-finite-candidates.json',finite)
    report=dict(checkpoint='D337-historical-IPM-audit',current_physical_sha256=PINS['D337'],baseline_physical_sha256=PINS['V181'],
                snapshots={name:dict(physical_sha256=sha(path)) for name,path in [('V181',a.old),('D326',a.d326),('D329',a.d329),('D336',a.d336),('D337',a.current)]},
                residual_records=len(rows),statistics=dict(stats),by_source={s:dict(x) for s,x in sorted(bysource.items())},
                transitions=dict(transitions),original_source_audit=source_audit,finite_candidates=len(finite),
                history_sha256=sha(a.out/'history.jsonl.gz'),finite_candidates_sha256=sha(a.out/'historical-finite-candidates.json'),
                source_slots_changed=0,production_changed=False,complete=False)
    write(a.out/'receipt.json',report)
    print('HISTORY_SUMMARY',J({k:v for k,v in report.items() if k not in ('by_source','original_source_audit','snapshots')}),flush=True)
    print('FINITE_CANDIDATES',J(finite),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('old','d326','d329','d336','current','manifest','approved','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
