#!/usr/bin/env python3
"""Replay source-only asymmetrical BNC bounds for six exact stade senses."""
import argparse,gzip,hashlib,json,lzma,re,sys
from collections import Counter,defaultdict
from decimal import Decimal as D, ROUND_UP
from pathlib import Path
from zipfile import ZipFile
p=argparse.ArgumentParser()
for n in ('raw','code','context','spelling','preflight','source-lock','source-root','output'):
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
pins={'context':'40ef0cb50163cd97abb3bf82f6ee6f465f6aebef96ec71daaccf8876cd712206',
      'spelling':'08d7842ea8417d855fdefee04abc0e39d7cb9b994ca2cc0a0ab16f851196ab3a',
      'preflight':'8ef691b2edadc307dbc1a51d8ba9fd45d5d13193e60a7635a91fc4317d34f9fa',
      'source_lock':'d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79'}
for n,h in pins.items():
    if sha(getattr(a,n))!=h:raise ValueError(n)
locked={'edition.zip':'5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5',
        'bnc-doc.num.xz':'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'}
for n,h in locked.items():
    if sha(a.raw/n)!=h:raise ValueError(n)
assert sha(a.code/'automatic_frequency.py')=='f9c6fef4d829a31c4f2eaae012210fe4844d8ca78d8f8e3a8b744926f2aaee22'
w='stade';sid='en/bnc-clean2.lemmatized_spacy_ipm6.json'
prior_context=json.loads(a.context.read_bytes())['targets'][w]
profile=json.loads(a.spelling.read_bytes())['profiles']['en'][w]
preflight=json.loads(a.preflight.read_bytes())['proofs'][w]
keys=prior_context['exact_possible_reading_keys']
assert keys==profile['scoped_keys']==preflight['exact_residual_scope_keys'] and len(keys)==6
assert prior_context['published_spelling_token_count']==preflight['raw_tokens']==15 and prior_context['positively_excluded_tokens']==5
prior_docs={x[0] for x in prior_context['document_loci']}
source=load_lock(a.source_lock,pins['source_lock'])
src={i:x for i,x in source.items() if x['language']=='en'}
assert set(src)==set(profile['sources'])
assert all(sha(a.source_root/i)==x['sha256'] for i,x in src.items())
csha='6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0'
b=gzip.decompress((a.code/'bnc-exact-independent-document-control-links.jsonl.gz').read_bytes())
assert dig(b)==csha
names={x['legacy_length_not_identity']:x for x in map(json.loads,b.splitlines())}
possible={
  24358:{'scope':'coastal_only','loci':[(462,2,'NN1'),(465,3,'NP0-NN1'),(495,2,'NP0-NN1'),(510,2,'NP0-NN1'),(1332,2,'NP0-NN1')]},
  129122:{'scope':'proper_name','loci':[(6911,3,'NN1-NP0')]},
  35600:{'scope':'proper_name','loci':[(1444,4,'NP0')]},
  36490:{'scope':'proper_name','loci':[(215,8,'NP0')]},
  37535:{'scope':'proper_name','loci':[(589,34,'NP0')]},
  43487:{'scope':'proper_name','loci':[(362,28,'NP0')]}}
assert not set(possible)&prior_docs and w not in ALL and w not in IND and not set(IND)&set(ALL)
raw=defaultdict(dict); links=defaultdict(dict); dup=set(); total=0
wanted={k.encode():k for k in set(ALL)|set(IND)|{w}}
with lzma.open(a.raw/'bnc-doc.num.xz','rb') as f:
    for ln,line in enumerate(f,1):
        wr,n,d=line.split()
        if wr not in wanted:continue
        d=int(d); n=int(n); wr=wanted[wr]
        if wr==w:total+=n
        if wr in IND:
            if wr in links[d]:dup.add(d)
            links[d][wr]=(ln,n)
        if d in possible:
            if wr in raw[d]:dup.add(d)
            raw[d][wr]=(ln,n)
assert ln==13183627 and total==15
rev=defaultdict(set)
for d,ds in links.items():
    if d in dup:continue
    for wr,(_,n) in ds.items():rev[wr,n].add(d)
wt=re.compile(rb'<w\b(?P<attrs>[^>]*)>(?P<lit>[^<]*)</w>',re.I)
sent=re.compile(rb'<s\b[^>]*\bn="(\d+)"[^>]*>.*?</s>',re.S)
attrs=re.compile(rb'([a-z0-9]+)="([^"]*)"')
def surface(m):return m['lit'].lower().strip().decode('utf-8')
accepted=[]; held={}; seen=set(); exclusions=Counter()
with ZipFile(a.raw/'edition.zip') as z:
    for d,review in sorted(possible.items()):
        r=names[d]; doc=r['document']
        if doc in seen:raise ValueError('duplicate document')
        seen.add(doc)
        b=z.read(doc)
        forms=Counter(map(surface,wt.finditer(b)))
        agree=Counter()
        for wr,n in forms.items():
            if wr in IND:
                for k in rev[wr,n]:agree[k]+=1
        sec=max((n for k,n in agree.items() if k!=d),default=0)
        c=agree[d]; t=sum(wr in forms or wr in links[d] for wr in IND)
        oc=sum(forms[wr]>0 and forms[wr]==raw[d].get(wr,(0,0))[1] for wr in ALL)
        ot=sum(wr in forms or wr in raw[d] for wr in ALL)
        assert [oc,ot]==[sum(map(len,r[x])) for x in ('matched_controls','controls_both_sources_nonzero_or_present')]
        check=[c,t,oc,ot,sec]
        if d in dup or c<20 or sec>c-10 or 100*c<90*t or 100*(c+oc)<90*(t+ot):
            held[str(d)]={'document':doc,'controls':check,'reason':'second disjoint document gate or unique legacy failed'}
            continue
        line,count=raw[d][w]
        assert count==forms[w]==len(review['loci'])
        risk={s:(i,tag) for s,i,tag in review['loci']}
        out=[]
        for m in sent.finditer(b):
            s=int(m[1])
            if s not in risk:continue
            i,tag=risk[s]
            tok=list(wt.finditer(m[0]))[i-1]
            at=dict(attrs.findall(tok['attrs']))
            assert surface(tok)==w and at[b'hw']==w.encode() and at[b'pos']==b'SUBST' and at[b'c5'].decode()==tag
            out.append([s,i,tag,line,count,dig(m[0])])
        assert len(out)==count and {x[0] for x in out}==set(risk)
        exclusions[review['scope']]+=count
        accepted.append([d,doc,dig(b),check,review['scope'],out])
assert sum(exclusions.values())<=10 and exclusions['coastal_only']>=0
DENO=D(95796123); q=D('.000001')
obs0={i:s['IPM'] for i,s in profile['sources'].items()}
bounds=[]
for key in keys:
    coast=key[2][1]==126073
    n=10-exclusions['proper_name']-(0 if coast else exclusions['coastal_only'])
    hi=str((n*1_000_000/DENO).quantize(q,rounding=ROUND_UP))
    obs=dict(obs0);obs[sid]=[0,float(hi)]
    F,c=recalc(src,obs)
    bounds.append({'exact_key':key,'BNC_upper_tokens':n,'BNC_IPM':[0,hi],'conditional_F':F,'category_intervals':c})
out={'schema':'stage643-v181-stade-disjoint-asymmetric-nontransfer-bounds/1','pins':pins,'new_proof_rows':accepted,
 'legacy_controls_sha256':csha,'locked_raw':locked,'old_excluded_all':5,'new_exclusions':dict(exclusions),
 'withheld_unverified_document_joins':held,'source_spelling_total':total,'senses':bounds,'strict_extra_rank_transition':False,
 'coastal_common_noun_lower_not_asserted':True,'canonical_changes':False,'counted_acceptance_delta':0}
a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
print(exclusions,held,[(b['exact_key'][2][1:3],b['BNC_upper_tokens'],b['conditional_F']) for b in bounds])
