"""POST-hoc benchmark only. No reference data is accessible to generate_associative_proposals.py.
Strict score: independent generated target + an exact documented national member of that family; pending future sense IDs aren't silently counted.
"""
import sqlite3,json,gzip,sys,pathlib,collections,unicodedata,hashlib
def normal(w):return unicodedata.normalize('NFC',w).lower().strip()
def evaluate(db,generated):
 c=sqlite3.connect(db);G=json.loads(gzip.decompress(pathlib.Path(generated).read_bytes()));refs={x[0]:x[1] for x in c.execute('select native_family,root from reference140_family')};assert len(refs)==140
 words=collections.defaultdict(set)
 for fid,l,w in c.execute("select distinct native_family,lang,word from reference140_member where source_role in ('representative','member')"):words[l,normal(w)].add(fid)
 gold=collections.defaultdict(set)
 for f,sc in c.execute("select r.native_family,p.proof_scope from d426_public_primary_record p join reference140_family r on r.source_id=p.family where p.evidence='supported'"):
  val=json.loads(sc);gold[f].update(s for s in val if len(s)==10 and s[:8].isdigit() and s[8]=='-')
 explicit={'manu':'05564590','ocul':'05311054','ped':'05563266','cardi':'05388805','dent':'05282746','derm':'05238282','corp':'05216365','neur':'05474346','pan':'07679356','carn':'05268112','pulmon':'05387544','ren':'05332802','arm':'04565375','sal':'07813107','radic':'13125117','ferr':'14642417','tempor':'00028270','son':'11480930','numer':'13582013','vest':'03419014'}
 for f,form in refs.items():
  if form in explicit:gold[f].add(explicit[form]+'-n')
 records=collections.defaultdict(lambda:{'all':None,'strict':None,'r22':None,'reverse':None});tgt=set()
 def accumulate(t,kind,ws,handle):
  tgt.add(t)
  for l,w in ws:
   for fid in words.get((l,normal(w)),()):
    d=records[fid];v=[kind,t,l,w,handle]
    if d['all'] is None:d['all']=v
    if t in gold[fid]:
     if d['strict'] is None:d['strict']=v
     if d[kind] is None:d[kind]=v
 for t,oid,lg,w,ev in G['named']:accumulate(t,'r22',ev,str(oid))
 for t,ss,w,tg,ci,pi in G['reverse']:accumulate(t,'reverse',[('en',w)],ss+':'+str(ci)+'>'+str(pi))
 out=[]
 for f,root in sorted(refs.items(),key=lambda x:x[1]):
  d=records[f];out.append(dict(family=f,root=root,gold_sources=sorted(gold[f]),witness_any=d['all'],strict=d['strict'],from_r22=d['r22'],from_reverse=d['reverse'],gold_target_present_in_pool=bool(gold[f]&tgt)))
 return out
if __name__=='__main__':
 rr=evaluate(sys.argv[1],sys.argv[2]);pathlib.Path(sys.argv[3]).write_text(json.dumps(rr,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print({k:sum(bool(r[k]) for r in rr) for k in ('gold_sources','witness_any','strict','from_r22','from_reverse','gold_target_present_in_pool')});print('strict:',','.join(r['root'] for r in rr if r['strict']))
