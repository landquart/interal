import gzip,json,collections as C,unicodedata as U
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);args=p.parse_args();wdir=args.root/"pos"
projections=('less','cond')
def raw(proj):
 for r in map(json.loads,gzip.open(wdir/f'queue-{proj}/remaining-recorded-competitors.jsonl.gz','rt')):
  if r['language'] in {'en','de','ru'}: yield r
import sqlite3
c=sqlite3.connect((args.root/'current/cond/index.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
intake={id:json.loads(p) for id,p in c.execute('select id,payload from intake_identity')}
reviews={id:json.loads(p) for id,p in c.execute('select scope,payload from direct_model_review')}
def origins(r):
 for o in r['possible_origins']:
  if not o.get('word'):continue
  pos=(r['reference'].partition('\t')[2] or None) if r['kind']=='external' else None
  d=intake.get(o.get('scope'),{})
  if d.get('language')==r['language'] and d.get('word')==o['word'] and d.get('family')==r['family']:
   pos=d.get('pos') or pos
  yield o['word'],pos
 if r['kind']=='internal' and not r['possible_origins']:
  d=intake.get(r['reference'],{})
  if d.get('language')==r['language'] and d.get('family')==r['family'] and d.get('word'):
   yield d['word'],d.get('pos')
  else:
   d=reviews.get(r['reference'],{})
   if d.get('language')==r['language'] and d.get('family')==r['family'] and d.get('word'):
    yield d['word'],d.get('pos')
def stats(rows):
 keys=C.defaultdict(list); targets=set(); relation_targets=set(); missing=0; incl_word=set()
 for r in rows:
  k=(r['language'],r['family'],r['model'],r['kind'],r['reference'])
  keys[k].append(r)
  pairs=set(origins(r))
  if not pairs:missing+=1
  for w,pos in pairs:
   t=(U.normalize('NFC',w),pos)
   relation_targets.add((k,t))
   targets.add(t)
   incl_word.add(t[0])
 return {'queue_keys':len(keys),'rows_including_PROJECTION_duplicates':len(rows),'literal_target_and_POS_if_explicit':len(targets),'distinct_words_NFC_preserving_case':len(incl_word),'target_typed_POS':sum(pos is not None for w,pos in targets),'target_unknown_POS':sum(pos is None for w,pos in targets),'key_target_pairs':len(relation_targets),'no_literal_origins_rows':missing,'queue_keys_by_kind':dict(C.Counter(k[3] for k in keys))}
data={p:list(raw(p)) for p in projections}
data['union']=sum(data.values(),[])
r={p:{l:{'all':stats([z for z in rows if z['language']==l]),'external_only':stats([z for z in rows if z['language']==l and z['kind']=='external'])} for l in ['en','de','ru']} for p,rows in data.items()}
args.out.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
for p, ls in r.items():
 for l, info in ls.items():
  def sm(x):
   return tuple(x[k] for k in ('queue_keys','literal_target_and_POS_if_explicit','distinct_words_NFC_preserving_case','target_typed_POS','target_unknown_POS','no_literal_origins_rows'))
  print(p,l,sm(info['all']),sm(info['external_only']),info['all']['queue_keys_by_kind'])
