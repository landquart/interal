"""Guard historical root identity, bound components, and POS continuity.
The output remains a search hypothesis. Never infer membership or semantic identity
from a title match; preserve unbound anchors and rejected routes for review.
"""
import collections as C, hashlib,json,pathlib as P,sqlite3,sys,time,resource
from modern_saturation import sha,canon,rows,write,node,saturate,witness,verify_pins,LANG
from historical_replay import source_form
POS={'N':'noun','V':'verb','A':'adj','ADV':'adv','R':'adv','noun':'noun','verb':'verb','adj':'adj','adv':'adv','name':'name','prefix':'prefix','suffix':'suffix','confix':'confix','affix':'affix','num':'num','prep':'prep','pron':'pron','intj':'intj','conj':'conj'}

def component_role(tpl,path):
 """Explicit affix/confix positions are not free lexemes. Unknown stays unknown."""
 if not path:return 'unknown'
 p=path[-1];term=p.get('term','');rel=p.get('relation','');name=tpl.get('name');args=tpl.get('args',{})
 if not term:return 'unknown'
 if term.startswith('-') or term.endswith('-'):return 'bound'
 if rel=='confix' or name=='confix':return 'bound'
 vals=[]
 for k,v in args.items():
  if isinstance(k,str) and k.isdigit() and int(k)>=2 and isinstance(v,str):
   x=v.split(':',1)[-1] if ':' in v else v
   if x.strip('-')==term:vals.append((int(k),x))
 if any(x.startswith('-') or x.endswith('-') for _,x in vals):return 'bound'
 if name=='prefix':return 'bound' if any(i==2 for i,_ in vals) else ('free' if vals else 'unknown')
 if name=='suffix':return 'bound' if any(i>2 for i,_ in vals) else ('free' if vals else 'unknown')
 if rel in ('prefix','suffix'):return 'unknown'
 if rel in ('af','affix') and not vals and not p.get('source_id') and not p.get('source_gloss'):return 'unknown'
 return 'free'

def main(root,inp,prev,work,out):
 sys.path.insert(0,str(prev));from redo_audit import articles,key
 start=time.monotonic();out.mkdir(parents=True,exist_ok=True)
 old=json.loads((prev/'final/receipt.json').read_text());m=json.loads((work/'modern1/receipt.json').read_text());prior=json.loads((work/'consolidated/receipt.json').read_text());verify_pins(root,old['pins']);verify_pins(inp,old['database_pins']);verify_pins(prev/'final',old['output_pins']);verify_pins(work/'modern1',m['output_pins']);verify_pins(work/'consolidated',prior['output_pins'])
 sys.path.insert(0,str(root/'publish'));import current_chain_audit as parser
 assert sha(root/'publish/current_chain_audit.py')==old['parser_sha256']
 roots=parser.get_anchors(root/'64_resume/unresolved-final/historical-articles.jsonl.gz');rootkeys={}
 for family,a in roots.items():
  forms={key(a['language'],v['form']) for v in a['aliases'].values()};forms|={key(a['language'],f['form']) for f in a['source']['article'].get('forms',[]) if source_form(f,a['pos'])};forms.discard(None);rootkeys['et11:element:'+family]=forms
 db=sqlite3.connect((inp/'base.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for n in ('chain','glemm'):db.execute('attach database ? as '+n,((inp/(n+'.sqlite')).resolve().as_uri()+'?mode=ro&immutable=1',))
 def present(k):return any(db.execute(f'select 1 from {t} where (query,language,word)=(?,?,?)',k).fetchone() for t in ('proposal','owner_proposal','chain.delta','glemm.delta'))
 dev=[r for r in rows(inp/'frozen.jsonl.gz') if r['split']=='development' and r['registered']];queries={r['query'] for r in dev};assert len(dev)==7108
 seed_rows={};seed_counts=C.Counter();nodes={n:(l,w) for n,l,w in db.execute('select id,language,word from chain.node')};wit={}
 for q,n,proof in db.execute('select query,node,proof from chain.seed order by query,node'):
  if q not in queries:continue
  l,w=nodes[n];a=roots.get(q.removeprefix('et11:element:'));k=key(l,w);state='historical_head_not_available'
  if a:
   if k in rootkeys[q]:state='documented_full_form' if not a['homonym_guard'] else 'homonym_reading_unbound'
   elif l!=a['language']:state='different_language_or_modern_head_unbound'
   else:state='different_historical_title_unbound'
   if a['source']['raw_sha256'] in proof and k in rootkeys[q]:state='exact_source_head'
  seed_rows[q,n]={'query':q,'node_id':n,'language':l,'word':w,'proof':json.loads(proof),'state':state,'validated_head':None if not a else {'language':a['language'],'word':a['headword'],'pos':a['pos'],'source':{x:a['source'][x] for x in ('edition','line','raw_sha256')}}};seed_counts[state]+=1
 for q,n,p,e,d in db.execute('select query,node,predecessor,edge,depth from chain.witness order by query,depth,node'):
  if q not in queries:continue
  if p is None:
   if (q,n) not in seed_rows:raise ValueError('missing seed identity')
   wit[q,n]=n
  else:
   if (q,p) not in wit:raise ValueError('non-topological or broken witness')
   wit[q,n]=wit[q,p]
 write(out/'seed-audit.jsonl',seed_rows.values());print('development seed states',seed_counts,flush=True)
 safe={'exact_source_head','documented_full_form'}
 def bound_chain(q,n):return (q,n) in wit and seed_rows[q,wit[q,n]]['state'] in safe
 # Verify source record and exact POS of previous article candidates; old chain-derived anchors are not automatically trusted.
 prior_by_hash={};prior_pairs=set()
 for p in (prev/'final/candidate-routes.jsonl',work/'run1/selected.jsonl',work/'hist1/selected.jsonl'):
  for r in rows(p):
   prior_by_hash[hashlib.sha256(canon(r).encode()).hexdigest()]=r;prior_pairs.add((r['query'],r['language'],r['word']))
 previous={};previous_pos=C.defaultdict(set)
 for h,r in prior_by_hash.items():
  q=r['query'];k=node(r['language'],r['word']);p=r.get('witness')
  if not k or q not in queries:continue
  for w in r.get('witnesses',[]):
   if (w.get('historical_anchor') and not w['historical_anchor'].get('homonym_guard')) or (isinstance(w.get('anchor_node'),int) and bound_chain(q,w['anchor_node'])):
    previous[q,k]=h
    if w.get('pos'):previous_pos[q,k].add(w['pos'])
  if p and p.get('terminal_mode') in ('typed_article_path','explicit_language_fragment'):
   a=p['anchor'];valid=(a.get('kind') in ('source_tagged_full_form','exact_historical_head') and not a.get('homonym_guard')) or (a.get('kind')=='previous_historical_node' and bound_chain(q,a['id']))
   if valid:
    previous[q,k]=h
    if p.get('terminal',{}).get('pos'):previous_pos[q,k].add(p['terminal']['pos'])
 # Recover article slots from pinned cached source; no new family-specific rules.
 article_by_source={};pos_by_word=C.defaultdict(set)
 for a,loc in articles(root):
  if not isinstance(a,dict):continue
  k=node(a.get('lang_code'),a.get('word'))
  if not k or not loc.get('sha256'):continue
  article_by_source[(loc['edition'],loc['sha256'],loc.get('url'))]=a
  if a.get('pos') in POS:pos_by_word[k].add(POS[a['pos']])
 # Source POS inventory is retained separately from lexical identity; multiple known POS are ambiguous.
 edges=[];counts=C.Counter();typed_edges=[];morph_edges=[]
 for e in rows(work/'modern1/modern-edges.jsonl.gz'):
  s=tuple(e['source_node']);d=tuple(e['target_node']);mode=e['mode'];counts[mode]+=1
  if mode=='glemm_definition':
   a=POS.get(e['source_pos']);b=POS.get(e['target_pos'])
   if not a or not b:counts['unsupported_morph_pos']+=1;continue
   pos_by_word[s].add(a);pos_by_word[d].add(b);morph_edges.append((s,d,a,b,e))
  elif mode.startswith('typed_'):
   loc=e['source'];a=article_by_source.get((loc['edition'],loc['sha256'],loc.get('url')))
   if a is None:raise ValueError('missing dictionary witness')
   tpl=a['etymology_templates'][e['template_slot']];role=component_role(tpl,e['path']);counts['typed_role_'+role]+=1
   if role=='free':typed_edges.append((s,d,e))
 adj=C.defaultdict(list);free_adj=C.defaultdict(list)
 for s,d,e in typed_edges:
  free_adj[s].append((d,e))
  sp=pos_by_word.get(s,set());dp=POS.get(e['pos'])
  # A title with several POS cannot be substituted without an explicit binding.
  if len(sp)==1 and dp:
   a=next(iter(sp));adj[(*s,a)].append(((*d,dp),{**e,'source_pos':a,'target_pos':dp,'source_pos_evidence':'unique_observed_pos_not_identity'}));counts['typed_pos_consistent']+=1
  else:counts['typed_pos_open']+=1
 for s,d,a,b,e in morph_edges:adj[(*s,a)].append(((*d,b),e))
 for g in (adj,free_adj):
  for s,ed in g.items():ed.sort(key=lambda t:(t[0],canon(t[1])))
 del morph_edges,article_by_source
 safe_seeds=C.defaultdict(dict);safe_pos_seeds=C.defaultdict(dict);audit=C.Counter();seed_audit=[]
 for r in rows(work/'modern1/modern-seeds.jsonl.gz'):
  q=r['query'];k=tuple(r['node']);a=r['anchor'];valid=bound_chain(q,a['id']) if a['kind']=='prior_chain_node' else (q,k) in previous
  state='root_bound_candidate' if valid else 'root_unbound_candidate';audit[state]+=1
  seed_audit.append({**r,'root_scope_state':state})
  if not valid:continue
  safe_seeds[q][k]=a
  poss=previous_pos.get((q,k)) or pos_by_word.get(k,set())
  if len(poss)==1:
   pos=next(iter(poss));safe_pos_seeds[q][(*k,pos)]={**a,'pos_hypothesis':pos}
  else:audit['ambiguous_or_missing_pos']+=1
 write(out/'modern-anchor-audit.jsonl.gz',seed_audit);print('anchor and role states',audit,counts,flush=True)
 original=list(rows(work/'consolidated/all800.jsonl'));misses={(r['query'],r['language'],r['word']):r for r in original};assert len(misses)==800
 primary={k for k,r in misses.items() if r['prior_route'] or r['new_nonexcluded_route'] or r['primary_new_route']};extended={k for k,r in misses.items() if not r['remaining_after_extended']};excluded={k for k,r in misses.items() if r['owner_excluded']};assert len(primary)==prior['totals']['primary']-6308 and len(extended)==prior['totals']['extended']-6308
 modes=(('root_bound_free_typed',free_adj,safe_seeds,{'typed_same_language','typed_cross_language'}),('root_bound_pos_typed',adj,safe_pos_seeds,{'typed_same_language','typed_cross_language'}),('root_bound_pos_definitions',adj,safe_pos_seeds,{'typed_same_language','typed_cross_language','glemm_definition'}))
 metrics={};selected={};allnew={};present_cache={}
 for name,g,seeds,allowed in modes:
  t=time.monotonic();result={};total=0
  for q,ss in sorted(seeds.items()):
   reach=saturate(g,ss,allowed)
   for n,step in sorted(reach.items()):
    if step[0] is None:continue
    k=(q,*n[:2]);total+=1
    if k not in present_cache:present_cache[k]=k in prior_pairs or present(k)
    if present_cache[k]:continue
    w=witness(reach,ss,n);result.setdefault(k,[]).append(w)
  hits=result.keys()&misses.keys();novel=hits-primary-excluded;new_ext=hits-extended-excluded
  metrics[name]={'total_pos_or_title_routes':total,'new_pairs':len(result),'new_primary_miss_hits':len(novel),'new_extended_miss_hits':len(new_ext),'new_ids':sorted(misses[k]['id'] for k in novel),'by_language':dict(C.Counter(k[1] for k in novel)),'new_pairs_by_language':dict(C.Counter(k[1] for k in result)),'known_excluded_hits':sorted(misses[k]['id'] for k in hits&excluded),'seconds':time.monotonic()-t}
  write(out/(name+'.jsonl.gz'),({'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','witnesses':v} for k,v in sorted(result.items())))
  allnew[name]=set(result)
  if name=='root_bound_free_typed':selected=result
  print(name,metrics[name],flush=True)
 novel=selected.keys()&misses.keys()-primary-excluded;extended_novel=selected.keys()&misses.keys()-extended-excluded
 guarded=set(allnew['root_bound_pos_definitions']);unguarded={tuple(r[x] for x in ('query','language','word')) for r in rows(work/'modern1/typed_and_definitions.jsonl.gz')}
 write(out/'all800-guarded.jsonl',[{**r,'guarded_typed_new':k in novel,'guarded_typed_new_after_extended':k in extended_novel,'guarded_pos_definition_candidate':k in guarded,'unguarded_definition_candidate':k in unguarded,'remaining_after_guarded_primary':k not in primary|novel,'remaining_after_guarded_extended':k not in extended|extended_novel,'membership_changed':False} for k,r in sorted(misses.items())])
 report={'schema':'stage641-scope-guard/1','previous_receipt_sha256':sha(work/'modern1/receipt.json'),'consolidated_receipt_sha256':sha(work/'consolidated/receipt.json'),'seed_states':dict(seed_counts),'modern_seed_states':dict(audit),'edge_counts':dict(counts),'variants':metrics,'selected':'root_bound_free_typed','primary_combined':prior['totals']['primary']+len(novel),'extended_combined':prior['totals']['extended']+len(extended_novel),'guarded_pos_definition_pairs':len(guarded),'unguarded_definition_pairs':len(unguarded),'unguarded_only_pairs':len(unguarded-guarded),'new_memberships':0,'scientific_false_positive_rate':None,'independent_test_used':False,'production_changed':False,'seconds':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'output_pins':{p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='receipt.json'}}
 (out/'receipt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print({k:v for k,v in report.items() if k not in ('output_pins','variants')},flush=True)
if __name__=='__main__':main(*map(P.Path,sys.argv[1:]))
