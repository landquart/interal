#!/usr/bin/env python3
"""Replay complete eligible WaCky lemma inventories, including sub-cutoff rows.

An interval concerns the explicitly registered lemma/spelling scope in the
source annotation, not all meanings of the word. Distinct NFC spellings are
not merged into lexical points. A broader NFKD spelling bucket supplies only
a conservative upper envelope. Prior source points and lower bounds survive
unless separate evidence resolves a disagreement. No missing corpus context
is fabricated, no source or methodological weight is added.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,importlib.util,json,math,re,sqlite3,sys,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent
AUDIT=H.parent.parent
sys.path.insert(0,str(AUDIT/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash
import reconcile_national as rank
U=H.parent/'ipm-recovery-d182-wikiforms/replay.py'
sp=importlib.util.spec_from_file_location('d331_scope',U);up=importlib.util.module_from_spec(sp);sp.loader.exec_module(up)
PARENT='b8ecd12376400395d2b7e53a029ac12e165cfcf9897be2bab0bc3ad3b16cbc9b'
PLEDGER='stage643_ipm_fr_denominator_envelope_d329'
PVERSION='stage643_source_denominator_envelopes_d329'
LEDGER='stage643_ipm_complete_native_eligible_d331'
REV='d331-complete-native-eligible-head-envelope'
POOL='stage643_current_recorded_pool'
Q=D.Decimal('.000001')
SPECS={
'en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json':('en','wacky-denominators-20261210/en/full-eligible-counts.jsonl.gz','head_label',1793710860,3766807,'6e66ffd0d05f9f0367f13981b6778383e54106078bc131abe747a370117441c8'),
'de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json':('de','wacky-denominators-20261210/de/full-eligible-counts.jsonl.gz','head_label',1188614212,10020976,'7abf91f2e7d0569bc9680f2f004bffe0f69045236bd2d1218c9898a4c828d46a'),
'ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json':('ru','d326-unified-20261210/ruwac-repair/full-eligible-typed-counts.jsonl.gz','head',1474385835,358070,'89c30b7cc10606fa9908106daffd1b845c03c415b543523d28314fcce964e963')
}
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load(p):return json.loads(p.read_bytes())
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz_write(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode())
def native_key(w):return unicodedata.normalize('NFKC',w.lower()).strip()
def broad_key(w):return up.key(w)
def ipm(n,N):return float((D.Decimal(n)*1000000/N).quantize(Q,rounding=D.ROUND_CEILING))
def gate(l,w):
    # Apply the independently reproduced historical eligibility rules to
    # the exact registered label before interpreting a missing annotation.
    w=native_key(w)
    if l=='ru':return bool(re.fullmatch(r'[а-яё]+(?:-[а-яё]+)*',w))
    if l=='en':return bool(re.fullmatch(r"[a-z]+(?:[-'][a-z]+)*",w) and (len(w)>1 or w in {'a','i'}) and w.count('-')<=3 and w.count("'")<=2 and len(w)<=36 and not re.search(r"([aeiouy])\1\1|^www|xxx|n't$",w))
    if l=='de':
        if w.startswith('ü') and not w.startswith(('üb','üpp')):return False
        if w.count('-')>=2 and sum(len(y)==1 for y in w.split('-'))>=2:return False
        return bool(re.fullmatch(r"[a-zäöüß]+(?:[-'][a-zäöüß]+)*",w) and len(w)>1 and w.count('-')<=3 and w.count("'")<=2 and len(w)<=42 and not re.search(r"([aeiouäöüh])\1\1|^www",w))
    return False
def scan(path,field,N,expected_heads,pin,wanted):
    need(sha(path)==pin,'complete original eligible-count lock')
    hits=C.defaultdict(list);mass=rows=heads=0;last=None
    with gzip.open(path,'rt',encoding='utf8') as f:
        for line in f:
            z=json.loads(line);w=z[field];n=z['count']
            need(type(n) is int and n>0 and isinstance(w,str),'native count')
            if w!=last:
                need(last is None or w>last,'ordered head inventory')
                heads+=1;last=w
            rows+=1;mass+=n
            k=broad_key(w)
            if k in wanted:hits[k].append(dict(head=w,count=n,pos=z.get('pos')))
    need((heads,mass)==(expected_heads,N),'full native eligible inventory census')
    return hits,dict(rows=rows,head_count=heads,token_mass=mass,sha256=pin,full_eligible_inventory=True,
                     cutoff_not_applied_to_count_inventory=True)
def run(a):
    parent=load(a.parent);manifest=load(a.manifest)
    need(parent['logical_sha256']==PARENT and parent['physical_sha256']==sha(a.base),'exact D329 checkpoint')
    a.out.mkdir(parents=True,exist_ok=False)
    patch={};holds=[];reports={};comparison=C.Counter()
    with ro(a.base) as c:
        tables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,PLEDGER,'model',PVERSION}
        need(logical_hash(c,tables)==PARENT,'D329 source/rank state')
        before=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
        points=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
        for s,(lang,path,field,N,nheads,pin) in sorted(SPECS.items()):
            need(manifest[s]['normalization_denominator']==N and c.execute('SELECT sha256 FROM ipm_source WHERE id=?',(s,)).fetchone()==(manifest[s]['adapted_sha256'],),'current source version')
            jobs=[];wanted=set();scope_holds=0
            for i,l,w,lo,hi,pt,st,ev in c.execute('SELECT lexeme_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE source_id=? ORDER BY lexeme_id',(s,)):
                need(l==lang,'source language')
                z=up.proper_scope(c,i,l,w)
                if not z or z['editorial_label'] or not (z['bound'] or z['scope_pins']) or not all(gate(l,x) for x in z['words']):
                    scope_holds+=1
                    if hi is None:holds.append(dict(lexeme=i,source=s,word=w,reason='registered_lemma_identity_or_eligibility_not_established'))
                    continue
                keys={broad_key(x) for x in z['words']}
                wanted.update(keys);jobs.append((i,l,w,lo,hi,pt,st,ev,z,keys))
            hits,report=scan(a.repaired/path,field,N,nheads,pin,wanted)
            stats=C.Counter()
            for i,l,w,lo,hi,pt,st,ev,z,keys in jobs:
                rows=[r for k in sorted(keys) for r in hits.get(k,[])]
                n=sum(r['count'] for r in rows);cap=ipm(n,N)
                exact={native_key(x) for x in z['words']}
                exact_count=sum(r['count'] for r in rows if native_key(r['head']) in exact)
                stats['scoped_rows']+=1;stats['positive_observed_head']+=bool(exact_count)
                stats['broad_only_observation']+=bool(n and not exact_count)
                # Full eligible annotation records are complete for each
                # registered lookup label. Do not equate distinct variants,
                # infer homonym proportions, or certify corpus-level zero.
                if json.loads(ev).get('conflicts'):
                    holds.append(dict(lexeme=i,source=s,word=w,reason='prior_evidence_conflict'));stats['prior_conflict']+=1;continue
                if lo>cap+1e-10:
                    holds.append(dict(lexeme=i,source=s,word=w,reason='native_envelope_below_prior_lower',prior=[lo,hi,pt],native_envelope=cap,exact_native_count=exact_count,broad_native_count=n,rows=rows));stats['prior_lower_disagreement']+=1;continue
                if pt is not None:
                    stats['prior_point_preserved']+=1;continue
                if hi is not None and hi<=cap+1e-10:
                    stats['prior_upper_as_narrow_or_narrower']+=1;continue
                if not n and hi is not None and hi==0:continue
                proof=dict(kind='full_eligible_source_annotation_spelling_envelope',scope_identity=z,
                           native_rows=rows,registered_exact_count=exact_count,broad_spelling_count=n,denominator=N,
                           complete_eligible_count_inventory_sha256=pin,source_census=report,
                           broad_bucket_upper_only=True,zero_only_in_complete_eligible_source_annotation=not n,
                           source_annotation_not_gold=True,sense_IPM_certified=False)
                patch[i,s]=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],new=[lo,max(lo,cap),None],
                               state=REV,revision=REV,approved_sha256=manifest[s]['adapted_sha256'],
                               original_sha256=manifest[s]['sha256'],proof=proof)
                stats['narrowed']+=1;stats['unknown_to_finite']+=hi is None;stats['zero_annotation']+=not n
            reports[s]={**report,'scopes_held':scope_holds,'statistics':dict(stats)}
            comparison.update(stats)
        need(patch,'no new source-native upper bound corrections')
        cfg={s:h for s,h in c.execute('SELECT id,sha256 FROM ipm_source')}
        for (i,s),z in patch.items():
            r=c.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm,state,language,word FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
            need(list(r[:4])==z['prior'] and r[4:]==(z['language'],z['word']),'immutable row identity')
            need(cfg[s]==z['approved_sha256'] and z['new'][0]==r[0] and z['new'][2] is None and (r[1] is None or z['new'][1]<=r[1]),'strict conservative narrowing')
    f=a.out/'bounds.jsonl.gz';gz_write(f,(patch[k] for k in sorted(patch)))
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(f),
               corrections=len(patch),sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in patch.values()).items())},
               reports=reports,statistics=dict(comparison),held_reason_census=dict(C.Counter(x['reason'] for x in holds)),complete=False,global_certified=False)
    ap=a.out/'source-audit.json';write(ap,audit);write(a.out/'held.json',holds)
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==audit['source_manifest_sha256'],'audit lock')
    def rc(z,r,cfg,m,au,db):
        need(z==patch[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']),'source row lock')
        need(up.proper_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'] and cfg[z['source']]['sha256']==z['approved_sha256'],'current lexical and source locks')
    dst=a.out/'D331.sqlite'
    rr=apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==before-comparison['unknown_to_finite'] and rr['corrected_pairs']==len(patch) and rr['source_points']==points and rr['legacy_F_recomputed_without_source_changes']==0,'source census')
    rank.LEDGER=LEDGER;rank.LANG={'en','de','ru'}
    stats,mirrors,legacy,digest=rank.reconcile_rank_scope(a.base,dst,{i for i,s in patch})
    with ro(dst) as c:
        need(logical_hash(c,{'stage643_v328_national_formation_scope_overlay'})=='1299156f6004787ed7badacb525080ee9c1029766d2bfe4e3ba1d94c96045f7e','latest formation preserved')
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in c.execute('SELECT language,source_id,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY language,source_id ORDER BY language,source_id')]
        need(sum(z['unknown'] for z in rem)==rr['unknown_upper'],'remaining count')
        totals={t:c.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0] for t in RANKS}
        need(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'database integrity')
    out=dict(checkpoint='D331',parent_logical_sha256=PARENT,physical_sha256=sha(dst),logical_sha256=digest,
             source_pairs=56650,lexemes=14440,source_points=points,source_interval_updates=len(patch),
             unknown_before=before,unknown_after=rr['unknown_upper'],remaining=rem,source_reports=reports,
             statistics=dict(comparison),held_reason_census=audit['held_reason_census'],scoped_winner_totals=totals,
             rank_status=stats,model_mirrors=mirrors,legacy_model_mirror_count=len(legacy),
             methodology_unchanged=True,source_roster_unchanged=True,production_changed=False,
             integrity_check='ok',foreign_key_check='ok',global_certified=False,complete=False)
    for n in ('parent.json','integration-receipt.json'):write(a.out/n,out)
    print('D331_SUMMARY',J(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','repaired','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
