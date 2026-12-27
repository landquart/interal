"""Find semantic derivative leads without requiring a free control-language base word. Discover ancestry only from the derivative; no PWN relation is evidence of etymology by itself."""
import collections,functools,json,sys,pathlib,sqlite3,time,hashlib,gzip
from r22_bound_dictionary import load_lexical,HERE,LANG
from r19_named_donor_screen import norm,ET,whole
from r18_public_native_screen import sha
def run(full=False):
 start=time.monotonic();words,P,W=load_lexical();rq=json.load(open(HERE/'r19-named-donors.json'));targets={a['target_synset'] for k in ('ordinary','hybrid') for a in rq[k]};controls={'05311054-n','09426788-n','15167027-n','05562249-n','02374451-n','02121620-n','08524735-n'}
 targets|=controls
 if full:targets={ts for cs,ts in P.keys()}
 # All lexical pertainym/derivation pointers whose source is a national derivative candidate.
 # Here target is not required to be a national free lexical base in that family.
 ptr={k:v for k,v in P.items() if k[1] in targets};derivsyn={k[0] for k in ptr}; bysyn=collections.defaultdict(lambda:collections.defaultdict(set))
 for l,glm in W.items():
  for (w,pn),ss in glm.items():
   for s in ss&derivsyn:bysyn[s][l].add(w)
 del W;print('senses',len(ptr),'child forms',sum(len(ws) for mp in bysyn.values() for ws in mp.values()),flush=True)
 needed={(l,norm(l,w)) for mp in bysyn.values() for l,ws in mp.items() for w in ws if whole(l,w)}
 for n,h in ET.items():assert sha(HERE/n)==h
 terms={};lookup=collections.defaultdict(list)
 for raw in open(HERE/'etymdb_values.csv'):
  row=raw.rstrip('\n').split('\t',4)
  if len(row)<4:continue
  try:i=int(row[0])
  except ValueError:continue
  _,l,ety,w=row[:4];terms[i]=l,w;key=l,norm(l,w)
  if key in needed:lookup[key].append(i)
 multi={}
 for raw in open(HERE/'etymdb_links_index.csv'):
  a=raw.split('\t');k=int(a[0]);ns=[]
  for t in a[1:]:
   try:n=int(t)
   except ValueError:continue
   if n in terms and whole(*terms[n]):ns.append(n)
  if len(set(ns))==1:multi[k]=ns[0]
 E=collections.defaultdict(list)
 for line,raw in enumerate(open(HERE/'etymdb_links_info.csv'),1):
  typ,c,p=raw.strip().split('\t');c,p=int(c),int(p)
  if typ not in ('bor','inh','der','der(p)','der(s)','cmpd+bor'):continue
  if p<0:p=multi.get(p,0)
  if c in terms and p in terms and p!=c and whole(*terms[p]):E[c].append((p,line))
 @functools.lru_cache(None)
 def anc(l,w):
  ans={};q=[(i,[]) for i in lookup.get((l,norm(l,w)),[]) if whole(*terms[i])]
  for _ in range(5): # retrieval only, not a linguistic maximum
   nxt=[]
   for n,path in q:
    if n in ans:continue
    ans[n]=path
    for p,line in E.get(n,[]):
     if p not in ans:nxt.append((p,path+[line]))
   q=nxt
  return ans
 donor=collections.defaultdict(dict)
 for (cs,ts),pointers in ptr.items():
  for l,ws in bysyn.get(cs,{}).items():
   for slot,w in enumerate(sorted(ws)):
    if not whole(l,w):continue
    for ci,pi,rel in pointers:
     if l=='en' and words[cs][ci]!=w:continue
     for origin,path in anc(l,w).items():
      key=ts,origin;v=(len(path),cs,slot,ci,pi,rel)
      if l not in donor[key] or v<donor[key][l][0]:donor[key][l]=[v,{'child_synset':cs,'national_slot':slot,'source_form_term_ids':lookup.get((l,norm(l,w)),[]),'pointer':[ci,pi,rel],'etym_edges':path}]
 # No human admission. Retain all common-exact-ID 3+ hits; separately preserve control examples even if graph coverage sparse.
 rows=[]
 for (ts,i),langs in sorted(donor.items()):
  if len(langs)<3:continue
  ol,ow=terms[i];rows.append({'target':ts,'origin_id':i,'origin_language':ol,'origin_form':ow,'checked_l':{l:v for l,(_,v) in sorted(langs.items())},'status':'discovery_only_no_family_or_chain_admission'})
 controlsout={}
 for ts in sorted(controls):
  controlsout[ts]=[{'donor':r['origin_form'],'donor_lang':r['origin_language'],'l':list(r['checked_l'])} for r in rows if r['target']==ts]
 # Exact, repeatable spelling+source ID values; full private source words not published.
 out={'tested_target_count':len(targets),'source_pointer_count':len(ptr),'named_common_origin_rows':len(rows),'control_screens':controlsout,'rows':rows,'retrieval_depth':4,'required_evidence_languages_for_this_output':3,'warning':'3-common-source discovery is not the 3-incomplete-primary rule. Not exhaustive globally. Current word-sense and national form need review.'}
 path=HERE/('r22-bound-full.json' if full else 'r22-bound-leads.json');path.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':')));print('rows',len(rows),'control eye',controlsout['05311054-n'],'elapsed',round(time.monotonic()-start,1),flush=True)
if __name__=='__main__':run('--all' in sys.argv[1:])
