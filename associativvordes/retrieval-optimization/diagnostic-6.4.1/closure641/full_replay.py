"""Full locked GLeMM replay plus labelled article-origin retrieval, candidate-only."""
import bz2,collections as C,hashlib,json,pathlib as P,re,resource,sqlite3,sys,time,unicodedata as U,zipfile
PIN='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
CODE={'de':'deu','en':'eng','es':'esp','fr':'fra','it':'ita','ru':'rus'}
LATIN={'la-med','la-vul','la-lat','la-cla','la-ecc','la-old','la-ren','la-new'}
def norm(w):return U.normalize('NFC',w).casefold()
def term_occurs(w,g):return bool(re.search(r'(?<!\w)'+re.escape(norm(w))+r'(?!\w)',norm(g)))
def matches_pattern(w,s,p):
 if not(p.startswith('^') and p.endswith('$') and p.count('(.+)')==1):return False
 a,b=p[1:-1].split('(.+)');return a+s+b==w
def main(root,inp,prev,source,out):
 sys.path.insert(0,str(prev));from redo_audit import sha,rows,canon,write,key,articles,ORIGIN,MAP
 from finalize_audit import groups,walk
 t=time.monotonic();out.mkdir(parents=True,exist_ok=True)
 old=json.loads((prev/'final/receipt.json').read_text());sr=json.loads((prev/'scope_review/receipt.json').read_text())
 for n,h in old['database_pins'].items():assert sha(inp/n)==h,n
 for n,h in old['pins'].items():assert sha(root/n)==h,n
 for n,h in sr['output_pins'].items():assert sha(prev/'scope_review'/n)==h,n
 for n,h in old['output_pins'].items():assert sha(prev/'final'/n)==h,n
 assert sha(source)==PIN
 sys.path.insert(0,str(root/'publish'));import current_chain_audit as parser
 assert sha(root/'publish/current_chain_audit.py')==old['parser_sha256']
 db=sqlite3.connect((inp/'base.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for n in ('chain','glemm'):db.execute('attach database ? as '+n,((inp/(n+'.sqlite')).resolve().as_uri()+'?mode=ro&immutable=1',))
 def present(k):return any(db.execute(f'select 1 from {t} where (query,language,word)=(?,?,?)',k).fetchone() for t in ('proposal','owner_proposal','chain.delta','glemm.delta'))
 prior={tuple(r[k] for k in ('query','language','word')) for r in rows(prev/'final/candidate-routes.jsonl')}
 diag=list(rows(prev/'scope_review/diagnostic-800.jsonl'));assert len(diag)==800
 misses={(r['query'],r['language'],r['word']):r for r in diag};assert len(misses)==800
 resolved={k for k,r in misses.items() if r['prior_route'] or r['new_nonexcluded_route']};excluded={k for k,r in misses.items() if r['owner_excluded']};assert (len(resolved),len(excluded))==(198,13)
 hist=C.defaultdict(list);modern=C.defaultdict(list)
 for q,n,l,w in db.execute('select w.query,n.id,n.language,n.word from chain.witness w join chain.node n on n.id=w.node order by w.query,n.id'):
  if l in ('la','grc'):hist[key(l,w)].append((q,{'chain_node':n,'language':l,'term':w}))
  elif l in CODE:modern[(l,norm(w))].append((q,{'chain_node':n,'language':l,'term':w}))
 for family,a in parser.get_anchors(root/'64_resume/unresolved-final/historical-articles.jsonl.gz').items():
  for alias in a['aliases'].values():
   k=key(a['language'],alias['form'])
   if k:hist[k].append(('et11:element:'+family,{'historical_head':a['headword'],'source':{x:a['source'][x] for x in ('edition','line','raw_sha256')},'form':alias,'homonym_guard':a['homonym_guard']}))
 for r in rows(prev/'final/candidate-routes.jsonl'):
  modern[(r['language'],norm(r['word']))].append((r['query'],{'prior_article_route':r['witnesses'],'term':r['word'],'language':r['language']}))
 variants={n:{} for n in ('historical_variety','labelled_historical_origin','labelled_modern_origin','glemm_pairs','glemm_explicit_definition')};counts=C.Counter();seen=set();article_counts=C.Counter()
 def add(mode,k,w):variants[mode].setdefault(k,w)
 for a,loc in articles(root):
  if not isinstance(a,dict) or a.get('lang_code') not in CODE or not loc.get('sha256') or not isinstance(loc.get('line'),int):continue
  lid=loc['edition'],loc['sha256'],loc.get('url')
  if lid in seen:continue
  seen.add(lid);l,w=a['lang_code'],a['word'];article_counts[l]+=1
  for i,tpl in enumerate(a.get('etymology_templates',[])):
   for kind,g in groups(tpl,l,parser):
    for path in walk(g):
     end=path[-1]
     if end['language'] not in LATIN:continue
     for q,anchor in hist.get(key('la',end['term']),[]):add('historical_variety',(q,l,w),{'source':loc,'pos':a.get('pos'),'anchor':anchor,'path':path,'template_slot':i,'variety_identity_hypothesis':True})
  txt=parser.article_text(a)
  if not ORIGIN.search(txt):continue
  for i,link in enumerate(a.get('etymology_links',[])):
   if not isinstance(link,list) or len(link)!=2 or not all(isinstance(s,str) for s in link):continue
   page,sep,frag=link[1].partition('#');m=re.search(r'\(([^()]*)\)\s*$',frag);dl=MAP.get((m.group(1) if m else frag).casefold().strip()) if sep else None
   if dl in ('la','grc'):bucket=hist.get(key(dl,page),[]);mode='labelled_historical_origin'
   elif dl in CODE:bucket=modern.get((dl,norm(page)),[]);mode='labelled_modern_origin'
   else:continue
   for q,anchor in bucket:add(mode,(q,l,w),{'source':loc,'pos':a.get('pos'),'anchor':anchor,'link_slot':i,'link':link,'etymology_text':txt,'direction_and_reading_require_review':True})
 print('articles',len(seen),'article variant counts',{n:len(v) for n,v in variants.items()},flush=True)
 with zipfile.ZipFile(source) as z:
  lock=json.loads(z.read('source-lock.json'));counts['locked_members']=len(z.namelist())
  for l,code in CODE.items():
   for typ in ('pairs','defs'):
    name=f'GLeMM/{code}/{typ}.tsv.bz2'
    with bz2.BZ2File(z.open(name)) as f:
     for line,raw in enumerate(f,1):
      if line==1:continue
      counts[f'{l}:{typ}:rows']+=1
      fs=raw.decode('utf-8').rstrip('\r\n').split('\t')
      if len(fs)!=(7 if typ=='pairs' else 9) or not fs[4] or fs[0]==fs[2] or not all(matches_pattern(fs[j],fs[4],fs[p]) for j,p in ((0,5),(2,6))):continue
      counts[f'{l}:{typ}:valid']+=1
      for j,k in ((0,2),(2,0)):
       if typ=='defs' and (j!=0 or not term_occurs(fs[0],fs[8])):continue
       for q,anchor in modern.get((l,norm(fs[j])),[]):
        mode='glemm_pairs' if typ=='pairs' else 'glemm_explicit_definition';word=fs[k]
        for target in ([word,word[0].upper()+word[1:]] if l=='de' and fs[k+1]=='N' and word[0].islower() else [word]):
         ck=(q,l,target)
         if ck not in variants[mode]:add(mode,ck,{'source':name,'line':line,'raw_sha256':hashlib.sha256(raw).hexdigest(),'fields':fs,'anchor':anchor,'anchor_column':j,'case_variant':target!=word,'direction_proven':False})
    print(l,typ,counts[f'{l}:{typ}:rows'],len(variants['glemm_pairs']),len(variants['glemm_explicit_definition']),flush=True)
 metrics={};new={}
 for mode,d in variants.items():
  n={k:v for k,v in sorted(d.items()) if k not in prior and not present(k)};new[mode]=n;hits=set(n)&set(misses);novel=hits-resolved-excluded
  metrics[mode]={'raw_pairs':len(d),'new_pairs':len(n),'miss_overlap':len(hits),'new_nonexcluded_hits':len(novel),'known_excluded_hits':sorted(misses[k]['id'] for k in hits&excluded),'new_ids':sorted(misses[k]['id'] for k in novel),'by_language':dict(C.Counter(k[1] for k in novel)),'new_pairs_by_language':dict(C.Counter(k[1] for k in n))}
  write(out/(mode+'.jsonl'),[{'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','witness':v} for k,v in n.items()]);print(mode,metrics[mode],flush=True)
 selected=('historical_variety','labelled_historical_origin','glemm_explicit_definition');union=C.defaultdict(list)
 for mode in selected:
  for k,v in new[mode].items():union[k].append({'mode':mode,**v})
 write(out/'selected.jsonl',[{'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','witnesses':v} for k,v in sorted(union.items())]);hits=set(union)&set(misses);novel=hits-resolved-excluded
 remaining=[]
 for k,r in sorted(misses.items()):remaining.append({'id':r['id'],'query':k[0],'language':k[1],'word':k[2],'lexeme_id':r['lexeme_id'],'sense_id':r['sense_id'],'archival_disposition':r['archival_disposition'],'source_search_reason':r['source_search_reason'],'prior_route':k in resolved,'new_route':k in novel,'candidate_route':k in union,'owner_excluded':k in excluded,'selected_modes':[v['mode'] for v in union.get(k,[])],'other_modes':[m for m in variants if k in new[m] and m not in selected],'membership_changed':False})
 write(out/'all800-final.jsonl',remaining)
 receipt={'schema':'stage641-full-retained-replay/1','source_sha256':PIN,'source_member_lock':lock,'prior_receipt_sha256':sha(prev/'final/receipt.json'),'diagnostic_sha256':sha(prev/'scope_review/diagnostic-800.jsonl'),'full_glemm_scan':True,'full_wiktextract_scan':False,'articles':len(seen),'articles_by_language':dict(article_counts),'row_counts':dict(counts),'variants':metrics,'selected_modes':selected,'selected_pairs':len(union),'new_nonexcluded_hits':len(novel),'new_ids':sorted(misses[k]['id'] for k in novel),'new_by_language':dict(C.Counter(k[1] for k in novel)),'known_excluded_hits':sorted(misses[k]['id'] for k in hits&excluded),'combined':6506+len(novel),'remaining':602-len(novel),'remaining_by_reason':dict(C.Counter(r['source_search_reason'] for k,r in misses.items() if k not in resolved|novel)),'new_memberships':0,'scientific_false_positive_rate':None,'independent_test_used':False,'production_changed':False,'seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'output_pins':{p.name:sha(p) for p in sorted(out.glob('*.jsonl'))}}
 (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items() if k not in ('source_member_lock','variants','new_ids')},ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main(*map(P.Path,sys.argv[1:]))
