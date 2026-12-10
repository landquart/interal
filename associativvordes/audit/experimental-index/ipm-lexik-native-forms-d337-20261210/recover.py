#!/usr/bin/env python3
"""Recover conditional native Lexik envelopes from the exact same release.

The publisher counts whole graphies and estimates analysis shares on a sample.
Missing shares are unknown, not zero. All homographs of an exactly recorded
head are allowed in the upper envelope; no sense allocation is made.
No new independent frequency source is introduced.
"""
import argparse,collections as C,csv,decimal,gzip,hashlib,json,sqlite3,sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash
from frequency_profile_contract import profile_metadata
import reconcile_national as rank
sys.path.insert(0,str(H.parent/'ipm-recovery-d182-wikiforms'))
from replay import proper_scope
D=decimal.Decimal;Q=D('.000001')
BASE='68a2ec1c2706104cce1ff7813235d58713ba7e7f7d2fd00f42ddfefe144eff27'
PARENT='5179ad7ec2ea00e03fa93f5ec09d00bebf6419ec12a1225a2f8c4c1146cd724d'
SRC='fr/lexik.wikipedia.lemma.cleaned_ipm6.json'
LEMMAS='a4ed2ad413883f1adc116fd99cabc1dc64568deed8e096247dbe749d6e819c23'
FORMS='43df3316f4efb4b4192bbd04e15a2abf647b92839313132ffac470008f1bdf6d'
UNCLASS='b6a7a54039edd15610369cb5e0468c0eddb8b605040d7df93eb217f17824979f'
DOC='f8bb6bc1768218fa53afc9b4271258f8a53ba9577030bf239e0dcc56f4fdc359'
REV='d337-lexik-same-release-recorded-graphy-envelope'
LEDGER='stage643_ipm_lexik_recorded_graphy_d337'
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as f:
        for x in rows:f.write((J(x)+'\n').encode())
def scan(p):
    with gzip.open(p,'rt',encoding='utf-8-sig',newline='') as f:
        yield from enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2)
def upper(values):
    # One outward source-resolution unit per distinct graphy; do not assume
    # a particular rounding rule. Blank frequencies are handled separately.
    return float(sum((D(v)+D(1).scaleb(min(0,D(v).as_tuple().exponent)) for v in values),D(0)).quantize(Q,rounding=decimal.ROUND_CEILING))
def run(a):
    parent=json.loads(a.parent.read_text());manifest=json.loads(a.manifest.read_text())
    need(parent['checkpoint']=='D336' and parent['logical_sha256']==PARENT and parent['physical_sha256']==sha(a.base)==BASE,'exact D336 checkpoint')
    need(sha(a.lemmas)==manifest[SRC]['sha256']==LEMMAS and sha(a.forms)==FORMS and sha(a.unclassified)==UNCLASS and sha(a.documentation)==DOC,'exact publisher release')
    a.out.mkdir(parents=True,exist_ok=False)
    with ro(a.base) as c:
        pending=list(c.execute('SELECT lexeme_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE source_id=? AND ipm_upper IS NULL ORDER BY lexeme_id',(SRC,)))
        need(len(pending)==24,'exact residual source roster')
        scope={i:proper_scope(c,i,l,w) for i,l,w,*_ in pending}
        need(c.execute('SELECT sha256 FROM ipm_source WHERE id=?',(SRC,)).fetchone()==(manifest[SRC]['adapted_sha256'],),'approved source lock')
    wanted={x for s in scope.values() if s for x in s['words']}
    lemmas=C.defaultdict(list);head_ids=set();nlemma=0
    for j,r in scan(a.lemmas):
        nlemma+=1
        if r['lemme'] in wanted:
            row=dict(line=j,lemma=r['lemme'],id=r['id_lemme'],upos=r['upos'],published_lemma_IPM=r['freq_wikipedia'])
            lemmas[r['lemme']].append(row);head_ids.add(r['id_lemme'])
    by_id=C.defaultdict(list);nform=0
    for j,r in scan(a.forms):
        nform+=1
        if r['id_lemme'] in head_ids:
            row=dict(line=j,head_id=r['id_lemme'],lemma=r['lemme'],upos=r['upos'],graphy=r['ortho'],
                     graphy_IPM=r['freq_wikipedia'],analysis_share=r['parts_wikipedia'])
            by_id[r['id_lemme']].append(row)
    graphies={r['graphy'] for rs in by_id.values() for r in rs}
    # Independent second pass verifies identical whole-graphy frequencies
    # over all analyses, including homographs in other lexical heads.
    frequencies=C.defaultdict(set);allrows=0
    for j,r in scan(a.forms):
        allrows+=1
        if r['ortho'] in graphies:frequencies[r['ortho']].add(r['freq_wikipedia'].strip())
    need(allrows==nform,'complete second form census')
    unc=C.defaultdict(list);nunc=0
    for j,r in scan(a.unclassified):
        nunc+=1
        if r['ortho'] in wanted or r.get('lemme') in wanted:
            for k in {r['ortho'],r.get('lemme')}&wanted:
                unc[k].append(dict(line=j,graphy=r['ortho'],proposed_lemma=r.get('lemme'),upos=r.get('upos'),graphy_IPM=r.get('freq_wikipedia')))
    patch={};observations=[];stats=C.Counter()
    for i,l,w,lo,hi,pt,st,ev in pending:
        sc=scope[i];heads=[r for k in sc['words'] for r in lemmas[k]] if sc else []
        ids={r['id'] for r in heads}
        rows=[r for h in sorted(ids) for r in by_id[h]]
        gs=sorted({r['graphy'] for r in rows})
        obs=dict(lexeme=i,language=l,word=w,source=SRC,prior=[lo,hi,pt,st],scope=sc,heads=heads,form_rows=rows,
                 unclassified=[r for k in sc['words'] for r in unc[k]] if sc else [],
                 graphy_IPM={k:sorted(frequencies[k]) for k in gs},source_native_recorded_scope_only=True,
                 actual_lexical_IPM_certified=False,sense_IPM_certified=False)
        if not sc or sc['editorial_label'] or json.loads(ev).get('conflicts') or pt is not None:
            reason='canonical_scope_held'
        elif not all(lemmas[k] for k in sc['words']) or not ids:
            reason='head_absent_from_publisher_lemma_inventory'
        elif not all(by_id[h] for h in ids) or not gs:
            reason='publisher_head_missing_linked_form_inventory'
        elif any(len(frequencies[k])!=1 for k in gs):
            reason='conflicting_publisher_graphy_counts'
        elif any(not next(iter(frequencies[k])) for k in gs):
            # Publisher does not explicitly define a blank graphy as an exact
            # zero in every case. Preserve the observed partial cap separately.
            reason='unmeasured_graphy_retained_unknown'
            obs['observed_graphy_IPM_upper']=upper([next(iter(frequencies[k])) for k in gs if next(iter(frequencies[k]))])
        else:
            cap=upper([next(iter(frequencies[k])) for k in gs])
            if cap<lo:reason='prior_lower_conflict'
            else:
                reason='complete_recorded_graphy_envelope'
                proof=dict(kind=REV,scope_identity=sc,source_documentation_sha256=DOC,original_lemma_source_sha256=LEMMAS,
                           publisher_form_source_sha256=FORMS,source_release='LeXiK 1.0 / 1.2.4 2026-10-15',
                           native_heads=heads,native_forms=rows,distinct_graphy_IPM=obs['graphy_IPM'],
                           source_native_recorded_scope_only=True,not_true_corpus_token_or_sense_certification=True,
                           actual_lexical_IPM_certified=False,sense_IPM_certified=False)
                z=dict(lexeme=i,source=SRC,language=l,word=w,prior=[lo,hi,pt,st],new=[lo,cap,None],
                       state=REV,revision=REV,approved_sha256=manifest[SRC]['adapted_sha256'],original_sha256=LEMMAS,proof=proof)
                patch[i,SRC]=z;obs['conditional_IPM']=z['new'][:2]
        obs['state']=reason;observations.append(obs);stats[reason]+=1
    gz(a.out/'native-observations.jsonl.gz',observations)
    report=dict(checkpoint='D337-lexik-native-form-observations',parent='D336',base_sha256=BASE,
                source=SRC,original_lemma_source_sha256=LEMMAS,forms_sha256=FORMS,
                unclassified_sha256=UNCLASS,documentation_sha256=DOC,source_lemma_rows=nlemma,
                source_form_rows=nform,source_unclassified_rows=nunc,scoped_rows=len(pending),
                changed=len(patch),state_census=dict(stats),observations_sha256=sha(a.out/'native-observations.jsonl.gz'),
                production_changed=False,global_certified=False,complete=False)
    write(a.out/'native-receipt.json',report);print('LEXIK_NATIVE',J(report),flush=True)
    if not patch:return
    f=a.out/'bounds.jsonl.gz';gz(f,[patch[k] for k in sorted(patch)])
    audit=dict(base_sha256=BASE,source_manifest_sha256=sha(a.manifest),correction_sha256=sha(f),
               corrections=len(patch),sources={SRC:dict(changed=len(patch))},native_source=report,
               complete=False,global_certified=False)
    ap=a.out/'source-audit.json';write(ap,audit)
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==audit['source_manifest_sha256'],'audit lock')
    def rc(z,r,cfg,m,au,db):
        need(z==patch[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']),'exact prior row')
        need(cfg[SRC]['sha256']==z['approved_sha256'] and proper_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'],'canonical scope lock')
    dst=a.out/'D337.sqlite'
    rr=apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=BASE,ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==807-len(patch) and rr['corrected_pairs']==len(patch) and rr['legacy_F_recomputed_without_source_changes']==0,'source-only regression guard')
    with ro(dst) as c:
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in c.execute('SELECT language,source_id,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY language,source_id ORDER BY language,source_id')]
        need(sum(z['unknown'] for z in rem)==rr['unknown_upper'],'residual census')
        need(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'database integrity')
    output=dict(checkpoint='D337',parent_logical_sha256=PARENT,physical_sha256=sha(dst),logical_sha256=rr['logical_delta_sha256'],
                source_pairs=56650,lexemes=14440,source_interval_updates=len(patch),experimental_unknown_upper=rr['unknown_upper'],
                previous_experimental_unknown_upper=807,remaining=rem,experimental_only=True,actual_lexical_IPM_recovery_complete=False,
                methodology_unchanged=True,source_roster_unchanged=True,production_changed=False,global_certified=False,complete=False,
                integrity_check='ok',foreign_key_check='ok')
    write(a.out/'parent.json',output);print('D337_SUMMARY',J(output),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('base','parent','manifest','lemmas','forms','unclassified','documentation','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
