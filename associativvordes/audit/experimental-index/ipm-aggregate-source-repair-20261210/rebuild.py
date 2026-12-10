#!/usr/bin/env python3
"""Reconstruct the two remaining context-free wordform sources as count
allocation groups, with exact source locks and independently checked
historical denominator. No first-analysis assignment, no sense imputation.

If the published source or historical cleaning rule does not reproduce the
known denominator, retain the blocker and do not produce a replacement.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,importlib.util,io,json,re,sqlite3,sys,tarfile,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent
P=H.parent/'ipm-source-repair/subtitle-ambiguity-20261210/rebuild.py'
sp=importlib.util.spec_from_file_location('subtitle_rebuild',P);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
SPEC={
'en':('en/bnc-clean2.lemmatized_spacy_ipm6.json',95796123,'5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e'),
'es':('es/es_wordlist.lemmatized_stanza_ipm6.json',972972054,'505c8211bdbe81d05604af7e9729b71a5e320111bafaaa5b9cd113b48713446d')
}
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz_write(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode())
def norm(w):return unicodedata.normalize('NFC',w).lower()
def valid(w):return bool(w) and w.isalpha() and len(w)<=45
def original(a):
    s,N,pin=SPEC[a.language];need(sha(a.raw)==pin,'locked source bytes')
    if a.language=='en':
        for j,line in enumerate(a.raw.open(encoding='utf8'),1):
            w,n,adjusted,*_=line.rstrip('\r\n').split('\t')
            yield j,w,int(n),int(adjusted)
    else:
        with tarfile.open(a.raw,'r:gz') as t:
            members=[x for x in t if x.isfile() and x.name.endswith('es_wordlist.json')]
            need(len(members)==1,'native SLR member')
            rows=json.load(t.extractfile(members[0]),object_pairs_hook=lambda x:x)
        for j,(w,n) in enumerate(rows,1):yield j,w,int(n),None
def historical_gate_diagnostic(a):
    """Enumerate documented alpha gate representations. Never select a
    denominator only because an unrelated arbitrary rule happens to match.
    If no exact supported rule matches, leave the original source held.
    """
    s,N,pin=SPEC[a.language];stats=C.Counter();rows=mass=0
    for j,w,n,adj in original(a):
        rows+=1;mass+=n;need(n>0 and (adj is None or 0<=adj<=n),'native count')
        for k,v in [('lower_alpha45',w.strip().lower()),('nfc_alpha45',norm(w.strip()))]:
            if valid(v):
                stats['raw:'+k]+=n
                if adj is not None:stats['adjusted:'+k]+=adj
        if w.strip().lower().isalpha():stats['raw:lower_alpha_no_length']+=n
        if norm(w.strip()).isalpha():stats['raw:nfc_alpha_no_length']+=n
        if adj is not None:stats['adjusted:all']+=adj
    stats['raw:all']=mass
    if a.language=='es':need((rows,mass)==(2976458,1030901626),'SLR original census')
    matches=[k for k,v in sorted(stats.items()) if v==N and k in {'raw:lower_alpha45','raw:nfc_alpha45','raw:lower_alpha_no_length','raw:nfc_alpha_no_length','raw:all'}]
    return dict(rows=rows,raw_count_mass=mass,locked_historical_denominator=N,diagnostic_masses=dict(stats),
                exactly_reproduced_raw_count_rules=matches)
def gate(w,rule):
    k=norm(w.strip()) if 'nfc' in rule else w.strip().lower()
    return rule=='raw:all' or k.isalpha() and ('no_length' in rule or len(k)<=45)
def source_heads(a,manifest,scope):
    heads=set();pins={}
    for s,x in sorted(manifest.items()):
        if x['language']!=a.language or any(z in s for z in ('/hermit_','/bnc-','/es_wordlist')):continue
        p=a.approved/s;need(sha(p)==x['adapted_sha256'],'native head identity list lock')
        for _,r in json.loads(p.read_bytes()).items():
            (w,_),=r.items();w=norm(w)
            if valid(w):heads.add(w)
        pins[s]=x['adapted_sha256']
    with sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        for w, in db.execute('SELECT word FROM ipm_lexeme WHERE language=?',(a.language,)):
            k=norm(w)
            if valid(k):heads.add(k)
    return heads,pins
def run(a):
    a.out.mkdir(parents=True,exist_ok=False)
    s,N,pin=SPEC[a.language];manifest=json.loads(a.manifest.read_bytes())
    need(sha(a.manifest)==m.MANIFEST and manifest[s]['sha256']==pin,'approved source manifest')
    need(sha(a.approved/s)==manifest[s]['adapted_sha256'],'approved source list lock')
    lock=json.loads(a.morph_lock.read_bytes());inv,mi=m.um_index(a.morph/lock[a.language][0],lock[a.language])
    lk,li=m.lookup_index(a.language,a.lookup)
    diagnostic=historical_gate_diagnostic(a)
    report=dict(source=s,source_sha256=pin,approved_sha256=manifest[s]['adapted_sha256'],
                original_count_diagnostic=diagnostic,source_definition='native published raw surface count events; conditional ambiguity inventory',
                candidate_inventory_not_proven_exhaustive=True,source_replacement_experimental_only=True,
                true_lexical_IPM_certified=False,sense_IPM_certified=False,production_changed=False,
                complete_surface_replay=False)
    if not diagnostic['exactly_reproduced_raw_count_rules']:
        report['state']='historical_eligibility_not_reproduced'
        write(a.out/'receipt.json',report);print('AGGREGATE_REPAIR',J(report),flush=True);return
    # Prefer the exact historical alpha45 gate, then retain all equal-mass
    # alternatives only if their per-event acceptance vector is identical.
    rules=diagnostic['exactly_reproduced_raw_count_rules']
    preferred=next((x for x in ('raw:lower_alpha45','raw:nfc_alpha45','raw:lower_alpha_no_length','raw:nfc_alpha_no_length','raw:all') if x in rules),None)
    identity,pins=source_heads(a,manifest,None)
    heads=identity|{h for vals in inv.values() for h,_ in vals}|{h for vals in lk.values() for h in vals}
    groups=C.Counter();unassigned=C.Counter();stat=C.Counter();eligible=0;rule_disagreement=0
    for j,w,n,adj in original(a):
        keep=gate(w,preferred)
        rule_disagreement+=any(gate(w,x)!=keep for x in rules)
        if not keep:stat['excluded_mass']+=n;continue
        eligible+=n;k=norm(w.strip())
        v={h for h,_ in inv.get(k,())}|lk.get(k,set())
        if k in heads and valid(k):v.add(k)
        if not v:unassigned[k]+=n;stat['unassigned_mass']+=n;continue
        groups[tuple(sorted(v))]+=n
        stat['ambiguous_mass' if len(v)>1 else 'singleton_inventory_mass']+=n
    need(eligible==N and sum(groups.values())+sum(unassigned.values())==N,'full event conservation')
    # Equal count mass does not identify a cleaning rule if different
    # events were selected. Keep that ambiguity as an explicit blocker.
    if rule_disagreement:
        report.update(state='equal_denominator_different_event_selection',rule_disagreement=rule_disagreement)
        write(a.out/'receipt.json',report);print('AGGREGATE_REPAIR',J(report),flush=True);return
    upper=C.Counter();lower=C.Counter()
    for v,n in groups.items():
        for h in v:upper[h]+=n
        if len(v)==1:lower[v[0]]+=n
    p=a.out/'allocation-groups.jsonl.gz';gz_write(p,([list(v),n] for v,n in sorted(groups.items())))
    q=a.out/'conditional-lemma-intervals.jsonl.gz'
    Q=D.Decimal('.000001')
    def ipm(n,mode):return str((D.Decimal(n)*1000000/N).quantize(Q,rounding=mode))
    U=sum(unassigned.values())
    gz_write(q,(dict(lemma=h,conditional_known_count_lower=lower[h],conditional_known_count_upper=upper[h],
                    conditional_IPM_including_unassigned_mass=['0.000000',ipm(min(N,upper[h]+U),D.ROUND_CEILING)])
                for h in sorted(upper)))
    gz_write(a.out/'unassigned-surface-counts.jsonl.gz',(dict(surface=w,count=n) for w,n in sorted(unassigned.items())))
    report.update(state='complete_conditional_surface_allocation',complete_surface_replay=True,
                  denominator=N,eligible_rule=preferred,equal_mass_gate_event_vectors_identical=True,
                  groups=len(groups),unassigned_eligible_count=U,candidate_lemma_keys=len(upper),
                  statistics=dict(stat),allocation_groups_sha256=sha(p),lemma_intervals_sha256=sha(q),
                  native_head_identity_source_locks=pins,unimorph=mi,lookup=li)
    write(a.out/'receipt.json',report);print('AGGREGATE_REPAIR',J(report),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--language',choices=('en','es'),required=True)
    for k in ('raw','manifest','approved','morph-lock','morph','lookup','base','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
