#!/usr/bin/env python3
"""Exact rational denominator reconstruction and pinned native POS envelopes."""
import argparse,collections as C,hashlib,json,lzma,sqlite3
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from original_caps import WAC,load_approved,rounded,upper,emit,need
from full_scan import sha,check,canon,broad,gzread
from read_public_7z import member_bytes
BASE='ecca53f4dda0847a79b7c3901b0fa0e3990fe47655bfc35b38a365b181a4c651'
PIN_NATIVE={
 'ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json':('rnc.tsv.xz','5bcafa223f79ed0b7b9547208f2ca6c07fe9a7abe4d5c3dbaad4f76210176827',64241339),
 'ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json':('ruwac.tsv.xz','200dbeafc12475392cd45f372e487865743cc6ab1fe0874c36b2afb67ab2a3f6',1464816263),
}
def feasible_denominator(counts,approved):
 """Maximum agreement across exact rational rounding intervals; no float ratios."""
 edges=C.Counter();n=0
 for w,c in counts.items():
  u=round(approved[w]*10**6)
  if c<=0 or u<=0:continue
  lo=(2*c*10**12)//(2*u+1)+1;hi=(2*c*10**12)//(2*u-1)
  if lo>hi:continue
  edges[lo]+=1;edges[hi+1]-=1;n+=1
 best=0;spans=[];cur=0;last=None
 for i,v in sorted(edges.items()):
  if last is not None and i>last:
   if cur>best:best=cur;spans=[]
   if cur==best and cur>0:
    if spans and spans[-1][1]==last-1:spans[-1][1]=i-1
    else:spans.append([last,i-1])
  cur+=v;last=i
 return best,spans,n

def wac(job):
 cfg,words,out,approved_root,raw,extra=job;l=cfg['language'];name,pin,body,_,_,nrows,total=WAC[l];p=extra/(name+'.7z');check(p,pin);approved=load_approved(cfg,approved_root);targets={broad(w) for w in words};h=hashlib.sha256();rem=b'';n=mass=0
 sums={e:C.Counter() for e in ('latin1','utf8')};buckets={e:C.defaultdict(list) for e in sums}; filtered={e:C.Counter() for e in sums}; literal={e:C.Counter() for e in sums}; first={e:C.Counter() for e in sums}
 for chunk in member_bytes(p):
  h.update(chunk);lines=(rem+chunk).split(b'\n');rem=lines.pop()
  for b in lines:
   n+=1;x,sep,w=b.removesuffix(b'\r').partition(b'\t');need(sep and x.isdigit(),'raw row');cnt=int(x);mass+=cnt
   for e in sums:
    try:v=w.decode(e)
    except UnicodeDecodeError:continue
    q=v.lower()
    if q in approved:
     sums[e][q]+=cnt
     if cnt>=100:filtered[e][q]+=cnt
     if v==q:literal[e][q]+=cnt
     first[e][q]=max(first[e][q],cnt)
    k=broad(v)
    if k in targets:buckets[e][k].append([n,v,cnt])
 need(not rem.strip() and (n,mass,h.hexdigest())==(nrows,total,body),'original body lock')
 hypotheses={f'{typ}:{e}':v for typ,d in [('all',sums),('min100beforemerge',filtered),('lowercaseonly',literal),('maxrawrow',first)] for e,v in d.items()};opts={e:feasible_denominator(s,approved) for e,s in hypotheses.items()};print(l,'denominator interval results',opts,flush=True)
 chosen=max(opts,key=lambda x:opts[x][0]);e=chosen.split(':')[1];best,spans,_=opts[chosen]
 if len(spans)!=1 or spans[0][0]!=spans[0][1] or best/len(approved)<.995:
  return dict(source=cfg['id'],held=True,reason='no unique denominator with >=99.5% reconciliation',options=opts,original_sha256=pin,original_body_sha256=body,original_rows=n)
 den=spans[0][0];matches=sum(rounded(c,den)==approved[w] for w,c in hypotheses[chosen].items());need(matches==best,'interval count');other={k:v for k,v in opts.items() if k!=chosen and v[0]==best};need(all(v[1]==spans for v in other.values()),'encoding denominator conflict')
 vals=C.defaultdict(list)
 for enc,items in buckets.items():
  for k,rows in items.items():
   for a in rows:vals[k].append(a+[upper(a[-1],den)])
 vals={k:sorted({(x[0],x[-2]):x for x in rows}.values()) for k,rows in vals.items()}
 return emit(cfg,words,approved,vals,dict(original_sha256=pin,original_body_sha256=body,normalizer=den,original_rows=n,original_total=mass,encoding=e,transform=chosen,approved_reconciled=matches,denominator_maximum_overlap=opts,source_url='https://wacky.sslmit.unibo.it/doku.php?id=frequency_lists',coverage='complete published raw lemma table, conditional on recorded normalization'),out)

def russian(job):
 cfg,words,out,approved_root,raw,extra=job;file,pin,den=PIN_NATIVE[cfg['id']];p=raw/file;check(p,pin);approved=load_approved(cfg,approved_root);targets={broad(w) for w in words};rows=C.defaultdict(list);counts=C.Counter();allowed=C.Counter();n=mass=0;mincnt=None
 with lzma.open(p,'rt',encoding='utf8') as f:
  for n,b in enumerate(f,1):
   key,count,*_=b.rstrip('\r\n').split('\t');w,sep,t=key.rpartition('_');w=w if sep else key;cnt=int(count);mass+=cnt;mincnt=cnt if mincnt is None else min(mincnt,cnt)
   counts[w.lower()]+=cnt
   if t in 'navmprsciq':allowed[w.lower()]+=cnt
   k=broad(w)
   if k in targets:rows[k].append([n,w+'_'+t,cnt,upper(cnt,den)])
 opts={'all_tags':sum(rounded(counts[w],den)==v for w,v in approved.items() if w in counts),'filtered_tags':sum(rounded(allowed[w],den)==v for w,v in approved.items() if w in allowed)};print(cfg['id'],'reconcile',opts,'n',n,'mass',mass,'min',mincnt,flush=True)
 if max(opts.values())/len(approved)<.995:return dict(source=cfg['id'],held=True,reason='native original aggregate reconciliation below 99.5%',options=opts,original_rows=n,original_total=mass,original_sha256=pin)
 return emit(cfg,words,approved,rows,dict(original_sha256=pin,normalizer=den,original_rows=n,original_total=mass,minimum_raw_count=mincnt,approved_reconciled=max(opts.values()),tag_options=opts,source_url='https://corpus.leeds.ac.uk/list.html',coverage='complete published native POS inventory, conditional on recorded normalization'),out,permit_absent=False)

def run(a):
 check(a.index,BASE);a.out.mkdir(exist_ok=False);target=C.defaultdict(set)
 with sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro',uri=True) as db:
  cfg={s:json.loads(p)['lock'] for s,p in db.execute('select id,payload from ipm_source')}
  for l,w in db.execute('select distinct language,word from ipm_lexeme'):target[l].add(w)
 for x in gzread(a.external):target[x['language']].add(x['word'])
 jobs=[(v,target[v['language']],a.out,a.approved,a.raw,a.extra) for v in cfg.values() if v['id'] in PIN_NATIVE or v['language'] in ('de','en') and v['id'].split('/')[1].startswith('sorted.')]
 results=[]
 with ProcessPoolExecutor(max_workers=4) as pool:
  tasks=[pool.submit(russian if j[0]['id'] in PIN_NATIVE else wac,j) for j in jobs]
  for t in tasks:results.append(t.result())
 receipt=dict(schema='stage643-exact-rounding-and-native-POS-envelopes/1',input_index_sha256=BASE,sources=sorted(results,key=lambda x:x['source']),approved_values_changed=False,sense_IPM_assigned=False,production_changed=False);(a.out/'receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('index','external','out','approved','raw','extra'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
