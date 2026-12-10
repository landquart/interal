#!/usr/bin/env python3
"""Unify the current formation checkpoint with all verified source deltas.
Also repair the ruWaC normalization with the pre-cutoff eligible count mass.
No production source replacement or membership decisions.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,importlib.util,json,lzma,math,re,sqlite3,sys
from pathlib import Path
H=Path(__file__).resolve().parent
AUDIT=H.parent.parent
sys.path.insert(0,str(AUDIT/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash
import reconcile_national as rank
U=H.parent/'ipm-recovery-d182-wikiforms/replay.py'
sp=importlib.util.spec_from_file_location('d326_scope',U);up=importlib.util.module_from_spec(sp);sp.loader.exec_module(up)
LEDGER='stage643_ipm_parallel_verified_merge_d326'
REV='d326-all-verified-source-delta-reconciliation'
MANIFEST='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074'
RU='ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json'
D320='37d6edc5c3fd574f84913a4fc9a789bb960920b564385368e4bcaefc7d8224eb'
PATCHES=[('D319','6c549375750b4de2eb465699c2c8e35bdab9c3d1ccf03f411713a6c678503815',7),('D320','173ce5bf42b98b289c17a0dd003310cc6536612f35fc96fd5df08da0ccc2c2b3',206)]
def load(p):return json.loads(p.read_bytes())
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz_write(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode())
def ru_repair(a,manifest):
    m=manifest[RU];raw=up.raw_member(a.artifacts,m)
    app=a.approved/RU
    need(sha(app)==m['adapted_sha256'],'ruWaC approved hash')
    tags=set('acimnpqrsv');pat=re.compile(r'[а-яё]+(?:-[а-яё]+)*\Z')
    counts=C.Counter();typed=C.Counter();rows=mass=0
    import io
    with lzma.open(io.BytesIO(raw),'rt',encoding='utf8') as f:
        for rows,line in enumerate(f,1):
            r,k,*_=line.rstrip('\r\n').split('\t');n=int(k);mass+=n
            need(n>=0,'native count')
            w,sep,t=r.lower().rpartition('_');w=w.strip().replace('\xad','')
            if sep and t in tags and pat.fullmatch(w):
                counts[w]+=n;typed[w,t]+=n
    need((rows,mass)==(493246,1581955656),'locked raw ruWaC census')
    oldN=sum(n for n in counts.values() if n>=100);N=sum(counts.values())
    need(oldN==1464816263 and len(counts)==358070 and N>oldN,'historical and complete eligibility')
    order=sorted(((w,n) for w,n in counts.items() if n>=100),key=lambda x:(-x[1],x[0]))
    need(len(order)==162487,'approved cutoff row census')
    Q=D.Decimal('.000001')
    def ipm(n,N):return (D.Decimal(n)*1000000/N).quantize(Q,rounding=D.ROUND_HALF_UP)
    old=('{'+ '\n'+',\n'.join(f'  "{j}": {{\n    {json.dumps(w,ensure_ascii=False)}: {ipm(n,oldN):.6f}\n  }}' for j,(w,n) in enumerate(order,1))+'\n}\n').encode()
    need(old==app.read_bytes(),'complete historical byte parity')
    out=a.out/'ruwac-repair';out.mkdir()
    new=out/'full-eligible-denominator-corrected.json'
    new.write_text('{\n'+',\n'.join(f'  "{j}": {{\n    {json.dumps(w,ensure_ascii=False)}: {ipm(n,N):.6f}\n  }}' for j,(w,n) in enumerate(order,1))+'\n}\n',encoding='utf8')
    gz_write(out/'full-eligible-typed-counts.jsonl.gz',(dict(head=w,pos=t,count=n,IPM=str(ipm(n,N))) for (w,t),n in sorted(typed.items())))
    need(sum(typed.values())==N,'typed count mass')
    r=dict(source=RU,raw_sha256=m['sha256'],approved_sha256=m['adapted_sha256'],old_denominator=oldN,
           full_eligible_denominator=N,excluded_by_min100_mass=N-oldN,raw_export_mass=mass,raw_rows=rows,
           full_eligible_heads=len(counts),approved_rows=len(order),historical_byte_parity=True,
           corrected_list_sha256=sha(new),typed_counts_sha256=sha(out/'full-eligible-typed-counts.jsonl.gz'),
           normalization='same historical eligible lemma inventory before min100 display cutoff',
           source_lemma_POS_annotation_not_gold=True,sense_IPM_certified=False,production_changed=False)
    write(out/'receipt.json',r);print('RUWAC_REPAIR',J(r),flush=True)
    return r
def run(a):
    parent=load(a.parent);manifest=load(a.manifest)
    need(sha(a.manifest)==MANIFEST and parent['physical_sha256']==sha(a.base),'input locks')
    a.out.mkdir(parents=True,exist_ok=False)
    ru=ru_repair(a,manifest)
    rows={};held=[];counts=C.Counter()
    with ro(a.base) as c:
        before=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
        points=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
        need(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'base integrity')
        for label,lock,n in PATCHES:
            root=a.patches/label;path=root/'bounds.jsonl.gz'
            need(sha(path)==lock,'exact previous verified packet '+label)
            with gzip.open(path,'rt',encoding='utf8') as f:packet=[json.loads(line) for line in f]
            need(len(packet)==n and len({(z['lexeme'],z['source']) for z in packet})==n,'unique packet keys')
            for z in packet:
                i,s,l,w=(z[k] for k in ('lexeme','source','language','word'));key=(i,s)
                r=c.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm,state,language,word,evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',key).fetchone()
                need(r and r[4:6]==(l,w),'canonical source identity')
                need(c.execute('SELECT sha256 FROM ipm_source WHERE id=?',(s,)).fetchone()==(z['approved_sha256'],) and manifest[s]['adapted_sha256']==z['approved_sha256'] and manifest[s]['sha256']==z['original_sha256'],'source identity')
                if r[1] is not None and r[0]>=z['new'][0] and r[1]<=z['new'][1]:
                    counts[label+'_already_present_or_narrower']+=1;continue
                if list(r[:4])!=z['prior'] or json.loads(r[-1]).get('conflicts') or up.proper_scope(c,i,l,w)!=z['proof']['scope_identity']:
                    held.append(dict(checkpoint=label,lexeme=i,source=s,word=w,reason='current scope or prior interval differs'));counts[label+'_held']+=1;continue
                need(r[1] is None and z['new'][0]==r[0] and z['new'][1]>=r[0] and z['new'][2] is None,'narrowing source delta')
                z['proof']['verified_parallel_delta']=dict(checkpoint=label,patch_sha256=lock)
                need(key not in rows,'parallel duplicate patch');rows[key]=z;counts[label+'_restored']+=1
        tables=[t for t, in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        formation={t:logical_hash(c,{t}) for t in tables if 'national_formation_scope_overlay' in t}
        view_names=[t for t, in c.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")]
    if not rows:
        raise ValueError('no unapplied source delta: verify latest branch before running')
    patch=a.out/'bounds.jsonl.gz';gz_write(patch,(rows[k] for k in sorted(rows)))
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=MANIFEST,correction_sha256=sha(patch),corrections=len(rows),
               sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in rows.values()).items())},
               merge_counts=dict(counts),held=held,complete=False,global_certified=False)
    ap=a.out/'source-audit.json';write(ap,audit)
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==MANIFEST,'audit lock')
    def rc(z,r,cfg,m,au,db):
        need(z==rows[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']),'patch identity')
        need(up.proper_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'] and cfg[z['source']]['sha256']==z['approved_sha256'],'scope lock')
    dst=a.out/'D326.sqlite';rr=apply(a.base,patch,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==before-len(rows) and rr['corrected_pairs']==len(rows) and rr['source_points']==points and rr['legacy_F_recomputed_without_source_changes']==0,'corrected source census')
    rank.LEDGER=LEDGER;rank.LANG={'es','fr'}
    stats,mirrors,legacy,digest=rank.reconcile_rank_scope(a.base,dst,{z['lexeme'] for z in rows.values()})
    with ro(dst) as c:
        need(all(logical_hash(c,{t})==h for t,h in formation.items()),'all later formation overlays preserved')
        need(view_names==[t for t, in c.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")],'view names retained')
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in c.execute('SELECT language,source_id,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY language,source_id ORDER BY language,source_id')]
        need(sum(z['unknown'] for z in rem)==before-len(rows),'residual')
        # Export the actual residual scopes; keep missing evidence separate from
        # absence in a complete publisher inventory.
        unresolved=[]
        for i,s,l,w,lo,st,ev in c.execute('SELECT lexeme_id,source_id,language,word,ipm_lower,state,evidence FROM ipm_lexeme_source WHERE ipm_upper IS NULL ORDER BY language,source_id,lexeme_id'):
            z=up.proper_scope(c,i,l,w);e=json.loads(ev)
            unresolved.append(dict(lexeme=i,source=s,language=l,word=w,lower=lo,state=st,scope=z,conflicts=e.get('conflicts',[])))
        gz_write(a.out/'remaining-scopes.jsonl.gz',unresolved)
        totals={t:c.execute(f'SELECT count(*) FROM {rank.POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0] for t in RANKS}
        for t in RANKS:need(totals[t]>=parent['scoped_winner_totals'][t],'prior winner retention')
        need(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'final database integrity')
    out=dict(checkpoint='D326',parent_checkpoint=parent.get('checkpoint','D324'),parent_logical_sha256=parent['logical_sha256'],
             physical_sha256=sha(dst),logical_sha256=digest,source_pairs=rr['source_pairs'],source_points=points,
             unknown_before=before,unknown_after=before-len(rows),source_interval_updates=len(rows),parallel_merge=dict(counts),held=held,
             remaining=rem,scoped_winner_totals=totals,rank_status=stats,model_mirrors=mirrors,legacy_mirrors=legacy,
             preserved_formation_tables=formation,ruwac_source_repair=ru,integrity_check='ok',foreign_key_check='ok',
             complete=False,global_certified=False,production_changed=False)
    for name in ('parent.json','integration-receipt.json'):write(a.out/name,out)
    print('D326_SUMMARY',J(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','patches','manifest','approved','artifacts','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
