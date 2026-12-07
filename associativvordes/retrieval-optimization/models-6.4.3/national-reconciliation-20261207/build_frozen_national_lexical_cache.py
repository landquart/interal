#!/usr/bin/env python3
"""Materialize all requested original head/slot lines once, without reidentifying comparators."""
import argparse,collections,concurrent.futures,gzip,hashlib,json,re,sqlite3,zlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
EXPECTED={'en':'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',
'de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',
'ru':'86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e'}
RX=re.compile(rb'"word"\s*:\s*"((?:[^"\\]|\\.)*)"')
sha=lambda b:hashlib.sha256(b).hexdigest()
def rows(p):return map(json.loads,gzip.open(p,'rb'))
def demand(n,stage,census,priors):
 result={la:collections.defaultdict(set)for la in EXPECTED}; phys={la:set()for la in EXPECTED}
 for z in rows(census):
  l=z['language']
  if l not in EXPECTED:continue
  w=z['reference'].split('\t',1)[0]
  result[l][w].add('documented_exact_source_scope_census')
  for x in z['source_readings']:
   require(x['source_edition']==EXPECTED[l],'frozen physical source census edition drift')
   phys[l].add((x['physical_line'],x['raw_sha256'],w))
 for lane in ('less','cond'):
  d=n/f'active-handoff-v{stage}'/lane
  for x in rows(d/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz'):
   l=x['language']
   if l in EXPECTED and x['live_scopes']:result[l][x['word']].add('original_active_exact_base')
  for x in rows(d/f'{lane}-exact-recorded-competition.jsonl.gz'):
   l=x['language']
   if l not in EXPECTED or x['kind']!='external':continue
   ref=x['ref'];w=ref.split('\t',1)[0]
   result[l][w].add('typed_comparator'if '\t' in ref else 'untyped_search_only')
  for x in rows(priors/f'{lane}-exact-origin-queue.jsonl.gz'):
   if x['mirror']!='stage643_model_rank' or not x['rank_can_change']:continue
   for a in x['candidate_origins']:
    if a.get('word'):result[x['language']][a['word']].add('anonymous_origin_locator_only')
 return result,phys
def build(la,raw,words,phys,out):
 require(digest(raw)==EXPECTED[la],'original source full digest mismatch')
 wanted_line={i:(h,w)for i,h,w in phys}
 require(len(wanted_line)==len(phys),'incompatible exact original locator expectations')
 variants={json.dumps(w,ensure_ascii=a).encode()[1:-1]for w in words for a in (False,True)}
 target=out/f'{la}-original-lexical-cache.sqlite'
 tmp=target.with_suffix('.tmp')
 require(not tmp.exists(),'unfinished prior cache candidate')
 count=collections.Counter();unique=set();found={}
 with sqlite3.connect(tmp)as db,gzip.open(raw,'rb')as f:
  db.execute('pragma journal_mode=off')
  db.execute('pragma synchronous=off')
  db.execute('create table raw(line integer primary key,word text not null,pos text not null,sha256 text not null,body_z blob not null)')
  db.execute('create table target(word text not null,reason text not null,primary key(word,reason)) without rowid')
  db.executemany('insert into target values (?,?)',[(w,r)for w,p in sorted(words.items()) for r in sorted(p)])
  db.execute('create table meta(key text primary key,value text not null) without rowid')
  add=[]
  for i,b in enumerate(f,1):
   pinned=wanted_line.get(i);w0=RX.search(b)
   if not pinned and not (w0 and (w0[1] in variants or any(m[1] in variants for m in RX.finditer(b,w0.end())))):continue
   body=b.rstrip(b'\r\n');h=sha(body);j=json.loads(body);w=j.get('word');p=j.get('pos');l=j.get('lang_code')
   if pinned:
    require(pinned==(h,w) and l==la,'frozen physical source reading does not match expected exact preimage')
    found[i]=h
   if l!=la or w not in words:continue
   require(isinstance(p,str),'source comparator without POS')
   add.append((i,w,p,h,zlib.compress(body,3)));unique.add(w);count[p]+=1
   if len(add)>=250:
    db.executemany('insert into raw values (?,?,?,?,?)',add);add.clear()
  db.executemany('insert into raw values (?,?,?,?,?)',add)
  require(len(found)==len(wanted_line),'exact requested physical line lost')
  db.execute('create index raw_by_head on raw(word,pos,line)')
  meta=dict(language=la,edition_sha256=EXPECTED[la],pinned_physical_lines=len(found),heads_requested=len(words),
            heads_found=len(unique),exact_original_rows=sum(count.values()),rows_by_original_POS=dict(count),
            edits_no_membership_or_model_rank_change=True,translation_and_alias_identity_never_inferred=True,
            request_sha256=sha(canon({w:sorted(v)for w,v in words.items()}).encode()),original_license_and_edition_retained=True)
  db.executemany('insert into meta values (?,?)',[(k,canon(v))for k,v in sorted(meta.items())])
  db.commit()
  require(db.execute('pragma quick_check').fetchall()==[('ok',)],'cache SQLite integrity')
 tmp.replace(target)
 return meta|{'cache_sha256':digest(target),'language_file':target.name}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','census','priors','en','de','ru','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--version',type=int,required=True);a=p.parse_args()
 d,ph=demand(a.national,a.version,a.census,a.priors);a.out.mkdir(parents=True,exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:
  f=[e.submit(build,l,getattr(a,l),d[l],ph[l],a.out)for l in sorted(EXPECTED)]
  result=[v.result()for v in f]
 print(canon(result))
