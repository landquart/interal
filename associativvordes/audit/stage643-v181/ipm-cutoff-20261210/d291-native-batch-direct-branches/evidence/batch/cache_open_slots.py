"""One selective native source pass for deduplicated unprotected development slots."""
import argparse,collections,gzip,hashlib,json,re,sqlite3
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('index',type=Path);p.add_argument('view');p.add_argument('lang',choices=['en','de'])
p.add_argument('source',type=Path)
a=p.parse_args()
assert re.fullmatch('stage643_v[0-9]+_effective_scope_formation',a.view)
s={'en':'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'}[a.lang]
with a.source.open('rb') as raw:assert hashlib.file_digest(raw,'sha256').hexdigest()==s
c=sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
q=f"""SELECT v.census_id,v.source_slot,v.reference,c.payload,v.original_slot
  FROM {a.view} v JOIN stage643_v181_reconciled_census c ON c.id=v.census_id
  WHERE json_extract(c.payload,'$.language')=? AND v.exact_whole_slot_status='undecided'
    AND v.development_overlay IS NULL ORDER BY v.census_id,v.source_slot"""
todo=collections.defaultdict(list); stats=collections.Counter()
for k,i,r,p,o in c.execute(q,(a.lang,)):
 d,x=json.loads(p),json.loads(o);z=x['source']
 if z[0]!=s:
  stats['separate_source_edition_not_copied']+=1; continue
 if x['holds']:
  stats['protected_explicit_hold_excluded']+=1;continue
 assert x['status']=='undecided' and not x.get('model')
 todo[z[1]].append(dict(census=k,family=d['family'],reference=r,census_source_slot=i,source_key=z,raw_glosses=x['glosses'],
      recorded_old_models=sorted(set(r['model'] for r in d['all_prior_source_roles'] if r['key']==z[-1]))))
cache={}
with gzip.open(a.source,'rb') as f:
 for n,b in enumerate(f,1):
  if n not in todo:continue
  j=json.loads(b);h=hashlib.sha256(b.rstrip(b'\r\n')).hexdigest()
  for a0 in todo[n]:
   s0=a0['source_key'];r=a0['reference']
   assert h==s0[3] and r==j['word']+'\t'+j['pos'],(n,s0,h,r,j['word'],j['pos'])
   z=j['senses'][s0[2]]
   assert z.get('id')==s0[4] and z.get('glosses',[])==a0['raw_glosses'],(n,s0)
  t=j.get('etymology_templates',[]);native_direct=[]
  for z in t:
   ar=z.get('args',{})
   # This is an inspection lead for exact documented native bases, not a basis
   # for automatically carrying a model or assuming a semantic sense match.
   if z.get('name') in {'affix','af','af+','suffix','suf','prefix','pre','compound','com','confix','surf','prefix+','suffix+'} and ar.get('1')==a.lang:
    bases=[v for k,v in sorted(ar.items()) if k.isdigit() and int(k)>=2 and isinstance(v,str) and not v.startswith(('-',':')) and not v.endswith('-')]
    native_direct.extend(bases)
  et=j.get('etymology_text') or j.get('etymology_texts',[])
  if a.lang=='de' and not native_direct:
   et0=' '.join(et) if isinstance(et,list) else et
   if 'Determinativkompositum' in et0:
    for m in re.finditer(r'(?:Substantiv(?:e|en)?|Verben|Verb)\s+([^.;]+)',et0):
     native_direct.extend(x.strip() for x in m.group(1).split(' und ') if x)
  cache[n]=dict(word=j['word'],pos=j['pos'],source_line=n,source_sha256=h,normalized_native_template_bases=sorted(set(native_direct)),
                etymology=et,targets=todo[n])
  if len(cache)==len(todo):break
assert set(cache)==set(todo)
print(json.dumps(dict(source_SHA=s,language=a.lang,distinct_articles=len(cache),exact_slots=sum(len(x['targets']) for x in cache.values()),other_scope_counts=stats,articles=cache,filename_not_an_identity=True,no_decisions_or_writes=True),ensure_ascii=False,sort_keys=True,indent=2))
