#!/usr/bin/env python3
"""Replay a conditional BNC noun floor; no per-sense count or database write."""
import argparse,gzip,hashlib,json,lzma,re,sys
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_DOWN
from pathlib import Path
from zipfile import ZipFile
p=argparse.ArgumentParser()
for n in ('raw','code','source-lock','source-root','sensitivity','output'):p.add_argument('--'+n,type=Path,required=True)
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
scenlock='2e3f2640c1942d91240cbe28d94a0619a69222c5711d5fdbf8f3f7724da61061'
for n,h in rawlocks.items():
    if sha(a.raw/n)!=h:raise ValueError(n)
src={i:s for i,s in load_lock(a.source_lock,sourcelock).items() if s['language']=='en'}
if sha(a.sensitivity)!=scenlock or sha(a.source_root/sid)!=src[sid]['sha256']:
    raise ValueError('approved input drift')
scenario=json.loads(a.sensitivity.read_text())
forms={'stablemate','stablemates'}
lookup=json.loads(gzip.decompress((a.raw/'en_lookup.gz').read_bytes()))
global_forms=Counter()
for ln,t in enumerate((a.raw/'bnc-clean2.num').read_text().splitlines(),1):
    w,n,*_=t.split()
    if lookup.get(w,w)=='stablemate':global_forms[w]+=int(n)
published,=[v for x in json.loads((a.source_root/sid).read_text(),parse_float=Decimal).values() for w,v in x.items() if w=='stablemate']
den=Decimal(95796123)
if global_forms!={'stablemate':42,'stablemates':8} or (sum(global_forms.values())*1_000_000/den).quantize(Decimal('.000001'))!=published:
    raise ValueError('nonidentical published spelling')
selected={14459:{455:14},11616:{544:38},12852:{177:7},41651:{1509:33},18497:{235:21,242:17},44143:{1896:6},14928:{253:17},19190:{351:10},33317:{345:16}}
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
picked=Counter();packet=[]
with ZipFile(a.raw/'edition.zip') as z:
    for proxy,reviews in sorted(selected.items()):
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
        sn={int(m[1]):m for m in sent.finditer(data) if int(m[1]) in reviews}
        if set(sn)!=set(reviews):raise ValueError('sentence unavailable')
        tokens=[]
        for s,index in sorted(reviews.items()):
            w=list(wt.finditer(sn[s][0]))[index-1]
            form=surface(w)
            at=dict(attrs.findall(w['attrs']))
            if form not in forms or at[b'hw']!=b'stablemate' or at[b'pos']!=b'SUBST' or at[b'c5'] not in {b'NN1',b'NN2'}:
                raise ValueError('not the targeted ordinary noun')
            line,count=raw[form]
            if count!=literal[form]:raise ValueError('exact form count differs from legacy')
            picked[form]+=1
            tokens.append([s,index,form,line,count,at[b'c5'].decode()])
        packet.append([proxy,doc,digest(data),[c,t,olda,oldt,nxt],tokens])
total=sum(picked.values())
if total!=10 or any(picked[w]>global_forms[w] for w in picked):raise ValueError('noun subset exceeds approved source')
packet_hash=digest((json.dumps(packet,ensure_ascii=False,separators=(',',':'))+'\n').encode())
if packet_hash!='e8650a280695aed358d29498d88b980f317d54169f45701c52dda4a0da83006f':raise ValueError('independent provenance replay differs: '+packet_hash)
lo=(total*1_000_000/den).quantize(Decimal('.000001'),rounding=ROUND_DOWN)
if not Decimal(0)<lo<=published:raise ValueError('illegal lexical lower interval')
obs={i:v['IPM'] for i,v in scenario['profiles']['stablemate']['sources'].items()}
if obs[sid]!=[0,float(published)]:raise ValueError('D90 BNC mismatch')
obs[sid]=[float(lo),float(published)]
F,cats=recalc(src,obs)
sk=[x for x in scenario['exact_scopes'] if x[2][1]==307646]
if len(sk)!=2:raise ValueError('wrong exact archived scope count')
out=dict(schema='interal-v181-conditional-bnc-noun-floor/1',target='stablemate',language='en',part_of_speech='noun',
    raw_locks=rawlocks,control_packet_hashes=rawcontrol,source_sha256=src[sid]['sha256'],
    prior_sensitivity_sha256=scenlock,document_loci=packet,document_loci_sha256=packet_hash,
    reviewed_noun_tokens=total,published_spelling_token_count=sum(global_forms.values()),
    denominator=int(den),source_id=sid,IPM_interval=obs[sid],F_conditional_lexeme_only=F,
    exact_possible_reading_keys=sk,sense_frequency=None,project_lexeme_id=None,model_reference=None,
    model_registry_and_admission_required=True,canonical_changes=False,counted_resolution=False)
a.output.write_text(canon(out)+'\n',encoding='utf-8')
print(total,lo,F)
