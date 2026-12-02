"""Historical lexical head + source-tagged full forms + explicit historical relations.
No arbitrary root substring or cross-language form transfer; all spelling routes candidate-only.
"""
import collections as C,hashlib,json,pathlib as P,re,resource,sqlite3,sys,time,unicodedata as U
H={'la','grc'};L={'de','en','es','fr','it','ru'}
LATIN={'la-med','la-vul','la-lat','la-cla','la-ecc','la-old','la-ren','la-new'}
LANG_MARK={'la':r'(?:лат\.|латинск(?:ого|ому|ий|ое|ая)?|lateinisch(?:e[rmns]?)?|lat\.)','grc':r'(?:др\.-греч\.|древнегреч\.|греч\.|altgriechisch(?:e[rmns]?)?|griechisch(?:e[rmns]?)?)'}
def source_form(f,pos):
 tags=set(f.get('tags',[]));w=f.get('form')
 if not isinstance(w,str) or not w or w.strip()!=w or ',' in w:return False
 return ((pos=='verb' and ('infinitive' in tags or 'participle' in tags or any(t.startswith('supine') for t in tags))) or (pos in ('noun','adj') and 'singular' in tags and bool(tags&{'nominative','genitive','accusative','ablative'})))
def marker_match(l,term,text):
 if l not in LANG_MARK:return False
 # Explicit adjacent language marker and whole named source form, not a bare substring.
 s=''.join(c for c in U.normalize('NFD',text.casefold()) if not U.combining(c));t=''.join(c for c in U.normalize('NFD',term.casefold()) if not U.combining(c));return bool(re.search(r'(?<!\w)'+LANG_MARK[l]+r'\s*[«„“‘\"\(]?'+re.escape(t)+r'(?!\w)',s,re.I))
def main(root,inp,prev,run,out):
 sys.path.insert(0,str(prev));from redo_audit import sha,rows,canon,write,key,articles,ORIGIN,MAP
 from finalize_audit import groups,walk
 t=time.monotonic();out.mkdir(parents=True,exist_ok=True)
 old=json.loads((prev/'final/receipt.json').read_text());rr=json.loads((run/'receipt.json').read_text())
 for n,h in old['database_pins'].items():assert sha(inp/n)==h,n
 for n,h in old['pins'].items():assert sha(root/n)==h,n
 for n,h in rr['output_pins'].items():assert sha(run/n)==h,n
 sys.path.insert(0,str(root/'publish'));import current_chain_audit as parser
 assert sha(root/'publish/current_chain_audit.py')==old['parser_sha256']
 db=sqlite3.connect((inp/'base.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for n in ('chain','glemm'):db.execute('attach database ? as '+n,((inp/(n+'.sqlite')).resolve().as_uri()+'?mode=ro&immutable=1',))
 def present(k):return any(db.execute(f'select 1 from {t} where (query,language,word)=(?,?,?)',k).fetchone() for t in ('proposal','owner_proposal','chain.delta','glemm.delta'))
 prior={tuple(r[k] for k in ('query','language','word')) for p in (prev/'final/candidate-routes.jsonl',run/'selected.jsonl') for r in rows(p)}
 diag=list(rows(run/'all800-final.jsonl'));misses={(r['query'],r['language'],r['word']):r for r in diag};resolved={k for k,r in misses.items() if r['prior_route'] or r['new_route']};excluded={k for k,r in misses.items() if r['owner_excluded']};assert len(diag)==800 and len(resolved)==rr['combined']-6308
 def hk(l,w):return key('la' if l in LATIN else l,w) if l in H|LATIN else None
 base=C.defaultdict(dict);rootforms=C.defaultdict(dict);roots=parser.get_anchors(root/'64_resume/unresolved-final/historical-articles.jsonl.gz')
 for q,n,l,w in db.execute("select w.query,n.id,n.language,n.word from chain.witness w join chain.node n on n.id=w.node where n.language in ('la','grc') order by w.query,n.id"):
  if hk(l,w):base[q].setdefault(hk(l,w),{'kind':'previous_historical_node','id':n,'language':l,'term':w})
 for family,a in roots.items():
  q='et11:element:'+family;source={x:a['source'][x] for x in ('edition','line','raw_sha256')};article=a['source']['article'];e={'kind':'exact_historical_head','source':source,'language':a['language'],'term':a['headword'],'pos':a['pos'],'homonym_guard':a['homonym_guard']}
  for alias in a['aliases'].values():
   k=hk(a['language'],alias['form'])
   if k:base[q][k]={**e,'alias':alias}
  for f in article.get('forms',[]):
   if source_form(f,a['pos']) and hk(a['language'],f['form']):rootforms[q][hk(a['language'],f['form'])]={**e,'kind':'source_tagged_full_form','form':f}
 # Source entries and relation edges; use normalized historical titles for discovery only.
 edges=C.defaultdict(list);terminal=C.defaultdict(list);modern=[];source_seen=set();historical_readings=C.defaultdict(set);counts=C.Counter()
 def emit(src,tar,mode,ev):
  if not src or not tar or src==tar:return
  if tar[0] in H:edges[src].append((tar,mode,ev))
  elif tar[0] in L:terminal[src].append((tar,mode,ev))
 def links(a,l,txt):
  for i,link in enumerate(a.get('etymology_links',[])):
   if not isinstance(link,list) or len(link)!=2 or not all(isinstance(s,str) for s in link):continue
   page,sep,frag=link[1].partition('#');m=re.search(r'\(([^()]*)\)\s*$',frag);dl=MAP.get((m.group(1) if m else frag).casefold().strip()) if sep else None
   if dl in H:yield hk(dl,page),'explicit_language_fragment',i,link;continue
   for dl in sorted(H):
    if marker_match(dl,link[0],txt) or marker_match(dl,page,txt):yield hk(dl,page),'adjacent_language_marker',i,link
 for a,loc in articles(root):
  if not isinstance(a,dict) or not loc.get('sha256') or not isinstance(loc.get('line'),int):continue
  uid=loc['edition'],loc['sha256'],loc.get('url')
  if uid in source_seen:continue
  source_seen.add(uid);l,w=a.get('lang_code'),a.get('word');dst=hk(l,w) if l in H|LATIN else (l,w) if l in L else None
  if not dst:continue
  counts[l]+=1;pos=a.get('pos');txt=parser.article_text(a);gloss=[s.get('glosses',[]) for s in a.get('senses',[])];basic={'source':loc,'article_title':w,'article_language':l,'pos':pos,'glosses':gloss}
  if l in H|LATIN:
   historical_readings[dst].add((pos,loc['edition'],loc['sha256']))
   for field in ('derived','descendants'):
    for i,rec in enumerate(a.get(field,[])):
     if not isinstance(rec,dict):continue
     tl=rec.get('lang_code',l if field=='derived' else None);tw=rec.get('word');tar=hk(tl,tw) if tl in H|LATIN else (tl,tw) if tl in L and isinstance(tw,str) and tw else None
     emit(dst,tar,'source_'+field,{**basic,'slot':i,'record':rec})
  if ORIGIN.search(txt):
   for src,kind,i,link in links(a,l,txt):emit(src,dst,kind,{**basic,'slot':i,'link':link,'etymology_text':txt})
  for i,tpl in enumerate(a.get('etymology_templates',[])):
   for kind,g in groups(tpl,l,parser):
    for path in walk(g):
     end=path[-1];src=hk(end['language'],end['term']);emit(src,dst,'typed_article_path',{**basic,'template_slot':i,'path':path})
 # A source-listed historical derived/descendant item is only a candidate, even when anchored.
 # No direction is inferred from shared form. Full paths include source articles and alternative ambiguity.
 for d in (edges,terminal):
  for k,v in d.items():d[k]=sorted(v,key=canon)
 outgraph=[{'source_key':k,'edges':[{'target_key':x,'mode':m,'witness':w} for x,m,w in v]} for k,v in sorted(edges.items())];write(out/'historical-graph.jsonl',outgraph)
 modes={name:{} for name in ('full_forms','historical_derived','historical_plus_descendants','all_historical_links')}
 for mode in modes:
  for q in sorted(base.keys()|rootforms.keys()):
   seed={**base[q],**rootforms[q]};seen={k:(None,v) for k,v in seed.items()};todo=C.deque(sorted(seen));allowed={'typed_article_path','explicit_language_fragment'} if mode=='historical_derived' else {'typed_article_path','explicit_language_fragment','source_derived'} if mode=='historical_plus_descendants' else {'typed_article_path','explicit_language_fragment','source_derived','source_descendants','adjacent_language_marker'} if mode=='all_historical_links' else set()
   while todo:
    k=todo.popleft()
    for tar,m,ev in edges.get(k,[]):
     if m not in allowed or tar in seen:continue
     # Preserve ambiguity instead of interpreting shared titles as one proven lexical head.
     seen[tar]=(k,{'mode':m,'witness':ev,'historical_title_readings':len(historical_readings.get(k,()))});todo.append(tar)
   for k in sorted(seen):
    for tar,m,ev in terminal.get(k,[]):
     if m.startswith('source_') and mode not in ('historical_plus_descendants','all_historical_links'):continue
     if m=='adjacent_language_marker' and mode!='all_historical_links':continue
     ck=(q,*tar)
     if ck in modes[mode]:continue
     path=[];cur=k
     while seen[cur][0] is not None:cur,step=seen[cur];path.append(step)
     modes[mode][ck]={'anchor':seen[cur][1],'historical_path':list(reversed(path)),'terminal_mode':m,'terminal':ev,'source_historical_key':k,'historical_title_readings':len(historical_readings.get(k,())),'identity_review_required':True}
 metrics={};new={}
 for mode,d in modes.items():
  n={k:v for k,v in sorted(d.items()) if k not in prior and not present(k)};new[mode]=n;hits=set(n)&set(misses);novel=hits-resolved-excluded
  metrics[mode]={'raw_pairs':len(d),'new_pairs':len(n),'miss_overlap':len(hits),'new_nonexcluded_hits':len(novel),'known_excluded_hits':sorted(misses[k]['id'] for k in hits&excluded),'new_ids':sorted(misses[k]['id'] for k in novel),'by_language':dict(C.Counter(k[1] for k in novel)),'new_pairs_by_language':dict(C.Counter(k[1] for k in n))}
  write(out/(mode+'.jsonl'),[{'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','witness':v} for k,v in n.items()]);print(mode,metrics[mode],flush=True)
 # Keep all variant results; select full source-tagged forms and explicit historical typed paths,
 # leaving broad source-derived and prose paths as a separate review queue.
 sel='historical_derived';hits=set(new[sel])&set(misses);novel=hits-resolved-excluded
 write(out/'selected.jsonl',[{'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','witness':v} for k,v in new[sel].items()]);write(out/'all800-final.jsonl',[{**r,'historical_replay_new':k in novel,'historical_replay_candidate':k in new[sel],'historical_replay_modes':[m for m,n in new.items() if k in n]} for k,r in sorted(misses.items())])
 receipt={'schema':'stage641-historical-replay/1','previous_receipt_sha256':sha(run/'receipt.json'),'source_articles':len(source_seen),'articles_by_language':dict(counts),'historical_edges':sum(map(len,edges.values())),'terminal_edges':sum(map(len,terminal.values())),'root_heads':len(roots),'root_form_aliases':sum(map(len,rootforms.values())),'variants':metrics,'selected':sel,'selected_pairs':len(new[sel]),'new_nonexcluded_hits':len(novel),'new_ids':sorted(misses[k]['id'] for k in novel),'new_by_language':dict(C.Counter(k[1] for k in novel)),'known_excluded_hits':sorted(misses[k]['id'] for k in hits&excluded),'combined':rr['combined']+len(novel),'remaining':rr['remaining']-len(novel),'new_memberships':0,'scientific_false_positive_rate':None,'independent_test_used':False,'production_changed':False,'seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'output_pins':{p.name:sha(p) for p in sorted(out.glob('*.jsonl'))}}
 (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');print({k:v for k,v in receipt.items() if k not in ('variants','new_ids','output_pins')},flush=True)
if __name__=='__main__':main(*map(P.Path,sys.argv[1:]))
