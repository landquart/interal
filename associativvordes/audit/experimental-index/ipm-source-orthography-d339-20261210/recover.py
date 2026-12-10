#!/usr/bin/env python3
"""Repair exact recorded orthographic lookup gaps; never infer sense frequency."""
import argparse, collections, decimal, gzip, json, sqlite3, sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply
sys.path.insert(0,str(H.parent/'ipm-recovery-d182-wikiforms'))
from replay import proper_scope
D=decimal.Decimal
BASE='ccb5b493b41c40b8026a52f2830f0251acc2aa39c0c665c24b244ce9f344de2e'
MAN='4c68acc9656a41fb7ef569f5229bf8ba9b877d030074dd01939d4ea895c57c76'
FR='fr/lexique383.livres.lemma.cleaned_ipm6.json'
EN='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
LOCK={FR:'c8fde28c6ba2d1c77b85ef58d0a84f0914616e13fea706c080d8a16685464671',EN:'16758afe9ae21a05dc22af24515c6429489927fc9931e136c9422f96e062e619'}
EXPECTED={'et11:lexeme:'+str(i) for i in [151,2993,8430,12873,67,12874,72,152,27]}
REV='d339-source-specific-orthographic-envelope'
LEDGER='stage643_ipm_orthography_d339'
def expanded(w):return w.replace('œ','oe').replace('Œ','OE')
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def source(p,s,n):
    need(sha(p)==LOCK[s],'locked approved source bytes: '+s)
    obj=json.loads(p.read_bytes(),parse_float=D)
    need(len(obj)==n,'source row census')
    out=collections.defaultdict(list)
    for k,o in obj.items():
        (w,v),=o.items()
        out[w].append([k,w,str(v)])
    return out
def run(a):
    need(expanded('œil')=='oeil' and expanded('cœur')=='coeur' and expanded('été')=='été','normalization regression')
    need(sha(a.base)==BASE and sha(a.manifest)==MAN,'exact D337 input')
    manifest=json.loads(a.manifest.read_bytes())
    for s in LOCK:need(manifest[s]['adapted_sha256']==LOCK[s],'source version')
    src={FR:source(a.fr,FR,39845),EN:source(a.en,EN,133124)}
    a.out.mkdir(parents=True,exist_ok=False)
    patch={};stats=collections.Counter();held=[]
    with sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        need(db.execute('select count(*) from ipm_lexeme_source where ipm_upper is null').fetchone()==(802,),'D337 residual census')
        for s in (FR,EN):
            for i,l,w,lo,hi,pt,st,ev in db.execute('select lexeme_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence from ipm_lexeme_source where source_id=? and ipm_upper is null order by lexeme_id',(s,)):
                stats[s]+=1
                sc=proper_scope(db,i,l,w)
                alias=expanded(w) if s==FR else ('manege' if w=='manège' and i=='et11:lexeme:27' else w)
                if alias==w:continue
                if not sc or sc['editorial_label'] or sc['words']!=[w] or json.loads(ev).get('conflicts') or pt is not None:
                    held.append([i,s,w,'canonical_scope_or_conflict']);continue
                rows=src[s].get(alias,[])
                if not rows:continue
                need(len(rows)==1 and lo==0,'unique source row, zero previous lower')
                value=D(rows[0][2])
                if s==EN:
                    den=1793710860
                    count=int((value*den/D(1000000)).to_integral_value(rounding=decimal.ROUND_HALF_UP))
                    exact=D(count)*1000000/den
                    need(count==103 and abs(exact-value)<=D('.000001'),'reconstructed count parity')
                    cap=max(value,exact.quantize(D('.000001'),rounding=decimal.ROUND_CEILING))
                    identity='English noun manège, also manege: Collins English Dictionary / Dictionary.com; riding school or horsemanship'
                else:
                    count=None;den=None
                    cap=value+D('.01')
                    identity='French œ/oe typographic correspondence in recorded lexical head; OQLF and Government of Canada language portal; no general accent folding'
                proof=dict(kind=REV,scope_identity=sc,source_rows=rows,recorded_IPM=str(value),
                    registered_head=w,source_head=alias,orthographic_identity=identity,
                    source_native_recorded_scope_only=True,actual_lexical_IPM_certified=False,
                    sense_IPM_certified=False,aggregate_upper_only=True,
                    rounding_allowance=str(cap-value),reconstructed_count=count,denominator=den,
                    distinct_lexeme_ids_not_merged=True)
                patch[i,s]=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],
                    new=[lo,float(cap),None],state=REV,revision=REV,
                    approved_sha256=LOCK[s],original_sha256=manifest[s]['sha256'],proof=proof)
        need({i for i,s in patch}==EXPECTED and len(patch)==9,'orthography regression roster')
        need(stats[FR]==115 and stats[EN]==3,'source residual scope')
    f=a.out/'bounds.jsonl.gz'
    with f.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for k in sorted(patch):g.write((J(patch[k])+'\n').encode())
    audit=dict(base_sha256=BASE,source_manifest_sha256=MAN,correction_sha256=sha(f),
        corrections=len(patch),sources={s:dict(changed=sum(z['source']==s for z in patch.values())) for s in LOCK},
        scanned=dict(stats),held=held,source_roster_unchanged=True,methodology_unchanged=True,
        global_certified=False,complete=False,production_changed=False)
    ap=a.out/'source-audit.json';write(ap,audit)
    if a.dry_run:return
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==MAN,'audit lock')
    def rc(z,r,cfg,m,au,db):
        need(z==patch[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']),'prior row')
        need(cfg[z['source']]['sha256']==z['approved_sha256'] and proper_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'],'scope and source lock')
    dst=a.out/'D339.sqlite'
    rr=apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',
        policy=dict(base=BASE,ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==793 and rr['corrected_pairs']==9 and rr['source_points']==6673 and rr['legacy_F_recomputed_without_source_changes']==0,'source-only regression')
    with sqlite3.connect(dst.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in db.execute('select language,source_id,count(*) from ipm_lexeme_source where ipm_upper is null group by language,source_id order by language,source_id')]
    need(sum(z['unknown'] for z in rem)==793,'residual census')
    write(a.out/'parent.json',dict(checkpoint='D339',physical_sha256=sha(dst),logical_sha256=rr['logical_delta_sha256'],
        parent_logical_sha256='6934d1b1ee34f2514274b7ea79cce7f79504f5de843b382c7a32c088734f34da',
        source_pairs=56650,lexemes=14440,source_interval_updates=9,experimental_unknown_upper=793,
        previous_experimental_unknown_upper=802,remaining=rem,experimental_only=True,actual_lexical_IPM_recovery_complete=False,
        methodology_unchanged=True,source_roster_unchanged=True,production_changed=False,global_certified=False,complete=False,
        integrity_check='ok',foreign_key_check='ok'))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('base','manifest','fr','en','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--dry-run',action='store_true');run(p.parse_args())
