import gzip,json,sqlite3,sys
from pathlib import Path
from apply_exact_suffix import H,J,ro
P=Path(__file__).parent
a=json.loads((P/'source-all.json').read_text())
q=list(map(json.loads,gzip.open(sys.argv[2],'rt')))
out={}; used={'parents':{},'children':{}}
with sqlite3.connect(ro(Path(sys.argv[1])),uri=True) as c:
 for line in (P/'selected.tsv').read_text().splitlines():
  f,w,mod,parent,m,slot,quote,note=line.split('\t');slot=int(slot)
  fam='et11:family:'+f; ref=w+'\tnoun';[r]=[r for r in q if r['reference']==ref and r['family']==fam]
  [article]=[x for x in a['parents'][parent] if x['pos']=='noun']
  parent_sense=article['senses'][slot]
  mid='et11:membership:'+m
  raw, model=c.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=? and m.family=?',(mid,fam)).fetchone()
  bank=json.loads(raw)
  if parent=='manufacturing':
   # Use the approved direct-derivation scope rather than invent a clause for
   # the later edition, whose production article has no etymology section.
   ev=bank['source']['direct_reviewed_derivation']
   assert quote in bank['reviewed_chain'] and parent_sense['glosses']==bank['source']['dictionary']['senses'][slot]['glosses']
   witness=dict(kind='exact_archived_documented_derivation',payload_sha256=H(ev),dictionary_sha256=H(bank['source']['dictionary']))
  else:
   assert quote in (article['etymology'] or '')
   witness=dict(kind='literal_parent_etymology')
  d=dict(membership=mid,parent=parent,model=model,parent_line=article['line'],parent_slot=slot,parent_gloss=parent_sense['glosses'][0],parent_source_sense=parent_sense['id'],
         parent_payload_sha256=H(bank),historical_quote=quote,modifier=mod,interpretation=note,witness=witness)
  out[fam+'|'+ref]=d
  selected={k:article[k] for k in ('line','edition','raw_sha256','word','pos')} | {'etymology':quote if parent!='manufacturing' else None,'senses':{str(slot):parent_sense}}
  found=used['parents'].setdefault(parent,[])
  if not found:found.append(selected)
  else:assert found==[selected]
  key=r['census_key']+':'+str(r['source'][2])
  child=a['children'][key]
  used['children'][key]={k:child[k] for k in ('edition','line','raw_sha256','word','pos','slot','source_sense_id','glosses')} | {'etymology':'\n'.join(l.strip() for l in child['etymology'].splitlines() if l.strip().startswith('From '))}
(P/'decisions.json').write_text(J(out)+'\n')
(P/'source-articles.json').write_text(J(used)+'\n')
