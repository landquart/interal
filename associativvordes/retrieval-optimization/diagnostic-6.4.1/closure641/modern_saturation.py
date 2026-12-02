"""Development-only saturation of documented modern routes. Spelling hypotheses only."""
import bz2,collections as C,gzip,hashlib,json,pathlib as P,re,resource,sqlite3,sys,time,unicodedata as U,zipfile
LANG=('de','en','es','fr','it','ru');CODES=dict(zip(LANG,('deu','eng','esp','fra','ita','rus')))
G_PIN='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def rows(p):
 with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:yield from map(json.loads,f)
def write(p,rr):
 t=p.with_suffix(p.suffix+'.partial')
 if p.suffix=='.gz':
  with t.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
   for r in rr:g.write((canon(r)+'\n').encode())
 else:
  with t.open('w',encoding='utf-8') as f:
   for r in rr:f.write(canon(r)+'\n')
 t.replace(p)
def spelling(w):return U.normalize('NFC',w)
def node(l,w):
 if l not in LANG or not isinstance(w,str) or not w or w.strip()!=w or w.startswith(('-','*')) or w.endswith('-') or re.search(r'[\[\]{}<>|#:;]',w):return None
 return l,spelling(w)
def glemm_word(l,w,pos):return spelling(w[0].upper()+w[1:] if l=='de' and pos=='N' else w)
def mentions(lemma,definition):return bool(re.search(r'(?<!\w)'+re.escape(lemma.casefold())+r'(?!\w)',definition.casefold()))
def pattern(w,s,p):
 if not(p.startswith('^') and p.endswith('$') and p.count('(.+)')==1):return False
 a,b=p[1:-1].split('(.+)');return a+s+b==w
def verify_pins(root,pins):
 for name,pin in pins.items():
  if sha(root/name)!=pin:raise ValueError('source-lock mismatch: '+name)
def saturate(adjacency,seeds,allowed):
 seen={k:(None,None) for k in sorted(seeds)};todo=C.deque(seen)
 while todo:
  s=todo.popleft()
  for d,e in adjacency.get(s,()):
   if e['mode'] not in allowed or d in seen:continue
   seen[d]=(s,e);todo.append(d)
 return seen
def witness(seen,seeds,d):
 steps=[];cur=d
 while seen[cur][0] is not None:
  s,e=seen[cur];steps.append({'source_node':s,'target_node':cur,**e});cur=s
 return {'anchor_node':cur,'anchor':seeds[cur],'steps':list(reversed(steps)),'title_join_requires_identity_review':True}
class Union:
 def __init__(self):self.parent={};self.size={}
 def find(self,x):
  if x not in self.parent:self.parent[x]=x;self.size[x]=1;return x
  r=x
  while self.parent[r]!=r:r=self.parent[r]
  while self.parent[x]!=x:y=self.parent[x];self.parent[x]=r;x=y
  return r
 def union(self,a,b):
  x,y=self.find(a),self.find(b)
  if x==y:return
  if self.size[x]<self.size[y]:x,y=y,x
  self.parent[y]=x;self.size[x]+=self.size[y]
def main(root,inp,prev,work,source,out):
 sys.path.insert(0,str(prev));from redo_audit import articles,ORIGIN,MAP
 from finalize_audit import groups,walk
 started=time.monotonic();out.mkdir(parents=True,exist_ok=True)
 old=json.loads((prev/'final/receipt.json').read_text());rr=json.loads((work/'run1/receipt.json').read_text());hr=json.loads((work/'hist1/receipt.json').read_text())
 verify_pins(root,old['pins']);verify_pins(inp,old['database_pins']);verify_pins(prev/'final',old['output_pins']);verify_pins(work/'run1',rr['output_pins']);verify_pins(work/'hist1',hr['output_pins'])
 if sha(source)!=G_PIN or sha(root/'publish/current_chain_audit.py')!=old['parser_sha256'] or sha(work/'run1/receipt.json')!=hr['previous_receipt_sha256']:raise ValueError('locked parent mismatch')
 sys.path.insert(0,str(root/'publish'));import current_chain_audit as parser
 db=sqlite3.connect((inp/'base.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for n in ('chain','glemm'):db.execute('attach database ? as '+n,((inp/(n+'.sqlite')).resolve().as_uri()+'?mode=ro&immutable=1',))
 def present(k):return any(db.execute(f'select 1 from {t} where (query,language,word)=(?,?,?)',k).fetchone() for t in ('proposal','owner_proposal','chain.delta','glemm.delta'))
 dev=[r for r in rows(inp/'frozen.jsonl.gz') if r['split']=='development' and r['registered']];assert len(dev)==7108
 devkeys={(r['query'],r['language'],r['word']):r for r in dev};assert len(devkeys)==7108
 diag=list(rows(work/'hist1/all800-final.jsonl'));misses={(r['query'],r['language'],r['word']):r for r in diag};assert len(diag)==len(misses)==800
 resolved={k for k,r in misses.items() if r['prior_route'] or r['new_route'] or r['historical_replay_new']};excluded={k for k,r in misses.items() if r['owner_excluded']};assert len(resolved)==hr['combined']-6308 and len(excluded)==13 and not(resolved&excluded)
 prior={tuple(r[k] for k in ('query','language','word')) for p in (prev/'final/candidate-routes.jsonl',work/'run1/selected.jsonl',work/'hist1/selected.jsonl') for r in rows(p)}
 queries={q for q,_,_ in devkeys};seeds=C.defaultdict(dict)
 for q,n,l,w in db.execute('select w.query,n.id,n.language,n.word from chain.witness w join chain.node n on n.id=w.node order by w.query,n.id'):
  k=node(l,w)
  if q in queries and k:seeds[q][k]={'kind':'prior_chain_node','id':n,'language':l,'term':w}
 for p in (prev/'final/candidate-routes.jsonl',work/'hist1/selected.jsonl'):
  for r in rows(p):
   q=r['query'];k=node(r['language'],r['word'])
   if q in queries and k:seeds[q].setdefault(k,{'kind':'previous_article_candidate','archive':p.name,'query':q,'language':k[0],'word':k[1],'record_sha256':hashlib.sha256(canon(r).encode()).hexdigest()})
 adj=C.defaultdict(list);counts=C.Counter();seen_sources=set()
 def edge(s,d,e):
  if s and d and s!=d:adj[s].append((d,e));counts[e['mode']]+=1
 for a,loc in articles(root):
  if not isinstance(a,dict) or not loc.get('sha256') or not isinstance(loc.get('line'),int):continue
  d=node(a.get('lang_code'),a.get('word'))
  if not d:continue
  uid=(loc['edition'],loc['sha256'],loc.get('url'))
  if uid in seen_sources:continue
  seen_sources.add(uid);counts['modern_articles']+=1
  common={'source':loc,'article_title':d[1],'article_language':d[0],'pos':a.get('pos'),'glosses':[s.get('glosses',[]) for s in a.get('senses',[])]}
  for i,tpl in enumerate(a.get('etymology_templates',[])):
   for kind,g in groups(tpl,d[0],parser):
    for path in walk(g):
     end=path[-1];s=node(end['language'],end['term']);mode='typed_same_language' if s and s[0]==d[0] else 'typed_cross_language'
     if s:edge(s,d,{'mode':mode,**common,'template_slot':i,'path':path,'template_kind':kind})
  for i,r in enumerate(a.get('derived',[])):
   if isinstance(r,dict):edge(d,node(r.get('lang_code',d[0]),r.get('word')),{'mode':'source_derived',**common,'slot':i,'record':r})
  txt=parser.article_text(a)
  if ORIGIN.search(txt):
   for i,link in enumerate(a.get('etymology_links',[])):
    if not isinstance(link,list) or len(link)!=2 or not all(isinstance(s,str) for s in link):continue
    page,sep,frag=link[1].partition('#');m=re.search(r'\(([^()]*)\)\s*$',frag);dl=MAP.get((m.group(1) if m else frag).casefold().strip()) if sep else None
    edge(node(dl,page),d,{'mode':'labelled_origin',**common,'slot':i,'link':link,'etymology_text':txt})
 print('retained dictionary graph',dict(counts),flush=True)
 component_info={};component_hits={};pair_count=0
 with zipfile.ZipFile(source) as z:
  lock=json.loads(z.read('source-lock.json'));members={a['path']:a for a in lock['artifacts']}
  for l in LANG:
   code=CODES[l];uf=Union()
   for typ in ('pairs','defs'):
    name=f'GLeMM/{code}/{typ}.tsv.bz2';assert hashlib.sha256(z.read(name)).hexdigest()==members[name]['sha256']
    with bz2.BZ2File(z.open(name)) as f:
     for line,raw in enumerate(f,1):
      if line==1:continue
      counts[f'{l}:{typ}:rows']+=1;fs=raw.decode('utf-8').rstrip('\r\n').split('\t')
      if len(fs)!=(7 if typ=='pairs' else 9) or not fs[0] or not fs[2] or not fs[4] or fs[0]==fs[2] or not all(pattern(fs[j],fs[4],fs[k]) for j,k in ((0,5),(2,6))):continue
      a,b=glemm_word(l,fs[0],fs[1]),glemm_word(l,fs[2],fs[3]);counts[f'{l}:{typ}:valid']+=1
      if typ=='pairs':uf.union((a,fs[1]),(b,fs[3]));continue
      if mentions(fs[0],fs[8]):edge((l,a),(l,b),{'mode':'glemm_definition','source':name,'line':line,'raw_sha256':hashlib.sha256(raw).hexdigest(),'fields':fs,'source_pos':fs[1],'target_pos':fs[3],'direction_proven':False})
   qby=C.defaultdict(set);sb=C.defaultdict(list)
   for q,ss in seeds.items():
    for ll,w in ss:
     if ll==l:sb[w].append(q)
   for n in uf.parent:
    for q in sb.get(n[0],()):qby[uf.find(n)].add(q)
   byword=C.defaultdict(set)
   for n in uf.parent:
    qs=qby.get(uf.find(n))
    if qs:byword[n[0]].update(qs)
   n_pairs=sum(map(len,byword.values()));pair_count+=n_pairs
   hit={k for k in misses if k[1]==l and k[0] in byword.get(k[2],())};component_hits[l]=sorted(misses[k]['id'] for k in hit)
   component_info[l]={'nodes':len(uf.parent),'components':len({uf.find(n) for n in uf.parent}),'seeded_components':len(qby),'max_component_nodes':max(uf.size.values(),default=0),'reachable_spelling_pairs':n_pairs,'miss_hits':len(hit),'new_nonexcluded_hits':len(hit-resolved-excluded),'known_excluded_hits':sorted(misses[k]['id'] for k in hit&excluded)}
   print('full GLeMM',l,component_info[l],flush=True);del byword,uf,sb,qby
 for s,ed in adj.items():ed.sort(key=lambda t:(t[0],canon(t[1])))
 write(out/'modern-edges.jsonl.gz',({'source_node':s,'target_node':d,**e} for s in sorted(adj) for d,e in adj[s]))
 write(out/'modern-seeds.jsonl.gz',({'query':q,'node':s,'anchor':a} for q,ss in sorted(seeds.items()) for s,a in sorted(ss.items())))
 modes={'typed_same_language':{'typed_same_language'},'typed_all':{'typed_same_language','typed_cross_language'},'typed_and_definitions':{'typed_same_language','typed_cross_language','glemm_definition'},'typed_definitions_and_lists':{'typed_same_language','typed_cross_language','glemm_definition','source_derived','labelled_origin'}}
 controls=C.defaultdict(set)
 for family,l,w,status,id in db.execute("select family,language,lemma,eligibility,id from catalog_decision where eligibility in ('eligible','excluded')"):
  q=(family or '').replace(':family:',':element:')
  if q in queries:controls[(q,l,w)].add((status,id,'catalog'))
 for id,q,l,w,status in db.execute("select id,query,language,word,eligibility from prior_decision where eligibility in ('eligible','excluded')"):
  if q in queries:controls[(q,l,w)].add((status,id,'prior'))
 for family,l,w,status,id in db.execute("select d.family_id,e.language,e.word,d.status,d.id from owner_decision d join owner_entry e on e.id=d.entry_id where d.status in ('eligible','excluded')"):
  q=family.replace(':family:',':element:')
  if q in queries:controls[(q,l,w)].add((status,id,'owner'))
 metrics={};selected={};selected_mode='typed_and_definitions';baseline_cache={}
 def in_previous(k):
  if k not in baseline_cache:baseline_cache[k]=k in prior or present(k)
  return baseline_cache[k]
 for name,allowed in modes.items():
  start=time.monotonic();new={};raw_count=0
  for q,ss in sorted(seeds.items()):
   reach=saturate(adj,ss,allowed)
   for d,step in sorted(reach.items()):
    if step[0] is None:continue
    k=(q,*d);raw_count+=1
    if not in_previous(k):new[k]=witness(reach,ss,d)
  hits=new.keys()&misses.keys();novel=hits-resolved-excluded;ctrl_hits=new.keys()&controls.keys();negative={k for k in ctrl_hits if any(x[0]=='excluded' for x in controls[k])};positive={k for k in ctrl_hits if any(x[0]=='eligible' for x in controls[k])}
  metrics[name]={'raw_pairs':raw_count,'new_pairs':len(new),'miss_overlap':len(hits),'new_nonexcluded_hits':len(novel),'by_language':dict(C.Counter(k[1] for k in novel)),'new_pairs_by_language':dict(C.Counter(k[1] for k in new)),'known_excluded_miss_hits':sorted(misses[k]['id'] for k in hits&excluded),'new_ids':sorted(misses[k]['id'] for k in novel),'reviewed_negative_spelling_overlaps':len(negative),'reviewed_positive_spelling_overlaps':len(positive),'control_overlaps':[{'key':k,'labels':sorted(controls[k])} for k in sorted(ctrl_hits)],'seconds':time.monotonic()-start}
  write(out/(name+'.jsonl.gz'),({'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','witness':v} for k,v in sorted(new.items())))
  if name==selected_mode:selected=new
  print(name,{k:v for k,v in metrics[name].items() if k not in ('new_ids','control_overlaps')},flush=True)
 novel=(selected.keys()&misses.keys())-resolved-excluded
 final=[{**r,'modern_saturation_candidate':k in selected,'modern_saturation_new':k in novel,'combined_route':k in resolved|novel,'membership_changed':False} for k,r in sorted(misses.items())]
 write(out/'all800-final.jsonl',final);write(out/'selected.jsonl.gz',({'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','witness':v} for k,v in sorted(selected.items())))
 remain=[r for r in final if not r['combined_route']]
 report={'schema':'stage641-modern-saturation/1','previous_receipt_sha256':sha(work/'hist1/receipt.json'),'source_sha256':G_PIN,'source_article_pins':old['pins'],'database_pins':old['database_pins'],'graph_counts':dict(counts),'seed_pairs':sum(map(len,seeds.values())),'source_articles':len(seen_sources),'variants':metrics,'broad_pair_components':component_info,'broad_component_reachable_pairs':pair_count,'broad_component_miss_ids':component_hits,'selected':selected_mode,'selected_pairs':len(selected),'new_nonexcluded_hits':len(novel),'new_by_language':dict(C.Counter(k[1] for k in novel)),'combined':hr['combined']+len(novel),'remaining':len(remain),'remaining_by_reason':dict(C.Counter(r['source_search_reason'] for r in remain)),'remaining_by_disposition':dict(C.Counter(r['archival_disposition'] for r in remain)),'control_count':len(controls),'scientific_false_positive_rate':None,'new_memberships':0,'independent_test_used':False,'production_changed':False,'seconds':time.monotonic()-started,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'output_pins':{p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='receipt.json'}}
 (out/'receipt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print({k:v for k,v in report.items() if k not in ('source_article_pins','database_pins','variants','broad_pair_components','broad_component_miss_ids','output_pins')},flush=True)
if __name__=='__main__':main(*map(P.Path,sys.argv[1:]))
