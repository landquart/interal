"""EtymDB named-origin screening of R18 semantic/morphological candidates.
No automatic root, primary, chain, family membership or association acceptance.
Only named non-proto single-base trajectories are search leads, not proof for a homonym.
"""
import collections,functools,hashlib,json,pathlib,sys,time,unicodedata
from r18_public_native_screen import LANG,PINS,sha
HERE=pathlib.Path(__file__).parent
ET={'etymdb_values.csv':'cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54','etymdb_links_info.csv':'d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10','etymdb_links_index.csv':'eb8276477487a4134911aa65fff1742544d14659db84d5c0e664098d3f442f3d'}
MAX_DEPTH=4 # retrieval budget only, not a methodological admission threshold; longer/no paths never rejected as roots.
def norm(l,w):
 w=unicodedata.normalize('NFC',w.strip())
 if l=='la':w=unicodedata.normalize('NFC',''.join(c for c in unicodedata.normalize('NFD',w) if c not in '\u0304\u0306'))
 if l=='ru':w=w.replace('\u0301','')
 return w.casefold()
def whole(l,w):return bool(l and w and l.find('-pro')<0 and not w.startswith(('*','-')) and not w.endswith('-') and '<' not in w and ' ' not in w)
def main(out):
 start=time.monotonic();
 for n,p in ET.items():assert sha(HERE/n)==p,n
 assert sha(HERE/'r18-public-screen.json')=='f73d54e20f77ca26eeb1cc5e2c51ae0ac8e82f77e3b5a966208f93b200e786e3'
 prev=json.loads((HERE/'r18-public-screen.json').read_bytes());direct_words=json.loads((HERE/'r18-target-lexemes-private.json').read_bytes());morph={};needed=set()
 for l,lang in LANG.items():
  p=HERE/(lang+'.derivational.v1.tsv');assert sha(p)==PINS[p.name];morph[l]=[x.split('\t') for x in p.read_text().splitlines()]
 for group,field in [(prev['ordinary'],'language_rows'),(prev['hybrid_broad'],'derivative_language_rows')]:
  for r in group:
   for l,ns in r[field].items():
    for i in ns:
     p,w,*_=morph[l][i-1];needed|={(l,norm(l,p)),(l,norm(l,w))}
 for sy,mp in direct_words.items():
  for l,words in mp.items():needed.update((l,norm(l,w)) for w in words)
 terms={};index=collections.defaultdict(list);counts=collections.Counter()
 for line in (HERE/'etymdb_values.csv').open(encoding='utf-8'):
  a=line.rstrip('\n').split('\t',4)
  if len(a)<4:continue
  i,l,ety,w=a[:4];
  try:i=int(i)
  except ValueError:continue
  terms[i]=(l,w);k=(l,norm(l,w));
  if k in needed:index[k].append(i)
 multi={}
 for line in (HERE/'etymdb_links_index.csv').open(encoding='utf-8'):
  a=line.split('\t');k=int(a[0]);v=[]
  for raw in a[1:]:
   try:x=int(raw)
   except ValueError:continue
   if x in terms and whole(*terms[x]):v.append(x)
  if len(set(v))==1:multi[k]=v[0]
 edges=collections.defaultdict(list)
 for i,line in enumerate((HERE/'etymdb_links_info.csv').open(encoding='utf-8'),1):
  t,c,p=line.strip().split('\t');c,p=int(c),int(p)
  if t not in ('bor','inh','der','der(p)','der(s)','cmpd+bor'):continue # cog is not a directed origin
  if p<0:p=multi.get(p,0)
  if p in terms and c in terms and whole(*terms[p]) and p!=c:edges[c].append((p,i))
 @functools.lru_cache(None)
 def ancestors(l,w):
  seen={};front=[(i,[]) for i in index.get((l,norm(l,w)),[]) if whole(*terms[i])]
  for step in range(MAX_DEPTH+1):
   if not front:break
   tail=[]
   for i,path in front:
    if i in seen:continue
    seen[i]=path
    for p,loc in edges.get(i,[]):
     if p not in seen:tail.append((p,path+[loc]))
   front=tail
  return seen
 def add_best(dst,donor,l,value):
  old=dst[donor].get(l)
  if old is None or (len(value['path']),value.get('row',0),str(value))<(len(old['path']),old.get('row',0),str(old)):dst[donor][l]=value
 def get_ancestral(rows,include_child=False):
  ans=collections.defaultdict(dict)
  for l,ns in rows.items():
   for i in ns:
    p,w,*_=morph[l][i-1]
    for word,role in [(p,'parent')]+([(w,'child')] if include_child else []):
     for donor,path in ancestors(l,word).items():add_best(ans,donor,l,{'row':i,'role':role,'path':path})
  return ans
 O={};H={};dcache={}
 for r in prev['ordinary']:
  for donor,ls in get_ancestral(r['language_rows']).items():
   if len(ls)<3:continue
   key=(donor,r['target_synset']);cur=O.setdefault(key,{'language_paths':{},'matching_relations':0});cur['matching_relations']+=1
   for l,v in ls.items():
    if l not in cur['language_paths'] or len(v['path'])<len(cur['language_paths'][l]['path']):cur['language_paths'][l]={**v,'derivative_synset':r['derivative_synset'],'english_pointer':r['english_pointer']}
 def direct(sy):
  if sy in dcache:return dcache[sy]
  dst=collections.defaultdict(dict)
  for l,ws in direct_words.get(sy,{}).items():
   for slot,w in enumerate(ws):
    for donor,path in ancestors(l,w).items():add_best(dst,donor,l,{'lexical_slot':slot,'path':path})
  dcache[sy]={d:ls for d,ls in dst.items() if len(ls)>=4};return dcache[sy]
 for r in prev['hybrid_broad']:
  sy=r['target_synset'];D=direct(sy)
  if not D:continue
  for donor,ls in get_ancestral(r['derivative_language_rows'],True).items():
   if donor not in D:continue
   direct_ls=D[donor];eligible={l:v for l,v in ls.items() if len(set(direct_ls)-{l})>=4}
   if not eligible:continue
   key=(donor,sy);cur=H.setdefault(key,{'direct_lexical_paths':direct_ls,'derivative_language_paths':{},'matching_relations':0});cur['matching_relations']+=1
   for l,v in eligible.items():
    if l not in cur['derivative_language_paths'] or len(v['path'])<len(cur['derivative_language_paths'][l]['path']):cur['derivative_language_paths'][l]={**v,'derivative_synset':r['derivative_synset'],'english_pointer':r['english_pointer']}
 def grouped(D):
  return [dict(donor_id=i,donor_language=terms[i][0],donor_form=terms[i][1],target_synset=s,**v,status='named_donor_discovery_only_not_confirmed_root') for (i,s),v in sorted(D.items())]
 res={'source_pins':ET,'r18_json_sha256':sha(HERE/'r18-public-screen.json'),'r18_private_targets_sha256':sha(HERE/'r18-target-lexemes-private.json'),'max_retrieval_depth':MAX_DEPTH,'summary':{'terms':len(terms),'directed_named_edges':sum(map(len,edges.values())),'looked_up_language_forms':len(needed),'found_language_forms':len(index),'ordinary_donor_target_ids':len(O),'hybrid_donor_target_ids':len(H),'intersection_ids':len(set(O)&set(H)),'union_ids':len(set(O)|set(H)),'ordinary_targets':len({s for i,s in O}),'hybrid_targets':len({s for i,s in H})},'ordinary':grouped(O),'hybrid':grouped(H)};pathlib.Path(out).write_text(json.dumps(res,ensure_ascii=False,sort_keys=True,separators=(',',':')));print(res['summary'],'seconds',round(time.monotonic()-start,3))
if __name__=='__main__':main(sys.argv[1])
