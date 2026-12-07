#!/usr/bin/env python3
"""Locked original-source envelopes, exact recorded spellings only."""
import collections as C,gzip,hashlib,json,math,sqlite3,csv,argparse,unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from full_scan import broad,sha,check,canon,gzread,gzwrite
from read_public_7z import member_bytes
from decimal import Decimal as D, ROUND_CEILING
BASE='430af577718bbcbc6bdc3f3ee26b2b350ce959f04d107e0f560bae3625a8b337'
def need(b,m):
 if not b:raise ValueError(m)
def valid(w):return bool(w) and len(w)<=45 and w.isalpha()
def rounded(n,d):return ((2*n*10**12+d)//(2*d))/10**6
def upper(n,d):return ((n*10**12+d-1)//d)/10**6
def load_approved(cfg,root):
 p=root/cfg['id'];check(p,cfg['sha256'],cfg['bytes']);r=json.loads(p.read_bytes());need(len(r)==cfg['records'],'source count');a={w:v for x in r.values() for w,v in x.items()};need(len(a)==len(r),'duplicate spelling');return a
def emit(cfg,words,approved,raw,meta,out,permit_absent=True):
 keys={broad(w) for w in words};obs=C.defaultdict(list)
 for w,v in approved.items():
  k=broad(w)
  if k in keys:obs[k].append([w,v])
 rs=[]
 for w in sorted(words):
  if not valid(w):continue
  k=broad(w);rows=raw.get(k,[])
  if not rows and not permit_absent:continue
  a=sorted(obs.get(k,[]));r={'language':cfg['language'],'word':w,'source':cfg['id'],'approved_sha256':cfg['sha256'],'raw_buckets':rows,'approved_broad_rows':a,'IPM_upper':max(math.fsum(x[-1] for x in rows),math.fsum(x[1] for x in a)),'original_absent':not bool(rows),'scope':'complete recorded normalization envelope, not non-equivalent spelling or token-level sense'};rs.append(r)
 f=out/(cfg['id'].replace('/','--')+'.jsonl.gz');gzwrite(f,rs);result=dict(source=cfg['id'],file=f.name,sha256=sha(f),rows=len(rs),raw_absent=sum(r['original_absent'] for r in rs),proof=meta);print(canon(result),flush=True);return result

def subtitle(job):
 cfg,words,root,raw,out,pin,hist=job;l=cfg['language'];year=hist['edition'];src=raw/(year+'-'+l+'.txt');lk=raw/(l+'.lookup.gz');check(src,pin['original_sha256']);check(lk,hist['archive_lookup_table_sha256']);need(pin['approved_sha256']==cfg['sha256'],'source pin');m=json.loads(gzip.decompress(lk.read_bytes()));summ=C.Counter();pre=C.defaultdict(set);loci=C.defaultdict(list);want={broad(w) for w in words if valid(w)}
 for n,b in enumerate(src.open('rb'),1):
  a0,n0=b.decode('utf8',errors='ignore').strip().rsplit(maxsplit=1);a=a0.lower().strip();cnt=int(n0)
  if not valid(a):continue
  v=m.get(a) or a
  if isinstance(v,(list,tuple)):v=v[0] if v else a
  k=str(v).lower().strip()
  if not valid(k):k=a
  summ[k]+=cnt
  for z in {broad(a),broad(k)}&want:pre[z].add(k);loci[z].append([n,a0,k,cnt])
 den=sum(summ.values());need((n,den,len(summ))==(pin['raw_line_count'],hist['original_actual_denominator'],hist['uncleaned_headwords']),'historical census')
 del m
 h=hashlib.sha256();h.update(b'{')
 for i,(w,cnt) in enumerate(sorted(summ.items(),key=lambda z:(-z[1],z[0])),1):
  if i>1:h.update(b',')
  h.update((json.dumps(str(i))+':'+json.dumps({w:rounded(cnt,den)},ensure_ascii=False,separators=(',',':'))).encode())
 h.update(b'}');need(h.hexdigest()==hist['published_uncleaned_sha256'],'historical uncleaned digest '+cfg['id']);approved=load_approved(cfg,root);unch=sum(rounded(summ[w],den)==v for w,v in approved.items() if w in summ);need(unch==hist['cleaned_amounts_unchanged'],'historical approved reconciliation')
 vals={k:[[a,summ[a],upper(summ[a],den)] for a in sorted(v)] for k,v in pre.items()};loc=out/(l+'-'+year+'-preimages.jsonl.gz');gzwrite(loc,({'key':k,'rows':v} for k,v in sorted(loci.items())))
 meta=dict(original_sha256=pin['original_sha256'],lookup_sha256=hist['archive_lookup_table_sha256'],replayed_uncleaned_sha256=h.hexdigest(),original_rows=n,normalizer=den,approved_reconciled=unch,preimages_file=loc.name,preimages_sha256=sha(loc),source_url=pin['source'],coverage='exact historical complete raw input and output preimage census')
 return emit(cfg,words,approved,vals,meta,out)

def dlex(job):
 cfg,words,root,raw,out=job;p=raw/'lem.tsv.gz';h=hashlib.sha256();tot=n=0;wanted={broad(w) for w in words};buckets=C.defaultdict(list);approved=load_approved(cfg,root);exact=C.Counter()
 with gzip.open(p,'rb') as f:
  hdr=next(f);h.update(hdr);need(hdr.decode('utf-8-sig').split('\t')[:4]==['lem_cit','lem_len','lem_freq_abs','lem_freq_nor'],'dlex columns')
  for n,b in enumerate(f,1):
   h.update(b);w,_,nc,*rest=b.decode('utf8').rstrip('\r\n').split('\t');cnt=int(nc);tot+=cnt;k=broad(w)
   if k in wanted:buckets[k].append([n+1,w,cnt])
   if w.lower() in approved:exact[w.lower()]+=cnt
 need((n,tot,h.hexdigest())==(1818745,122322977,'62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2'),'dlex original lock');match=sum(rounded(exact[w],tot)==v for w,v in approved.items());vals={k:[a+[upper(a[-1],tot)] for a in rows] for k,rows in buckets.items()}
 return emit(cfg,words,approved,vals,dict(original_sha256=h.hexdigest(),compressed_sha256=sha(p),normalizer=tot,original_rows=n,approved_reconciled=match,source_url='https://zenodo.org/records/15264903#dlex/data/lem.tsv',coverage='complete published raw lemma table'),out)
WAC={'fr':('fr','cf58927cf463ba2f8b67a0f2cf21996c0920e1ef9372e8cf592d3ae096aa1b48','479eccca7d6848a40e3f1e4d95e9a8f9e3bd852099df022a0f76e3a8f30a09f4',1290197149,119651,5182078,1613814648),'it':('it','3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd','a4e00668355a26380f98b8c5ad12f94ebcbd773e2a6ae6e4e0135a49aacfe138',1559249022,115937,4724603,1909826324),'en':('uk','d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4','fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb',None,None,10938989,2128165157),'de':('de','1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c','0c18eca29f31c1999fbfb84995ae32c925bc26b064862c79242b779791780a3d',None,None,14793403,1627169557)}
def wac(job):
 cfg,words,root,raw,out=job;l=cfg['language'];name,pin,body,den,nmatch,rows,total=WAC[l];p=raw/(name+'.7z');check(p,pin);approved=load_approved(cfg,root);target={broad(w) for w in words};h=hashlib.sha256();rem=b'';n=mass=0;encs=['latin1'] if den else ['utf8','latin1'];sums={e:C.Counter() for e in encs};buckets={e:C.defaultdict(list) for e in encs}
 for chunk in member_bytes(p):
  h.update(chunk);lines=(rem+chunk).split(b'\n');rem=lines.pop()
  for b in lines:
   n+=1;x,sep,w=b.removesuffix(b'\r').partition(b'\t');need(sep and x.isdigit(),'raw row');cnt=int(x);mass+=cnt
   for e in encs:
    try:v=w.decode(e)
    except UnicodeDecodeError:continue
    k=broad(v);q=v.lower()
    if q in approved:sums[e][q]+=cnt
    if k in target:buckets[e][k].append([n,v,cnt])
 need(not rem.strip() and (n,mass,h.hexdigest())==(rows,total,body),'wac body lock')
 if den:
  e='latin1';match=sum(rounded(sums[e][w],den)==v for w,v in approved.items());need(match==nmatch,'wac historical reconciliation')
 else:
  opts=[]
  for e in encs:
   mod=C.Counter(round(c*1_000_000/approved[w]) for w,c in sums[e].items() if c>=1000 and approved[w]>=1)
   for q,_ in mod.most_common(5):
    if q>0:opts.append((sum(rounded(sums[e][w],q)==v for w,v in approved.items()),e,q))
  opts.sort(reverse=True)
  if not opts or opts[0][0]/len(approved)<.995:
   r=dict(source=cfg['id'],held=True,reason='no validated denominator',options=opts[:6],original_sha256=pin,body_sha256=body,original_rows=n);print(canon(r),flush=True);return r
  match,e,den=opts[0];lo,hi=0,10**18
  for w,c in sums[e].items():
   v=approved[w]
   if v<1 or rounded(c,den)!=v:continue
   u=round(v*10**6);lo=max(lo,(2*c*10**12)//(2*u+1)+1);hi=min(hi,(2*c*10**12)//(2*u-1))
  if (lo,hi)!=(den,den):
   r=dict(source=cfg['id'],held=True,reason='denominator not uniquely reconstructed',options=opts[:6],integer_denominator_bounds=[lo,hi],original_sha256=pin,original_rows=n);print(canon(r),flush=True);return r
 vals={k:[a+[upper(a[-1],den)] for a in rows] for k,rows in buckets[e].items()};meta=dict(original_sha256=pin,original_body_sha256=body,normalizer=den,original_rows=n,original_total=mass,encoding=e,approved_reconciled=match,source_url='https://wacky.sslmit.unibo.it/doku.php?id=frequency_lists',coverage='complete original published lemma unigram list, not inferred min100 cutoff');return emit(cfg,words,approved,vals,meta,out)

def run(a):
 check(a.index,BASE);a.out.mkdir(parents=True,exist_ok=False)
 with sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro',uri=True) as db:
  cfg={s:json.loads(p)['lock'] for s,p in db.execute('select id,payload from ipm_source')};target=C.defaultdict(set)
  for l,w in db.execute('select distinct language,word from ipm_lexeme'):target[l].add(w)
 for x in gzread(a.external):target[x['language']].add(x['word'])
 pins=json.loads((a.historical/'subtitle-raw-surface-audit-receipt.json').read_text())['public_sources'];hist=[x for f in ('hermit-lookup-final-filter-provenance.jsonl.gz','english-german-historical-subtitle-preimages.jsonl.gz') for x in gzread(a.historical/f)]
 jobs=[(cfg[x['source']],target[x['language']],a.approved,a.subtitles,a.out,pins[x['edition']+'-'+x['language']],x) for x in hist];results=[]
 if a.mode=='subtitle':
  with ProcessPoolExecutor(max_workers=a.workers) as e:results.extend(e.map(subtitle,jobs))
 else:
  if a.mode=='native':results.append(dlex((cfg['de/dlexdb.lemma.cleaned_ipm6.json'],target['de'],a.approved,a.raw,a.out)))
  wjobs=[(v,target[v['language']],a.approved,a.raw,a.out) for v in cfg.values() if v['language'] in WAC and v['id'].split('/')[1].startswith('sorted.') and (a.raw/(WAC[v['language']][0]+'.7z')).is_file() and (a.mode=='native' and v['language'] in ('it','fr') or a.mode=='wac-ende' and v['language'] in ('en','de'))]
  with ProcessPoolExecutor(max_workers=a.workers) as e:results.extend(e.map(wac,wjobs))
 receipt=dict(schema='stage643-original-lemma-ceilings/1',input_index_sha256=BASE,targets={l:len(w) for l,w in sorted(target.items())},sources=sorted(results,key=lambda x:x['source']),approved_values_changed=False,sense_IPM_assigned=False,production_changed=False);(a.out/'receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for k in ('index','approved','raw','subtitles','historical','external','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--mode',choices=['subtitle','native','wac-ende'],required=True);p.add_argument('--workers',type=int,default=2);run(p.parse_args())
