"""Candidate-only exact typed bridges on pinned retained dictionary records.
Target capture is development-derived: gains are diagnostic, not general recall.
"""
import argparse, collections as C, gzip, hashlib, json, pathlib as P, re, sqlite3, time, unicodedata as U, resource
PINS={'base.sqlite':'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1','chain.sqlite':'dfd6842ddac741f42910969fbb77e424d42fbf6e126afff22efa84c2dcdc2cce','glemm.sqlite':'f68be30b6a2e7b0cec18287702c124f020b57c7c6688d8b9d56cf3934971bc1f','frozen.jsonl.gz':'ead42bff3094f77529d55c0fab820ea92cd15b7cb5b248a99fbc00c2de19a3f6','target-records.jsonl.gz':'6e18dcf8ddb573dd2e96ce68f63a4b08bb09300958fec990759a1c8cb7d58ea1'}
PINS['worklist.jsonl']='37c4712a9854e097321bb824427fca6550fe28c60aad91abd31c4ee2fcd5413a'
LANG={'en','de','es','fr','it','ru'}; HIST={'la','grc'}
REL={'bor','bor+','lbor','inh','inh+','der','der+'}
TITLE=re.compile(r'[^][{}<>|#:;\x00-\x1f]+')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):
 with gzip.open(p,'rt',encoding='utf-8') as f: yield from map(json.loads,f)
def key(l,w):
 w=U.normalize('NFC',w)
 if l in HIST:
  w=''.join(c for c in U.normalize('NFD',w.casefold()) if not U.combining(c))
  if l=='la':w=w.replace('j','i').replace('v','u')
 return l,w
def edges(records):
 for r in records:
  if r['status']!='captured':continue
  l,w=r['language'],r['word']
  for a in r['articles']:
   art=a['article']
   if (art['lang_code'],art['word'])!=(l,w):raise ValueError('capture identity drift')
   for slot,t in enumerate(art.get('etymology_templates',[])):
    n=t.get('name');args=t.get('args',{})
    if args.get('1')!=l:continue
    if n in REL: rel,donor,word=n,args.get('2'),args.get('3')
    elif n=='ety' and args.get('2','').startswith(':') and args['2'][1:] in REL and not args.get('4'):
     rel='ety:'+args['2'][1:]; donor,_,word=args.get('3','').partition(':')
    elif n in ('suffix','prefix','back-form'):
     i=3 if n=='prefix' else 2;rel=n;donor=args.get(f'lang{i-1}',l);word=args.get(str(i))
    else:continue
    if donor not in LANG|HIST or not word or not TITLE.fullmatch(word) or word!=word.strip() or word.startswith(('-','*')) or word.endswith('-'):continue
    s,d=key(donor,word),key(l,w)
    if s==d:continue
    yield {'source':s,'target':d,'relation':rel,'slot':slot,'edition':r['edition'],'url':r['raw_url'],'line':a['line'],'sha256':a['raw_sha256'],'pos':art['pos'],'display_source':word,'sense_slots':[{'slot':i,'glosses':sense.get('glosses',[])} for i,sense in enumerate(art.get('senses',[]))]}
def traverse(anchors, graph, mode):
 # A visited node is only a reachability optimization; all terminal article witnesses are retained.
 # No scope authority is inferred from paths through title-only nodes.
 out=C.defaultdict(list)
 for q,starts in sorted(anchors.items()):
  for edition,adj in sorted(graph.items()):
   seen={node:(anchor,()) for node,anchor in sorted(starts.items())}; pending=C.deque(seen)
   while pending:
    src=pending.popleft();anchor,trail=seen[src]
    for e in adj.get(src,()):
     dst=e['target'];cross=e['source'][0] in LANG and e['source'][0]!=dst[0]
     if mode=='historical_same_language' and cross:continue
     if mode=='one_edge_cross_language' and (not cross or trail):continue
     witness={'anchor_node':anchor,'edges':[*trail,e]}
     out[(q,*dst)].append(witness)
     if mode!='one_edge_cross_language' and dst not in seen:
      seen[dst]=(anchor,(*trail,e));pending.append(dst)
 return dict(out)
def reading_matches(witness, scope):
 terminal=witness['edges'][-1]
 def norm(text):return ' '.join(U.normalize('NFC',text).casefold().split())
 if terminal['pos']!=scope['pos']:return []
 return [s['slot'] for s in terminal['sense_slots'] if any(norm(g)==norm(scope['gloss']) for g in s['glosses'])]
def main(inputs,out):
 start=time.monotonic()
 for n,pin in PINS.items():
  if sha(inputs/n)!=pin:raise ValueError('source pin mismatch: '+n)
 db=sqlite3.connect((inputs/'base.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for name in ('chain','glemm'):db.execute(f'attach database ? as {name}',((inputs/(name+'.sqlite')).resolve().as_uri()+'?mode=ro&immutable=1',))
 def present(k):return any(db.execute(f'select 1 from {t} where (query,language,word)=(?,?,?)',k).fetchone() for t in ('proposal','owner_proposal','chain.delta','glemm.delta'))
 graph=C.defaultdict(lambda:C.defaultdict(list));ec=C.Counter()
 for e in edges(rows(inputs/'target-records.jsonl.gz')):graph[e['edition']][e['source']].append(e);ec[e['relation']]+=1
 # Anchors come from pinned source graph, never from target-record scopes or gold.
 anchors=C.defaultdict(dict);hist=C.defaultdict(dict)
 for q,node,l,w in db.execute('select w.query,n.id,n.language,n.word from chain.witness w join chain.node n on n.id=w.node order by w.query,w.depth,n.id'):
  anchors[q].setdefault((l,w),node)
  if l in HIST:hist[q].setdefault((l,w),node)
 variants={};results={}
 for mode,a in [('historical_same_language',hist),('one_edge_cross_language',anchors),('all_typed_bridges',anchors)]:
  t=time.monotonic();result={k:v for k,v in traverse(a,graph,mode).items() if not present(k)};results[mode]=result
  variants[mode]={'pairs_beyond_four_layers':len(result),'witnesses':sum(map(len,result.values())),'seconds':time.monotonic()-t}
 # Evaluation occurs only after candidates are frozen; use development rows exclusively.
 frozen=[r for r in rows(inputs/'frozen.jsonl.gz') if r['split']=='development'];registered=[r for r in frozen if r['registered']]
 misses=[r for r in registered if not present((r['query'],r['language'],r['word']))]
 if (len(registered),len(misses))!=(7108,800):raise ValueError('development projection drift')
 with (inputs/'worklist.jsonl').open(encoding='utf-8') as f: scopes={r['id']:r for r in map(json.loads,f)}
 for mode,result in results.items():
  hits=[r for r in misses if (r['query'],r['language'],r['word']) in result]
  variants[mode].update(hits=len(hits),hit_ids=[r['id'] for r in hits],by_language=dict(C.Counter(r['language'] for r in hits)),pair_languages=dict(C.Counter(k[1] for k in result)),known_excluded_hits=[r['id'] for r in hits if db.execute('select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.status=\'excluded\' and d.family_id=? and e.lexeme_id=? and e.sense_id=?',(r['family'],r['lexeme_id'],r['sense_id'])).fetchone()])
  improved=[]; first_count=all_count=0
  for r in hits:
   scope=scopes.get(r['id'])
   if scope is None:continue
   witnesses=result[(r['query'],r['language'],r['word'])]
   first=reading_matches(witnesses[0],scope); matching=[(w['edges'][-1],reading_matches(w,scope)) for w in witnesses if reading_matches(w,scope)]
   first_count+=bool(first);all_count+=bool(matching)
   if matching and not first:improved.append({'id':r['id'],'word':r['word'],'matches':[{'article':a,'slots':slots} for a,slots in matching]})
  variants[mode]['reading_audit']={'first_exact':first_count,'all_exact':all_count,'additional_exact':improved,'multi_witness_pairs':sum(len(v)>1 for v in result.values())}
 out.mkdir(parents=True,exist_ok=True)
 for mode,result in results.items():
  p=out/(mode+'.jsonl.gz');tmp=p.with_suffix('.partial')
  with tmp.open('wb') as raw,gzip.GzipFile(fileobj=raw,mode='wb',mtime=0,filename='') as f:
   for k,v in sorted(result.items()):f.write((json.dumps({'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','witnesses':v},ensure_ascii=False,sort_keys=True)+'\n').encode())
  tmp.replace(p);variants[mode]['sha256']=sha(p)
 receipt={'source_pins':PINS,'scope':'development-derived target-record cache, diagnostic only','edge_counts':dict(ec),'baseline':len(registered)-len(misses),'denominator':len(registered),'variants':variants,'independent_test_used':False,'production_changed':False,'new_memberships':0,'seconds':time.monotonic()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 p=out/'bridge-receipt.json';tmp=p.with_suffix('.partial');tmp.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');tmp.replace(p);print(json.dumps(receipt,ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',type=P.Path,required=True);p.add_argument('--output',type=P.Path,required=True);a=p.parse_args();main(a.inputs,a.output)
