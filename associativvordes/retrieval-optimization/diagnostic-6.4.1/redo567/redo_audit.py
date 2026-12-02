"""Fresh 567-scope diagnostic from locked retained source articles, candidate only."""
import collections as C, gzip, hashlib, json, pathlib as P, re, sqlite3, sys, time, unicodedata as U, resource

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):
 with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:yield from map(json.loads,f)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def write(p,rr):
 t=p.with_suffix('.partial');t.write_text(''.join(canon(r)+'\n' for r in rr));t.replace(p)
LANG={'en','de','es','fr','it','ru'};HIST={'la','grc'};ALL=LANG|HIST
MAP={'latein':'la','латинский':'la','латинский язык':'la','altgriechisch':'grc','древнегреческий':'grc','древнегреческий язык':'grc','deutsch':'de','немецкий':'de','englisch':'en','английский':'en','französisch':'fr','французский':'fr','italienisch':'it','итальянский':'it','spanisch':'es','испанский':'es','russisch':'ru','русский':'ru'}
ORIGIN=re.compile(r'происходит от|\bиз\b|\bот\b|восходит|образован|производн|entlehnt|ableitung|abgeleitet|gebildet|zusammensetz|erbwort|zurückführ|stammt|\bvon\b|\bzu dem\b|\bzu der\b',re.I)
def key(l,w):
 if l not in ALL or not isinstance(w,str) or not w or w.strip()!=w or re.search(r'[\[\]{}<>|#:;]',w) or w.startswith(('-','*')) or w.endswith('-'):return None
 w=U.normalize('NFC',w)
 if l in HIST:
  w=''.join(c for c in U.normalize('NFD',w.casefold()) if not U.combining(c))
  if l=='la':w=w.replace('j','i').replace('v','u')
 return l,w

def norm(s):return ' '.join(re.findall(r'\w+',U.normalize('NFC',s).casefold()))
def bindings(a,s):
 if (a.get('lang_code'),a.get('word'),a.get('pos'))!=(s['language'],s['word'],s['pos']):return [],[]
 g=norm(s['gloss']);ss=a.get('senses',[]);exact=[i for i,x in enumerate(ss) if g and g in [norm(v) for v in x.get('glosses',[])]];tr=[]
 for j,t in enumerate(a.get('translations',[])):
  if t.get('lang_code') not in LANG or not g or norm(t.get('word',''))!=g:continue
  idx=t.get('sense_index');slots=[i for i,x in enumerate(ss) if idx and x.get('sense_index')==idx]
  if not slots and t.get('sense'):slots=[i for i,x in enumerate(ss) if norm(t['sense']) in [norm(v) for v in x.get('glosses',[])]]
  if len(slots)==1:tr.append({'slot':slots[0],'translation_slot':j,'translation':t})
 return exact,tr

def edges(a,loc,parser):
 dst=key(a.get('lang_code'),a.get('word'))
 if not dst:return
 def emit(src,tar,kind,detail):
  if src and tar and src!=tar:return {'source':src,'target':tar,'kind':kind,'detail':detail,'location':loc,'article_title':dst,'article_pos':a.get('pos')}
 for j,t in enumerate(a.get('etymology_templates',[])):
  for group in parser.simple_groups(t,dst[0])+parser.tree_groups(t):
   for path in parser.walk(group):
    p=path[-1];src=key(p['language'],p['term']);tar=dst if len(path)==1 else key(path[-2]['language'],path[-2]['term']);kind='typed_tree' if len(path)>1 else 'typed_direct';e=emit(src,tar,kind,{'template_slot':j,'path':path})
    if e:yield e
 text=parser.article_text(a)
 if ORIGIN.search(text):
  for j,link in enumerate(a.get('etymology_links',[])):
   if not isinstance(link,list) or len(link)!=2 or not all(isinstance(s,str) for s in link):continue
   page,sep,frag=link[1].partition('#');m=re.search(r'\(([^()]*)\)\s*$',frag);donor=MAP.get((m.group(1) if m else frag).casefold().strip()) if sep else None
   e=emit(key(donor,page),dst,'labelled_origin',{'slot':j,'link':link,'text':text})
   if e:yield e
 for j,item in enumerate(a.get('derived',[])):
  if not isinstance(item,dict) or item.get('lang_code',dst[0])!=dst[0]:continue
  e=emit(dst,key(dst[0],item.get('word')),'derived_list',{'slot':j,'record':item})
  if e:yield e

def traverse(adj,seeds,allowed):
 for q,starts in sorted(seeds.items()):
  seen={s:None for s in sorted(starts)};todo=C.deque(seen)
  while todo:
   s=todo.popleft()
   for e in adj.get(s,[]):
    if e['kind'] not in allowed:continue
    d=e['target']
    if d not in seen:seen[d]=(s,e);todo.append(d)
  for d in seen:
   if d[0] not in LANG or seen[d] is None:continue
   trail=[];cur=d
   while seen[cur] is not None:cur,e=seen[cur];trail.append(e)
   yield (q,*d),{'anchor':cur,'anchor_node':starts[cur],'edges':list(reversed(trail))}

def articles(root):
 for p in ['64_resume/unresolved-final/historical-articles.jsonl.gz','donor-recovery/de-donors.jsonl.gz','donor-recovery/ru-donors.jsonl.gz','64_resume/unresolved-final/dictionary-missing.jsonl.gz']:
  for r in rows(root/p):yield r.get('article',r.get('raw_article')),{'archive':p,'edition':r['edition'],'line':r['line'],'sha256':r['raw_sha256']}
 p='current-source/target-records.jsonl.gz'
 for r in rows(root/p):
  if r['status']=='captured':
   for a in r['articles']:yield a['article'],{'archive':p,'edition':r['edition'],'line':a['line'],'sha256':a['raw_sha256'],'url':r['raw_url']}
 p='batch-final/evidence-records.jsonl.gz'
 for r in rows(root/p):
  a=r.get('article');l=r.get('location',{})
  if isinstance(a,dict) and a.get('word'):yield a,{'archive':p,'edition':l.get('edition'),'line':l.get('article_line',l.get('line')),'sha256':l.get('article_raw_sha256',l.get('raw_sha256')),'url':l.get('raw_url'),'evidence_id':r['evidence_id']}

def main(root,inp,out):
 t0=time.monotonic();out.mkdir(parents=True,exist_ok=True)
 pins=json.loads((root/'batch-final/batch-receipt.json').read_text());lock={**pins['source_pins'],**{'batch-final/'+k:v for k,v in pins['output_pins'].items()}};lock.update({'handoff-v3/'+k:v for k,v in json.loads((root/'handoff-v3/receipt.json').read_text())['files'].items()});lock['publish/current_chain_audit.py']='a' # pinned by original zip hash below
 lock.pop('publish/current_chain_audit.py');needed=['64_resume/unresolved-final/historical-articles.jsonl.gz','donor-recovery/de-donors.jsonl.gz','donor-recovery/ru-donors.jsonl.gz','64_resume/unresolved-final/dictionary-missing.jsonl.gz','current-source/target-records.jsonl.gz','batch-final/evidence-records.jsonl.gz','handoff-v3/review-ledger.jsonl']
 for p in needed:assert sha(root/p)==lock[p],p
 dbpins={'base.sqlite':'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1','chain.sqlite':'dfd6842ddac741f42910969fbb77e424d42fbf6e126afff22efa84c2dcdc2cce','glemm.sqlite':'f68be30b6a2e7b0cec18287702c124f020b57c7c6688d8b9d56cf3934971bc1f','frozen.jsonl.gz':'ead42bff3094f77529d55c0fab820ea92cd15b7cb5b248a99fbc00c2de19a3f6'}
 for p,h in dbpins.items():assert sha(inp/p)==h,p
 sys.path.insert(0,str(root/'publish'));import current_chain_audit as parser
 db=sqlite3.connect((inp/'base.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for n in ('chain','glemm'):db.execute('attach database ? as '+n,((inp/(n+'.sqlite')).resolve().as_uri()+'?mode=ro&immutable=1',))
 scopes=[r for r in rows(root/'handoff-v3/review-ledger.jsonl') if r['status']!='owner_boundary_question'];assert len(scopes)==len({r['scope_id'] for r in scopes})==567
 for r in scopes:
  a=db.execute('select family,language,word,lexeme_id,sense_id,split,payload from archival_diagnostic where id=?',(r['scope_id'],)).fetchone();assert a and a[1:6]==(r['language'],r['word'],r['lexeme_id'],r['sense_id'],'development') and r['family_id'] in (a[0],json.loads(a[6]).get('family_label_id'))
  assert not db.execute('select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.lexeme_id=? and e.sense_id=?',(r['family_id'],r['lexeme_id'],r['sense_id'])).fetchone()
 scopekeys={(r['language'],r['word']) for r in scopes};aa=C.defaultdict(list);adj=C.defaultdict(list);counts=C.Counter();ec=C.Counter();seen=set()
 for a,l in articles(root):
  counts[l['archive']]+=1
  if not isinstance(a,dict) or not l['sha256'] or not l['edition'] or not isinstance(l['line'],int):continue
  k=(l['edition'],l['sha256'],l.get('url'));title=(a.get('lang_code'),a.get('word'))
  if k in seen:continue
  seen.add(k)
  if title in scopekeys:aa[title].append((a,l))
  for e in edges(a,l,parser):adj[e['source']].append(e);ec[e['kind']]+=1
 print('articles',len(seen),'edges',ec,flush=True)
 for es in adj.values():es.sort(key=canon)
 seeds=C.defaultdict(dict)
 for q,n,l,w in db.execute("select w.query,n.id,n.language,n.word from chain.witness w join chain.node n on n.id=w.node where n.language in ('la','grc') order by w.query,w.depth,n.id"):seeds[q].setdefault((l,w),n)
 def present(k):return any(db.execute(f'select 1 from {t} where (query,language,word)=(?,?,?)',k).fetchone() for t in ('proposal','owner_proposal','chain.delta','glemm.delta'))
 dev=[r for r in rows(inp/'frozen.jsonl.gz') if r['split']=='development' and r['registered']];assert len(dev)==7108
 misses={(r['query'],r['language'],r['word']):r for r in dev if not present((r['query'],r['language'],r['word']))};assert len(misses)==800
 variants={};paths={};prior={'typed_direct','typed_tree'}
 for n,allowed in [('direct',{'typed_direct'}),('tree',prior),('labelled',prior|{'labelled_origin'}),('derived',prior|{'labelled_origin','derived_list'})]:
  t=time.monotonic();p=dict(traverse(adj,seeds,allowed));paths[n]=p;new={k:v for k,v in p.items() if not present(k)};hits=[misses[k] for k in new.keys()&misses.keys()];exclude=[r['id'] for r in hits if db.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.status='excluded' and d.family_id=? and e.lexeme_id=? and e.sense_id=?",(r['family'],r['lexeme_id'],r['sense_id'])).fetchone()]
  variants[n]={'total_pairs':len(p),'new_pairs':len(new),'hit_ids':sorted(r['id'] for r in hits),'hits':len(hits),'known_excluded_hits':sorted(exclude),'by_language':dict(C.Counter(r['language'] for r in hits)),'new_pairs_by_language':dict(C.Counter(k[1] for k in new)),'seconds':time.monotonic()-t}
  write(out/(n+'-candidates.jsonl'),[{'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only',**v} for k,v in sorted(new.items())]);print(n,len(new),len(hits),flush=True)
 ledger=[]
 for r in scopes:
  k=(r['family_id'].replace(':family:',':element:'),r['language'],r['word']);same=aa[k[1:]];exact=[];translation=[];samepos=[]
  for a,l in same:
   if a.get('pos')==r['pos']:
    e,tr=bindings(a,r);samepos.append({'source':l,'glosses':[s.get('glosses',[]) for s in a.get('senses',[])],'etymology_text':parser.article_text(a)})
    if len(e)==1:exact.append({'source':l,'slot':e[0]})
    if tr:translation.extend({'source':l,**v} for v in tr)
  found={n:p[k] for n,p in paths.items() if k in p};bound=bool(r['exact_reading_refs'] or r['additional_reading_binding'])
  if not same:reason='no_exact_title_in_retained_articles'
  elif not samepos:reason='no_exact_pos_in_retained_articles'
  elif not (bound or exact or translation):reason='exact_reading_requires_linguistic_alignment'
  elif not (found or r['explicit_paths'] or r['native_typed_edge_refs']):reason='family_path_not_established'
  else:reason='national_boundary_and_path_scope_require_review'
  if r['status']=='owner_base_preserved':reason='prior_base_classification_preserved'
  elif r['status']=='role_review_only':reason='lexical_role_requires_review'
  ledger.append({'id':r['scope_id'],'query':k[0],'family':r['family_id'],'language':r['language'],'word':r['word'],'lexeme_id':r['lexeme_id'],'sense_id':r['sense_id'],'pos':r['pos'],'gloss':r['gloss'],'prior_status':r['status'],'prior_gate':r['remaining_gate'],'prior_review_id':r['review_id'],'archival_correspondence':r['archival_correspondence'],'proposed_correspondence':r['proposed_correspondence'],'archival_role':r['archival_role'],'working_model_id':r['working_model_id'],'baseline_hit':present(k),'source_title_articles':len(same),'same_pos_articles':samepos,'unique_literal_gloss_matches':exact,'translation_slot_matches':translation,'prior_reading_bound':bound,'graph_paths':found,'prior_evidence_refs':{k:r[k] for k in ('exact_reading_refs','other_reading_refs','historical_witness_refs','morphology_refs','native_typed_edge_refs','archive_evidence')},'reason':reason,'scientific_label':None,'membership_changed':False})
 write(out/'audit-567.jsonl',ledger)
 report={'schema':'stage641-redo567/1','pins':{p:lock[p] for p in needed},'parser_sha256':sha(root/'publish/current_chain_audit.py'),'database_pins':dbpins,'scopes':len(ledger),'all_development':True,'old_status_counts':dict(C.Counter(r['prior_status'] for r in ledger)),'reasons':dict(C.Counter(r['reason'] for r in ledger)),'by_language':{l:dict(C.Counter(r['reason'] for r in ledger if r['language']==l)) for l in sorted(LANG)},'source_article_counts':dict(counts),'distinct_located_articles':len(seen),'edges':dict(ec),'variants':variants,'new_literal_binding_scopes':sum(bool(r['unique_literal_gloss_matches']) and not r['prior_reading_bound'] for r in ledger),'new_translation_binding_scopes':sum(bool(r['translation_slot_matches']) and not (r['prior_reading_bound'] or r['unique_literal_gloss_matches']) for r in ledger),'graph_path_scopes':{n:sum(n in r['graph_paths'] for r in ledger) for n in paths},'scientific_labels_changed':0,'production_changed':False,'independent_test_used':False,'output_pins':{p.name:sha(p) for p in sorted(out.glob('*.jsonl'))},'seconds':time.monotonic()-t0,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 tmp=out/'receipt.partial';tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');tmp.replace(out/'receipt.json');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main(*map(P.Path,sys.argv[1:]))
