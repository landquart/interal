"""Read-only full integrity and exact development projection audit."""
import argparse, collections, gzip, json, pathlib, sqlite3, time
from retained_bridge import PINS, sha

def audit(root):
 start=time.monotonic()
 for name,pin in PINS.items():
  if sha(root/name)!=pin:raise ValueError(name)
 db=sqlite3.connect((root/'base.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for name in ('chain','glemm'):db.execute('attach database ? as '+name,((root/(name+'.sqlite')).resolve().as_uri()+'?mode=ro&immutable=1',))
 checks={}
 for name in ('main','chain','glemm'):
  checks[name]={'integrity':[r[0] for r in db.execute('pragma '+name+'.integrity_check')],'foreign_key_errors':len(list(db.execute('pragma '+name+'.foreign_key_check')))}
  assert checks[name]=={'integrity':['ok'],'foreign_key_errors':0},checks
 tables=('proposal','owner_proposal','chain.delta','glemm.delta')
 counts={t:db.execute('select count(*) from '+t).fetchone()[0] for t in tables}
 assert sum(counts.values())==5498947,counts
 for i,t in enumerate(tables):
  for u in tables[i+1:]:
   assert db.execute(f'select 1 from {t} a join {u} b using(query,language,word) limit 1').fetchone() is None,(t,u)
 with gzip.open(root/'frozen.jsonl.gz','rt') as f: dev=[r for r in map(json.loads,f) if r['split']=='development']
 metrics=collections.defaultdict(collections.Counter);miss=[];excluded=[]
 for r in dev:
  if not r['registered']:continue
  k=(r['query'],r['language'],r['word']);m=metrics[r['language']];m['total']+=1
  hit=any(db.execute(f'select 1 from {t} where (query,language,word)=(?,?,?)',k).fetchone() for t in tables)
  record=db.execute('select family,language,word,lexeme_id,sense_id,split,payload from archival_diagnostic where id=?',(r['id'],)).fetchone()
  assert record and record[1:6]==(r['language'],r['word'],r['lexeme_id'],r['sense_id'],'development') and r['family'] in (record[0],json.loads(record[6]).get('family_label_id')),r['id']
  m['hit' if hit else 'miss']+=1
  if not hit:miss.append(r)
  if db.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.status='excluded' and d.family_id=? and e.lexeme_id=? and e.sense_id=?",(r['family'],r['lexeme_id'],r['sense_id'])).fetchone():
   excluded.append({'id':r['id'],'hit':hit});m['excluded_hit' if hit else 'excluded_miss']+=1
 assert len(miss)==len({(r['query'],r['language'],r['word']) for r in miss})==800
 return {'pins':PINS,'integrity':checks,'pair_counts':counts,'pairs_disjoint':True,'development_total':len(dev),'registered':sum(m['total'] for m in metrics.values()),'by_language':metrics,'misses':len(miss),'excluded':excluded,'seconds':time.monotonic()-start,'independent_test_used':False,'production_changed':False}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args();r=audit(a.inputs);tmp=a.output.with_suffix('.partial');tmp.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');tmp.replace(a.output);print(json.dumps(r,ensure_ascii=False))
