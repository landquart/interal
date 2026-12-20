
import concurrent.futures as cf, hashlib as h, json, os, re, time, urllib.parse as u, urllib.request as req
from pathlib import Path
from collections import Counter
import zstandard as z
from lxml import html, etree
BASE=Path(__file__).parent
API='https://rogue-scholar.org/api/records'
N=250
WORDS=re.compile(r"[^\W\d_]+(?:[’'][^\W\d_]+)*|\d+(?:[.,]\d+)*")
BOILER=re.compile(r"^(read (the )?(full (post|article)|more)|continue reading|continue to read|click here to read|this (article|post) (was )?(originally|first) (published|appeared)|translated (from|by))\b",re.I)
DECL=re.compile(r"machine[- ]translated|automatically translated|translation was generated|generated (entirely |primarily )?(by|using) (chatgpt|an? (ai|llm))",re.I)
EXC=re.compile(r'<blockquote\b|\bused with permission\b|\ball rights reserved\b',re.I)
CC='https://creativecommons.org/licenses/by/4.0/'
OGL='https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/'
def sha(b):return h.sha256(b).hexdigest()
def get(link,timeout=70):
 for i in range(3):
  try:
   with req.urlopen(req.Request(link,headers={'User-Agent':'InteralEnglishCorpusStage1/1.0; research corpus'}),timeout=timeout) as f:return f.read(),f.headers
  except Exception as e:
   if getattr(e,'code',0) in (401,403,404) or i==2:raise
   time.sleep(float(e.headers.get('Retry-After',3)) if getattr(e,'code',0)==429 and str(e.headers.get('Retry-After','3')).isdigit() else 2**i)
def plain(body):
 tree=html.fragment_fromstring(body,create_parent='div')
 for e in tree.xpath('.//script|.//style|.//noscript|.//iframe|.//figure|.//img|.//video|.//audio|.//form|.//svg|.//nav'):e.drop_tree()
 for e in tree.xpath('.//p|.//h1|.//h2|.//h3|.//h4|.//h5|.//h6|.//ul|.//ol|.//li|.//div|.//tr|.//pre|.//br'):
  e.tail='\n\n'+(e.tail or '')
  if e.tag!='br':e.text='\n\n'+(e.text or '')
 return '\n\n'.join(re.sub(r'[^\S\n]+',' ',p).strip() for p in re.split(r'\n\s*\n',tree.text_content()) if p.strip())
def doc(ct,*,did,link,title,body,date,authors,license='CC BY 4.0',license_url=CC,country=None,extra=None):
 def drop(reason):ct[reason]+=1
 if not (body and link and title and date and authors and all(authors)):return drop('missing_fulltext_or_attribution')
 host=u.urlsplit(link).hostname
 if not host or not link.startswith(('http://','https://')):return drop('invalid_source_uri')
 if EXC.search(body):return drop('potential_third_party_quote_or_rights_exception')
 try:text=plain(body)
 except (ValueError,TypeError,etree.ParserError):return drop('invalid_fulltext')
 if host=='pluralistic.net':
  if not re.search(r'This work.{0,100}is licensed under a Creative Commons Attribution 4\.0 license',text,re.I):return drop('missing_cc_by_notice')
  if re.search(r'(?:episode|part|chapter|seriali[sz]ed) .{0,45}(?:fiction|novel|book)|(?:fiction|novel).{0,50}(?:excerpt|chapter|installment)',text.split('This work')[0],re.I):return drop('potential_serial_fiction')
  text=re.split(r'\n\n(?:This work.{0,100}is licensed under a Creative Commons Attribution 4\.0 license)',text,maxsplit=1,flags=re.I)[0].strip()
 if any(BOILER.search(p.strip()) for p in text.split('\n\n')) or DECL.search(text):return drop('possible_incomplete_or_translation')
 if re.search(r'^(press release|ministerial statement|news release|news digest|media update|weekly (newsletter|roundup))\b',title,re.I):return drop('out_of_scope')
 n=sum(1 for _ in WORDS.finditer(text))
 if not 200<=n<=18000:return drop('length_limit')
 attr={'original_blog':link,'authors':authors,'license_url':license_url,'changes':'Converted from HTML to plain text, removing visual layout, media, and publisher licensing footer where present.'}
 if license.startswith('OGL'):attr['acknowledgment']='Contains public sector information licensed under the Open Government Licence v3.0.'
 d={'id':did,'text':text,'source':host.removeprefix('www.'),'genre':'blog','url':link,'date':date[:10],'country':country,'license':license,'words':n,'sha256':sha(text.encode()),'title':title,'author':authors,'attribution':attr}
 d.update(extra or {});return d
def archive(r,ct):
 m=r.get('metadata',{});c=r.get('custom_fields',{}); t=m.get('title','')
 if not any(x.get('id')=='eng' for x in m.get('languages',[])):ct['not_declared_english']+=1;return
 if m.get('resource_type',{}).get('id')!='publication-blogpost':ct['not_blogpost']+=1;return
 if [x.get('id') for x in m.get('rights',[])]!=['cc-by-4.0']:ct['not_cc_by_4_explicit']+=1;return
 link=next((x.get('identifier') for x in m.get('identifiers',[]) if x.get('scheme')=='url'),None)
 blog=c.get('journal:journal', {})
 return doc(ct,did='rogue-scholar:'+r['id'],link=link,title=t,body=c.get('rs:content_html'),date=m.get('publication_date'),
  authors=[x.get('person_or_org',{}).get('name') for x in m.get('creators',[])],
  extra={'blog':blog.get('title') if isinstance(blog,dict) else blog,'archive_doi':r.get('links',{}).get('doi'),'subjects':m.get('subjects',[]),'archive_updated':r.get('updated'),'archive_revision_id':r.get('revision_id')})
def write(name,url,parse,adapter):
 f=BASE/(name+'.jsonl.zst');audit=f.with_suffix('.audit.json')
 if f.exists() and audit.exists():return json.loads(audit.read_bytes())
 raw,headers=get(url)
 rows,total=parse(json.loads(raw),headers)
 ct=Counter();nw=nd=0;temp=f.with_suffix('.tmp')
 with z.open(temp,'wb',cctx=z.ZstdCompressor(level=5)) as out:
  for row in rows:
   d=adapter(row,ct)
   if d is not None:
    out.write(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode()+b'\n')
    nd+=1;nw+=d['words']
 os.replace(temp,f)
 o=dict(url=url,response_sha256=sha(raw),file=f.name,sha256=sha(f.read_bytes()),accepted=nd,words=nw,total=total,fetched=len(rows),rejected=ct)
 tmp=audit.with_suffix('.tmp');tmp.write_text(json.dumps(o));os.replace(tmp,audit)
 print(name,nd,nw,total,flush=True)
 return o
def rs(year,p):
 url=API+'?'+u.urlencode({'q':'metadata.publication_date:['+str(year)+'-01-01 TO '+str(year)+'-12-31]','size':N,'page':p,'sort':'oldest'})
 return write(f'rogue-{year}-{p:03}',url,lambda j,h:(j['hits']['hits'],j['hits']['total']),archive)
HOSTS=['socialworkwithadults.blog.gov.uk','naturalengland.blog.gov.uk','environmentagency.blog.gov.uk','defradigital.blog.gov.uk']
def wp(site,p):
 url='https://'+site+'/wp-json/wp/v2/posts?'+u.urlencode({'per_page':30,'page':p,'before':'2022-01-01T00:00:00','order':'desc','orderby':'date','_embed':'author'})
 gov=site.endswith('.blog.gov.uk')
 def adapter(r,ct):
  authors=[x.get('name') for x in r.get('_embedded',{}).get('author',[]) if x.get('name')]
  country='GB' if gov else None
  if not gov:authors=['Cory Doctorow']
  if not authors:ct['missing_individual_author']+=1;return
  link=r.get('link','')
  if u.urlsplit(link).hostname!=site or r.get('content',{}).get('protected'):ct['outside_source_or_protected']+=1;return
  return doc(ct,did='wp:'+site+':'+str(r['id']),link=link,title=plain(r.get('title',{}).get('rendered',' ')),body=r.get('content',{}).get('rendered'),date=r.get('date'),authors=authors,country=country,license='OGL-UK-3.0' if gov else 'CC BY 4.0',license_url=OGL if gov else CC,extra={'date_modified':r.get('modified'),'license_evidence':'https://www.blog.gov.uk/' if gov else link})
 return write(f'wp-{site}-{p:03}',url,lambda j,h:(j,int(h['X-WP-Total'])),adapter)
def harvest(args):
 def work(fetch,keys,n,threads):
  with cf.ThreadPoolExecutor(threads) as pool:
   fs={pool.submit(fetch,k,1):(k,1) for k in keys}
   while fs:
    for f in cf.as_completed(fs):
     k,p=fs.pop(f)
     try:out=f.result()
     except Exception as e:
      print(k,p,'UNAVAILABLE',repr(e),flush=True);continue
     if p==1:
      for p2 in range(2,(out['total']+n-1)//n+1):fs[pool.submit(fetch,k,p2)]=(k,p2)
     break
 if args.mode=='archive':work(rs,args.years,N,6)
 else:work(wp,HOSTS,30,4)
def select(args):
 docs=[];stats=Counter();accepted={};bys=Counter();byfam=Counter();byau=Counter();tokens=0;manifest=[]
 pinned=None
 if args.from_statistics:
  pinned=json.loads(Path(args.from_statistics).read_bytes())['checkpoints']
 files=sorted(BASE.glob('rogue-*.jsonl.zst'))+sorted(BASE.glob('wp-*.jsonl.zst')) if pinned is None else [BASE/item for item in sorted(pinned)]
 for f in files:
  ap=f.with_suffix('.audit.json')
  if not ap.exists():
   if pinned is not None: raise RuntimeError(f'missing pinned checkpoint: {f.name}')
   continue
  au=json.loads(ap.read_bytes())
  if pinned is not None and pinned[f.name]!=au:raise RuntimeError(f'changed pinned checkpoint: {f.name}')
  if sha(f.read_bytes())!=au['sha256']:raise RuntimeError('invalid checkpoint')
  stats.update(au['rejected']);accepted[f.name]=au
  with z.open(f,'rt',encoding='utf-8') as readers:
   for row in readers:
    d=json.loads(row);docs.append((0 if not d['id'].startswith('rogue-scholar:') else 1 if '2012'<=d['date'][:4]<='2022' else 2 if d['date'][:4]<'2012' else 3,sha(('InteralBlog1.0:'+d['id']).encode()),d))
 ids=set();hs=set();hns=set();urls=set();name=args.name
 seedsites=Counter();seedau=Counter();seedgov=0;selected=0
 if args.exclude_corpus:
  with z.open(args.exclude_corpus,'rt',encoding='utf-8') as fin:
   for row in fin:
    d=json.loads(row);w=d['words'];hx=d['sha256'];x=u.urlsplit(d['url'])
    ids.add(d['id']);hs.add(hx);urls.add((x.hostname.removeprefix('www.'),x.path.rstrip('/'),x.query))
    hns.add(sha(re.sub(r'\s+',' ',d['text']).casefold().encode()))
    seedsites[d['source']]+=w;seedau.update({a.casefold().strip():w for a in d['author']})
    if d['source'].endswith('.blog.gov.uk'):seedgov+=w

 of=BASE/(name+'.jsonl.zst');mf=BASE/(name+'.manifest.jsonl')
 with z.open(of.with_suffix('.tmp'),'wb',cctx=z.ZstdCompressor(level=7)) as out, open(mf.with_suffix('.tmp'),'w') as man:
  for _,_,d in sorted(docs,key=lambda d:(d[0],d[1],d[2]['id'])):
   w=d['words'];host=d['source']; au={a.casefold().strip() for a in d['author']};x=u.urlsplit(d['url']);url=(x.hostname.removeprefix('www.'),x.path.rstrip('/'),x.query)
   hn=sha(re.sub(r'\s+',' ',d['text']).casefold().encode())
   assert sha(d['text'].encode())==d['sha256'] and w==sum(1 for _ in WORDS.finditer(d['text']))
   family='GOV.UK' if host.endswith('.blog.gov.uk') else 'Pluralistic' if host=='pluralistic.net' else 'Rogue Scholar' if d['id'].startswith('rogue-scholar:') else 'Independent direct feeds'
   if d['id'] in ids or url in urls:stats['duplicated_id_or_url']+=1;continue
   if d['sha256'] in hs:stats['duplicate_text']+=1;continue
   if hn in hns:stats['duplicate_case_and_whitespace']+=1;continue
   if bys[host]+seedsites[host]+w>450000 or any(byau[a]+seedau[a]+w>150000 for a in au) or (family=='GOV.UK' and byfam[family]+seedgov+w>1800000):
    stats['concentration_cap']+=1;continue
   if tokens+w>args.target:stats['quota']+=1;continue
   ids.add(d['id']);hs.add(d['sha256']);hns.add(hn);urls.add(url);tokens+=w;selected+=1;bys[host]+=w;byau.update({a:w for a in au});byfam[family]+=w
   man.write(json.dumps({k:d[k] for k in ('id','sha256','source','url','words')})+'\n')
   out.write(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode()+b'\n')
 os.replace(of.with_suffix('.tmp'),of);os.replace(mf.with_suffix('.tmp'),mf)
 report=dict(words=tokens,docs=selected,sources=len(bys),excluded_corpus=Path(args.exclude_corpus).name if args.exclude_corpus else None,by_source=bys,by_family=byfam,rejected=stats,file=of.name,sha256=sha(of.read_bytes()),manifest=mf.name,manifest_sha256=sha(mf.read_bytes()),checkpoints=accepted)
 (BASE/(name+'.statistics.json')).write_text(json.dumps(report,indent=2,sort_keys=True))
 print({k:report[k] for k in ('words','docs','sources','by_family','rejected','file','sha256')},flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('archive','wordpress','select'));p.add_argument('--years',type=int,nargs='+',default=list(range(2022,2011,-1)));p.add_argument('--target',type=int,default=10_500_000);p.add_argument('--name',default='blogs-candidates');p.add_argument('--from-statistics');p.add_argument('--exclude-corpus')
 a=p.parse_args()
 if a.mode=='select':select(a)
 else:harvest(a)

