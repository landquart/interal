"""Find the exact first blocker of each current conditional-only source slot."""
import argparse,collections,gzip,hashlib,json,re,sqlite3
from pathlib import Path
from apply_batch4 import H,J,ro,req,sha
p=argparse.ArgumentParser()
p.add_argument('index',type=Path);p.add_argument('queue',type=Path);p.add_argument('articles',type=Path)
x=p.parse_args()
g=lambda f:list(map(json.loads,gzip.open(f,'rt')))
q=g(x.queue); arts={(a['source_sha256'],a['line']):a for a in g(x.articles)}
by=collections.Counter()
with sqlite3.connect(ro(x.index),uri=True) as db:
 pools=collections.defaultdict(list)
 for m,r in db.execute("select model,payload from stage643_current_recorded_pool where rank_table='stage643_model_rank'"):
  z=json.loads(r)
  for ref in z['recorded_competitors']:
   if ref[0]=='external':pools[z['language'],z['family'],ref[1]].append(m)
 bound=collections.defaultdict(list)
 for mid,f,lg,m,r in db.execute("select m.id,m.family,m.language,b.model_id,m.payload from membership m join binding b on m.id=b.membership_id where m.language in ('de','en')"):
  v=json.loads(r)
  if v.get('word'):bound[lg,f,v['word'].casefold()].append([mid,m,v.get('documented_first_component'),v.get('gloss')])
 for row in q:
  s=row['source'];a=arts[s[0],s[1]]; ident=(row['language'],row['family'],row['reference'])
  req(a['raw_sha256']==s[3],'source proof drift')
  census=json.loads(db.execute('select payload from stage643_v163_reconciled_census where id=?',(row['census_key'],)).fetchone()[0])
  req(tuple(census[k] for k in ('language','family','reference'))==ident and any(y==row['slot'] for y in census['slots']),'non-exact census slot')
  exact=[]
  for r in row['prior_roles']:
   t=r['table'];k=r['key']
   req(re.fullmatch(r'stage643_[a-z0-9_]+',t),'not a project evidence table')
   found=db.execute(f'select reference,payload from "{t}" where model=? and reading=?',(r['model'],k)).fetchall()
   exact.extend([dict(table=t,key=k,reference=ref,source_payload_sha256=r['sha256'],model=r['model'],model_live=bool(db.execute('select id from model where id=?',(r['model'],)).fetchone())) for ref,payload in found if hashlib.sha256(payload.encode()).hexdigest()==r['sha256']])
   req(any(y['table']==t and y['key']==k for y in exact),'previous role missing or changed: '+t+' '+k)
  text=a['etymology_text']
  prefix=re.search(r'(?:^|\n)From ([^ ]+-)(?: \(.*?\))? \+ (\w+)(?:\b|\.)',text)
  suffix=re.search(r'(?:^|\n)From (\w+) \+ (-[^ ,.]+)',text)
  parent=prefix.group(2) if prefix else suffix.group(1) if suffix else None
  bindings=bound[ident[0],ident[1],(parent or '').casefold()]
  competing=pools[ident]
  if exact:label='existing_scope_roles_need_handoff_not_new_research'
  elif len(census['slots'])>1 or census['supplementary_slots']:label='separate_source_senses'
  elif prefix and not bindings:label='independent_prefix_first_event_parent_pending'
  elif prefix:label='independent_prefix_first_event'
  elif suffix and not bindings:label='exact_parent_binding_pending'
  elif suffix:label='check_exact_suffix_history_and_live_rank'
  else:label='other_formation_needs_source'
  by[label]+=1
  print(J(dict(scope=H([*ident,s]),census_key=row['census_key'],language=ident[0],family=ident[1],reference=ident[2],
   source=s,parent=parent,candidate_parent_anchors=bindings,
   prior_scope_roles=exact,live_competitor_models=competing,blocker=label)))
print(J(dict(count=len(q),by_blocker=dict(by),base_sha256=sha(x.index))),file=__import__('sys').stderr)
