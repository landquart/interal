#!/usr/bin/env python3
"""Replay controlled BNC exclusions; no per-sense count or database write."""
import argparse,gzip,hashlib,json,lzma,re,sys,math
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_UP
from pathlib import Path
from zipfile import ZipFile
p=argparse.ArgumentParser()
for n in ('raw','code','source-lock','source-root','sensitivity','output','manifest'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
sys.dont_write_bytecode=True
sys.path.insert(0,str(a.code.resolve()))
from replay_bnc_document_control_links import CONTROL_1,CONTROL_2,ALL
from replay_bnc_second_disjoint_document_witnesses import IND
from automatic_frequency import recalc,load_lock,canon
def digest(b):return hashlib.sha256(b).hexdigest()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
rawlocks={'edition.zip':'5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5',
 'bnc-doc.num.xz':'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040',
 'bnc-clean2.num':'5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e',
 'en_lookup.gz':'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'}
sid='en/bnc-clean2.lemmatized_spacy_ipm6.json'
sourcelock='d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79'
scenlock='08d7842ea8417d855fdefee04abc0e39d7cb9b994ca2cc0a0ab16f851196ab3a'
for n,h in rawlocks.items():
    if sha(a.raw/n)!=h:raise ValueError(n)
src={i:s for i,s in load_lock(a.source_lock,sourcelock).items() if s['language']=='en'}
if sha(a.sensitivity)!=scenlock or sha(a.source_root/sid)!=src[sid]['sha256']:
    raise ValueError('approved input drift')
scenario=json.loads(a.sensitivity.read_text())
manifest=json.loads(a.manifest.read_text())
forms=set().union(*(set(x['global_forms']) for x in manifest.values()))
lookup=json.loads(gzip.decompress((a.raw/'en_lookup.gz').read_bytes()))
global_forms=defaultdict(Counter)
for ln,t in enumerate((a.raw/'bnc-clean2.num').read_text().splitlines(),1):
    w,n,*_=t.split()
    key=lookup.get(w,w)
    if key in manifest:global_forms[key][w]+=int(n)
published={w:v for x in json.loads((a.source_root/sid).read_text(),parse_float=Decimal).values() for w,v in x.items() if w in manifest}
den=Decimal(95796123)
selected=defaultdict(list)
for target,m in manifest.items():
    if global_forms[target]!=m['global_forms'] or (sum(global_forms[target].values())*1_000_000/den).quantize(Decimal('.000001'))!=published[target]:
        raise ValueError('nonidentical published spelling: '+target)
    for proxy,docs in m['docs'].items():
        selected[int(proxy)].append((target,{int(k):v for k,v in docs.items()}))
rawcontrol={}
def jsonl(n,h):
    b=gzip.decompress((a.code/(n+'.jsonl.gz')).read_bytes())
    r=json.loads((a.code/(n+'-receipt.json')).read_text())
    if digest(b)!=h or r['output_sha256']!=h:raise ValueError(n)
    rawcontrol[n]=h
    return [json.loads(x) for x in b.splitlines()]
prior={x['legacy_length_not_identity']:x for x in jsonl('bnc-exact-independent-document-control-links',
    '6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0')}
links={x['legacy_proxy']:x for x in jsonl('bnc-second-disjoint-document-links',
    'eebb1eaa3f6ed6eb1de03e8cb377a0babe5f165af8273d128e53ccab20a0acd5')}
if forms.intersection((*ALL,*IND)) or set(ALL).intersection(IND) or len({links[i]['document'] for i in selected})!=len(selected):
    raise ValueError('circular or many-to-one linkage')
wanted={w.encode() for w in set(ALL)|set(IND)|forms}
ledger=defaultdict(dict)
with lzma.open(a.raw/'bnc-doc.num.xz','rb') as stream:
    for ln,line in enumerate(stream,1):
        w,n,d=line.split()
        if w not in wanted:continue
        d=int(d)
        if d not in selected:continue
        w=w.decode()
        if w in ledger[d]:raise ValueError('duplicate raw form for document')
        ledger[d][w]=(ln,int(n))
if ln!=13183627:raise ValueError('incomplete document source')
wt=re.compile(rb'<w\b(?P<attrs>[^>]*)>(?P<lit>[^<]*)</w>',re.I)
sent=re.compile(rb'<s\b[^>]*\bn="(\d+)"[^>]*>.*?</s>',re.S)
attrs=re.compile(rb'([a-z0-9]+)="([^"]*)"')
def surface(m):return m['lit'].lower().strip().decode('utf-8')
picked=defaultdict(Counter);packet=defaultdict(list)
with ZipFile(a.raw/'edition.zip') as z:
    for proxy,targets in sorted(selected.items()):
        r=links[proxy];q=prior[proxy];doc=r['document']
        if doc!=q['document']:raise ValueError('conflicting document')
        data=z.read(doc)
        literal=Counter(map(surface,wt.finditer(data)))
        raw=ledger[proxy]
        def agree(group):return [k for k in group if literal[k] and literal[k]==raw.get(k,(0,0))[1]]
        def active(group):return [k for k in group if literal[k] or k in raw]
        c,t=len(agree(IND)),len(active(IND))
        olda,oldt=len(agree(ALL)),len(active(ALL))
        nxt=r['max_nonmatching_legacy_count']
        if [c,t,olda,oldt]!=[r[k] for k in ('new_disjoint_controls_agree','new_disjoint_controls_present','prior_nonzero_controls_agree','prior_nonzero_controls_present')]:
            raise ValueError('control replay mismatch')
        if [[w,*raw[w]] for w in sorted(agree(IND))]!=r['matching_original_control_loci'] or c<20 or nxt>c-10 or 100*c<90*t or 100*(c+olda)<90*(t+oldt):
            raise ValueError('disjoint control failure')
        for target,reviews in targets:
            sn={int(m[1]):m for m in sent.finditer(data) if int(m[1]) in reviews}
            if set(sn)!=set(reviews):raise ValueError('sentence unavailable')
            tokens=[]
            allowed={tuple(k.split('/')) for k in manifest[target]['excluded_tags']}
            for s,indices in sorted(reviews.items()):
                if len(set(indices))!=len(indices):raise ValueError('duplicate locus')
                for index in sorted(indices):
                    w=list(wt.finditer(sn[s][0]))[index-1]
                    form=surface(w)
                    at=dict(attrs.findall(w['attrs']))
                    if form not in global_forms[target] or at[b'hw'].decode().lower()!=target or (at[b'pos'].decode(),at[b'c5'].decode()) not in allowed:
                        raise ValueError('not a positively reviewed token excluded from the exact scope')
                    line,count=raw[form]
                    if count!=literal[form]:raise ValueError('exact form count differs from legacy')
                    picked[target][form]+=1
                    tokens.append([s,index,form,line,count,at[b'c5'].decode()])
            packet[target].append([proxy,doc,digest(data),[c,t,olda,oldt,nxt],tokens])
out=dict(schema='interal-v181-conditional-bnc-pos-exclusion-upper/1', raw_locks=rawlocks,
         control_packet_hashes=rawcontrol, source_sha256=src[sid]['sha256'],
         prior_sensitivity_sha256=scenlock, denominator=int(den),source_id=sid,
         formation_and_scope_admission_required=True,canonical_changes=False,counted_resolution=False,targets={})
for target,m in sorted(manifest.items()):
    total=sum(picked[target].values())
    if total!=m['tokens'] or any(picked[target][w]>global_forms[target][w] for w in picked[target]):
        raise ValueError('noun subset exceeds approved source')
    packet_hash=digest((json.dumps(packet[target],ensure_ascii=False,separators=(',',':'))+'\n').encode())
    if m.get('expected_hash') and packet_hash!=m['expected_hash']:
        raise ValueError('independent provenance replay differs: '+packet_hash)
    upper_n=sum(global_forms[target].values())-total
    hi=min(published[target],(upper_n*1_000_000/den).quantize(Decimal('.000001'),rounding=ROUND_UP))
    obs={i:v['IPM'] for i,v in scenario['profiles']['en'][target]['sources'].items()}
    if obs[sid]!=[0,float(published[target])] or not Decimal(0)<=hi<=published[target]:
        raise ValueError('incompatible prior BNC spelling bound')
    obs[sid]=[0,float(hi)]
    F,cats=recalc(src,obs)
    sk=scenario['profiles']['en'][target]['scoped_keys']
    if sorted(x[2][1:3] for x in sk)!=sorted(m['legacy_scopes']):raise ValueError('wrong exact archived scopes')
    out['targets'][target]=dict(language='en',scope_exclusion=m['scope_exclusion'],manual_classification_required=True,
        document_loci=packet[target],document_loci_sha256=packet_hash,positively_excluded_tokens=total,
        published_spelling_token_count=sum(global_forms[target].values()),BNC_potentially_eligible_token_upper=upper_n,
        IPM_outer_interval=obs[sid],F_conditional_lexeme_only=F,exact_possible_reading_keys=sk,
        sense_frequency=None,project_lexeme_id=None,model_reference=None)
    print(target,total,hi,F)
a.output.write_text(canon(out)+'\n',encoding='utf-8')
