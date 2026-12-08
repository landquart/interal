import gzip,json,sqlite3,sys
from pathlib import Path
from apply_exact_suffix import H,J,ro
P=Path(__file__).parent
a=json.loads((P/'source-all.json').read_text())
q=list(map(json.loads,gzip.open(sys.argv[2],'rt')))
out={}; used={'parents':{},'children':{}}
with sqlite3.connect(ro(Path(sys.argv[1])),uri=True) as c:
 for line in (P/'selected.tsv').read_text().splitlines():
  w,pos,mod,parent,m,slot,quote,note=line.split('\t');slot=int(slot)
  ref=w+'\t'+pos;[r]=[r for r in q if r['reference']==ref]
  [article]=[x for x in a['parents'][parent] if x['pos']==pos and quote in (x['etymology'] or '')]
  parent_sense=article['senses'][slot]
  mid='et11:membership:'+m
  raw, model=c.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(mid,)).fetchone()
  d=dict(membership=mid,parent=parent,model=model,parent_line=article['line'],parent_slot=slot,parent_gloss=parent_sense['glosses'][0],parent_source_sense=parent_sense['id'],
         parent_payload_sha256=H(json.loads(raw)),historical_quote=quote,modifier=mod,interpretation=note)
  out[ref]=d
  selected={k:article[k] for k in ('line','edition','raw_sha256','word','pos')} | {'etymology':quote,'senses':{str(slot):parent_sense}}
  found=used['parents'].setdefault(parent,[])
  if not found:found.append(selected)
  else:
   if any(found[0][k]!=selected[k] for k in ('line','edition','raw_sha256','word','pos','etymology')):raise ValueError('conflicting parent articles')
   found[0]['senses'].update(selected['senses'])
  key=r['census_key']+':'+str(r['source'][2])
  child=a['children'][key]
  used['children'][key]={k:child[k] for k in ('edition','line','raw_sha256','word','pos','slot','source_sense_id','glosses')} | {'etymology':'\n'.join(l.strip() for l in child['etymology'].splitlines() if l.strip().startswith('From '))}
(P/'decisions.json').write_text(J(out)+'\n')
(P/'source-articles.json').write_text(J(used)+'\n')
