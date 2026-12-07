#!/usr/bin/env python3
"""Prioritize cross-model native-formation links when original article identifies exact reading."""
import argparse,collections,functools,gzip,hashlib,json,re,sqlite3,unicodedata,zlib,zipfile
from pathlib import Path
from reconcile_national_formation import canon,digest,require
N={'en','de','ru'}
PIN={'en':'bc3e7c565e210795ccb7c95da894dc71bf4de352c5e263f178f233157ef8aec5','de':'1b86924f4102ae3d1a4092f727b66464d4d0cf0eb6be8335530bbcbb18516217','ru':'667d8297eead4114b31d3776807bac31ca5e7479aebf8ac6b1b64f3fcef3fd68'}
S={'affix','af','suffix','suf','compound','com','prefix','pre'}
def sha(a):return hashlib.sha256(a).hexdigest()
def norm(w):return unicodedata.normalize('NFC',w.replace('\u0301','')).strip()
def match_formation(d,lg):
 for e in d.get('etymology_templates',[]):
  a=e.get('args',{})
  if e['name'] not in S or a.get('1')!=lg:continue
  # Positional morphological anchors only; surface output or a remote cognate is not a parent.
  terms=[norm(v) for k,v in sorted(a.items()) if k.isnumeric() and int(k)>=2 and isinstance(v,str)and v and not v[0]in '-*' and not v[-1]=='-']
  for t in terms:yield t,'original_native_template',e
 if lg=='de':
  for e in d.get('etymology_texts',[]):
   m=re.match(r'(?:Determinativkompositum|Zusammensetzung|Ableitung) aus ([^.;]+)',e)
   if not m:continue
   for v in m[1].split(' und '):
    if re.fullmatch(r'[\w]+',v,re.U):yield norm(v),'explicit_original_native_description',e
def cross(n,stage,cats,archive,out):
 with zipfile.ZipFile(archive)as a:
  senses={x['id']:x for x in map(json.loads,a.open('database/senses.jsonl'))}
 native={}
 for l in N:
  p=cats/f'{l}-original-lexical-cache.sqlite'
  h=digest(p)
  require(h==PIN[l],'immutable original source cache changed')
  native[l]=(sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True),h)
 @functools.lru_cache(None)
 def raw(l,w):
  c,h=native[l];ret=[]
  for i,pos,hs,b in c.execute('select line,pos,sha256,body_z from raw where word=?',(w,)):
   b=zlib.decompress(b);require(sha(b)==hs,'original native physical row changed')
   ret.append((i,pos,hs,json.loads(b)))
  return ret
 rows=[]
 counters=collections.Counter()
 for lane in ('less','cond'):
  p=n/f'active-handoff-v{stage}'/lane
  meta=json.loads((p/f'{lane}-receipt.json').read_text())
  f=p/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz'
  require(digest(f)=={j['file']:j['sha256']for j in meta['outputs']}[f.name],'validated handoff drift')
  symbols=collections.defaultdict(list); accepted=[]
  for b in gzip.open(f,'rb'):
   x=json.loads(b);lg=x['language']
   if lg not in N:continue
   for z in x['live_scopes']:
    fam=z['model'].split(':')[2]
    a=(x,z,sha(b))
    symbols[lg,fam,norm(x['word'])].append(a)
    accepted.append((lg,fam,*a))
  for l,fam,a,z,h in accepted:
   ident=z['sense'];word=a['word'];model=z['model'];scope=z['scope']
   if ident not in senses or not scope.startswith('et11:') or ':prefix:' not in model or ':postroot:' in model:continue
   gloss=senses[ident]['gloss']; found=[]
   for line,pos,hs,d in raw(l,word):
    for i,g in enumerate(d.get('senses',[])):
     if g.get('form_of')or g.get('alt_of')or gloss not in g.get('glosses',[]):continue
     found.append((line,pos,hs,d,i,g))
   if len(found)!=1:continue
   ctr=counters[lane,l,'distinct_exact_native_source_gloss'];counters[lane,l,'distinct_exact_native_source_gloss']=ctr+1
   line,pos,hs,d,i,g=found[0]
   for leaf,typ,proof in match_formation(d,l):
    if leaf==word or leaf.casefold()==word.casefold():continue
    dest=sorted(symbols[l,fam,leaf],key=lambda t:t[1]['scope'])
    if len(dest)!=1:continue
    b,k,j=dest[0]
    if k['model']==model or ':prefix:' in k['model'] and ':postroot:' not in k['model']:continue
    payload=dict(lane=lane,pinned_db_sha256=meta['database_sha256'],language=l,family=fam,exact_source=z,exact_target=k,word=word,anchor=b['word'],
     source_row_F=a['F'],source_export_row_sha256=h,anchor_export_row_sha256=j,archived_exact_gloss=gloss,
     anchor_archived_exact_gloss=senses.get(k['sense'],{}).get('gloss'),frozen_native_sha256=native[l][1],source_native_line=line,
     source_original_sha256=hs,source_pos=pos,source_slot=i,source_slot_identity=g.get('id'),own_etymology_literal_proof=proof,proof_type=typ,
     no_automatic_admission_or_classification=True,still_requires_exact_same_formative_and_anchor_semantics=True)
    rows.append(payload)
    counters[lane,l,'cross_model_exact_native_template_and_unique_current_anchor']+=1
 rows.sort(key=lambda t:(t['language'],t['family'],t['word'],t['lane'],t['anchor']))
 out.mkdir(exist_ok=True,parents=True);p=out/'exact-serial-parent-next-lookups.jsonl.gz'
 p.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in rows).encode(),mtime=0))
 r=dict(stage=stage,lookup_only=True,no_shared_rank_merge_or_index_mutations=True,counts=[[*k,v]for k,v in sorted(counters.items())],sha256=digest(p))
 (out/'exact-serial-parent-next-receipt.json').write_text(canon(r)+'\n')
 print(canon(r))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','cache','archive','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--version',type=int,required=True)
 z=p.parse_args();cross(z.root,z.version,z.cache,z.archive,z.out)
