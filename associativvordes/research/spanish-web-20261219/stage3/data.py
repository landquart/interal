import os,json,time,sys,re
from pathlib import Path
dbs=['timing','domain','GSD','PUD','Ancora']
def blocks(db):return Path(db+'.conllu').read_text().strip().split('\n\n')
def texts(db):
 if db in dbs[:2]:return [json.loads(x)[1] for x in open(db+'.jsonl')]
 return [next(x[9:] for x in b.splitlines() if x.startswith('# text = ')) for b in blocks(db)]
def save(name,db,results,sec):
 assert len(results)==len(texts(db))
 p=Path(f'out/{name}.{db}.json')
 p.write_text(json.dumps(results,ensure_ascii=False))
 print(name,db,len(results),sum(map(len,results)),round(sec,4),flush=True)
