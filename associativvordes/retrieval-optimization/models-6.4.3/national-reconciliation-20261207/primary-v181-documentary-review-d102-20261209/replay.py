#!/usr/bin/env python3
"""Replay conservative source-only precognition sense bounds from exact BNC loci."""
import argparse,gzip,hashlib,json,lzma,re,sys
from collections import Counter,defaultdict
from decimal import Decimal as D, ROUND_DOWN, ROUND_UP
from pathlib import Path
from zipfile import ZipFile
p=argparse.ArgumentParser()
for n in ('raw','code','approved','preflight','frontier','spelling','source-lock','source-root','output'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
sys.dont_write_bytecode=True
sys.path.insert(0,str(a.code.resolve()))
from replay_bnc_document_control_links import ALL
from replay_bnc_second_disjoint_document_witnesses import IND
from automatic_frequency import recalc,load_lock
def dig(b):return hashlib.sha256(b).hexdigest()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
lock={'edition.zip':'5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5',
 'bnc-doc.num.xz':'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040',
 'bnc-clean2.num':'5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e',
 'en_lookup.gz':'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'}
pins={'preflight':'8ef691b2edadc307dbc1a51d8ba9fd45d5d13193e60a7635a91fc4317d34f9fa',
      'spelling':'08d7842ea8417d855fdefee04abc0e39d7cb9b994ca2cc0a0ab16f851196ab3a',
      'source_lock':'d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79',
      'frontier':'c5c4e17a2a027af5b109b8fa29c7307510ad544ebe3dae8e81de4efac5d71d8e',
      'approved':'2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'}
for n,h in pins.items():
    if sha(getattr(a,n))!=h:raise ValueError(n)
for n,h in lock.items():
    if sha(a.raw/n)!=h:raise ValueError(n)
w='precognition'
spelling=json.loads(a.preflight.read_bytes())['proofs'][w]
assert spelling['raw_literals_and_line_number']==[[71743,w,16]] and spelling['raw_tokens']==16
keys=[k for k in spelling['exact_residual_scope_keys']]
front=json.loads(gzip.decompress(a.frontier.read_bytes()))
assert all(any(k==[f['family'],f['census_key'],f['source']] for f in front) for k in keys)
ls=json.loads(gzip.decompress((a.raw/'en_lookup.gz').read_bytes()))
global_forms=Counter()
for ln,t in enumerate((a.raw/'bnc-clean2.num').read_text().splitlines(),1):
    word,n,*_=t.split()
    if ls.get(word,word)==w:global_forms[word]+=int(n)
published,=[v for x in json.loads(a.approved.read_text(),parse_float=D).values() for name,v in x.items() if name==w]
den=D(95796123); q=D('.000001')
assert global_forms=={w:16} and (16*1_000_000/den).quantize(q)==published==D(spelling['published_row'][1])
assert w not in ALL and w not in IND and not set(ALL).intersection(IND)
rawcontrol={}
def jsonl(n,h,k):
    b=gzip.decompress((a.code/(n+'.jsonl.gz')).read_bytes())
    r=json.loads((a.code/(n+'-receipt.json')).read_text())
    if dig(b)!=h or r['output_sha256']!=h:raise ValueError(n)
    rawcontrol[n]=h
    return {x[k]:x for x in map(json.loads,b.splitlines())}
prior=jsonl('bnc-exact-independent-document-control-links',
    '6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0','legacy_length_not_identity')
links=jsonl('bnc-second-disjoint-document-links',
    'eebb1eaa3f6ed6eb1de03e8cb377a0babe5f165af8273d128e53ccab20a0acd5','legacy_proxy')
# Positive archival meanings, not assertions about whether the capacity exists.
selected={31790:{1566:(8,'psychic'),1600:(4,'psychic'),1603:(4,'psychic')},
          44577:{1460:(23,'psychic')},
          51068:{538:(12,'psychic'),1118:(4,'psychic')},29213:{43:(7,'legal')}}
wanted={t.encode() for t in set(ALL)|set(IND)|{w}}
raw=defaultdict(dict);total_legacy=0
with lzma.open(a.raw/'bnc-doc.num.xz','rb') as f:
    for ln,line in enumerate(f,1):
        word,n,d=line.split()
        if word not in wanted:continue
        d=int(d); n=int(n)
        if word==w.encode():total_legacy+=n
        if d not in selected:continue
        word=word.decode()
        if word in raw[d]:raise ValueError('duplicate for document')
        raw[d][word]=(ln,n)
assert ln==13183627 and total_legacy==16
wt=re.compile(rb'<w\b(?P<attrs>[^>]*)>(?P<lit>[^<]*)</w>',re.I)
sent=re.compile(rb'<s\b[^>]*\bn="(\d+)"[^>]*>.*?</s>',re.S)
attrs=re.compile(rb'([a-z0-9]+)="([^"]*)"')
def surface(m):return m['lit'].lower().strip().decode('utf-8')
packet=[]; held={}; picked=Counter(); seen=set()
with ZipFile(a.raw/'edition.zip') as z:
    for d,review in sorted(selected.items()):
        r=links[d]; doc=r['document']
        if doc in seen or doc!=prior[d]['document']:raise ValueError('nonunique link')
        seen.add(doc)
        b=z.read(doc); literal=Counter(map(surface,wt.finditer(b)))
        def agree(g):return [k for k in g if literal[k] and literal[k]==raw[d].get(k,(0,0))[1]]
        def active(g):return [k for k in g if literal[k] or k in raw[d]]
        c,t,oc,ot=len(agree(IND)),len(active(IND)),len(agree(ALL)),len(active(ALL))
        nxt=r['max_nonmatching_legacy_count']
        assert [c,t,oc,ot]==[r[k] for k in ('new_disjoint_controls_agree','new_disjoint_controls_present','prior_nonzero_controls_agree','prior_nonzero_controls_present')]
        assert [[word,*raw[d][word]] for word in sorted(agree(IND))]==r['matching_original_control_loci']
        if c<20 or nxt>c-10 or 100*c<90*t or 100*(c+oc)<90*(t+ot):
            held[str(d)]={'document':doc,'controls':[c,t,oc,ot,nxt],'reason':'disjoint identity below policy'}
            continue
        loci={}
        for m in sent.finditer(b):
            s=int(m[1])
            if s not in review:continue
            i,reading=review[s]
            tok=list(wt.finditer(m[0]))[i-1]
            attr=dict(attrs.findall(tok['attrs']))
            assert surface(tok)==w and attr[b'hw']==w.encode() and attr[b'pos']==b'SUBST' and attr[b'c5']==b'NN1'
            line,count=raw[d][w]
            assert count==literal[w]
            loci[s]=[s,i,reading,line,count,dig(m[0])]
            picked[reading]+=1
        assert set(loci)==set(review)
        packet.append([d,doc,dig(b),[c,t,oc,ot,nxt],[loci[s] for s in sorted(loci)]])
assert all(picked[k]>0 for k in ('legal','psychic'))
def bound(key,other):
    lo,hi=picked[key],16-picked[other]
    return {'verified_lower_tokens':lo,'upper_tokens':hi,'IPM':[str((lo*1_000_000/den).quantize(q,rounding=ROUND_DOWN)),str(min(published,(hi*1_000_000/den).quantize(q,rounding=ROUND_UP)))]}
out={'schema':'interal-v181-precognition-conditional-source-bounds/1','pinned_inputs':pins,'raw_inputs':lock,'control_inputs':rawcontrol,
     'exact_keys':keys,'rows':packet,'held_candidates':held,'source_spelling_tokens':16,'source_spelling_IPM':str(published),
     'bounds':{'psychic':bound('psychic','legal'),'legal':bound('legal','psychic')},
     'joint_constraint':'psychic + legal <= 16 source tokens; unresolved remainder could include other readings',
     'canonical_changes':False,'counted_acceptance_delta':0,'unverified_other_sources_not_transferred':True}
inputs={i:x for i,x in load_lock(a.source_lock,pins['source_lock']).items() if x['language']=='en'}
profile=json.loads(a.spelling.read_bytes())['profiles']['en'][w]
assert profile['scoped_keys']==keys and set(inputs)==set(profile['sources'])
obs={i:x['IPM'] for i,x in profile['sources'].items()}
sid='en/bnc-clean2.lemmatized_spacy_ipm6.json'
assert obs[sid]==[0,float(published)]
assert all(sha(a.source_root/i)==x['sha256'] for i,x in inputs.items())
assert recalc(inputs,obs)[0]==profile['F']
for b in out['bounds'].values():
    obs[sid]=list(map(float,b['IPM']))
    b['F_conditional'],b['category_intervals']=recalc(inputs,obs)
out['engine_sha256']=sha(a.code/'automatic_frequency.py')
assert out['engine_sha256']=='f9c6fef4d829a31c4f2eaae012210fe4844d8ca78d8f8e3a8b744926f2aaee22'
p1,p2=(out['bounds'][k]['F_conditional'] for k in ('psychic','legal'))
out['strict_dominance_proved']=p1[0]>p2[1] or p2[0]>p1[1]
a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
print(picked,out['bounds'],held)
