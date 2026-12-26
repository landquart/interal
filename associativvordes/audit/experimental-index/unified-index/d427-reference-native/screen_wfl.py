"""Intersect pinned IDS-target donor hypotheses with published WFL noun→suffix→adjective relations and exact named descendant records."""
import sqlite3,json,csv,collections,re,zlib,sys,pathlib,time,unicodedata
def nm(w):return ''.join(a for a in unicodedata.normalize('NFD',w.lower()) if a!='\u0304')
def run(db,leadpath,wfl):
 t=time.monotonic();leads=json.load(open(leadpath));K=collections.defaultdict(set)
 for f,l,w,i,tar,*_ in leads:
  if l=='la':K[(w,i,tar)].add(f)
 c=sqlite3.connect(pathlib.Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);anc=collections.defaultdict(lambda:collections.defaultdict(set))
 for fid,b in c.execute("select id,refs from rg_family where source='wiktionary_non_proto_etymology'"):
  if b:
   for i,l,w,dl,dw,kind,typ,*_ in json.loads(zlib.decompress(b)):
    if dl in ('la','la-med','la-lat') and typ in ('der','der+','inh','inh+','lbor','bor','bor+','slbor'):anc[nm(dw)][l].add((w,fid))
 lemma={};rules={};edges=[]
 for line in open(wfl):
  m=re.match(r'INSERT INTO `(lemmario|wfr|wfr_rel)` VALUES \((.*)\);$',line)
  if not m:continue
  kind=m[1]
  for x in m[2].split('),('):
   r=next(csv.reader([x],delimiter=',',quotechar="'",escapechar='\\'))
   if kind=='lemmario' and len(r)==10 and r[9]=='B' and r[7] in ('NOUN','ADJ'):lemma[r[0]]=(nm(r[6]),r[7])
   if kind=='wfr' and len(r)==9 and r[:2]==['N-To-A','Derivation_Suffix']:rules[r[2]]=r[6]
   if kind=='wfr_rel' and len(r)==6 and r[3] in rules:edges.append((r[0],r[2],r[3]))
 byp=collections.defaultdict(list)
 for a,b,rule in edges:
  if a in lemma and b in lemma and lemma[a][1]=='NOUN' and lemma[b][1]=='ADJ':byp[lemma[a][0]].append((a,b,lemma[b][0],rule,rules[rule]))
 out=[]
 for (p,i,target),orig in sorted(K.items()):
  for a,b,w,rule,suf in byp[p]:
   hit=anc.get(w,{})
   if hit:out.append(dict(donor=p,concept=i,target=target,parents=sorted(orig),wfl=[a,b,rule,suf],child=w,langs={l:sorted(v) for l,v in sorted(hit.items())}))
 print('input',len(K),'with_named_modern_WFL_path',len(out),'three_or_more',sum(len(x['langs'])>=3 for x in out),'t',round(time.monotonic()-t,3))
 return out
if __name__=='__main__':
 r=run(*sys.argv[1:4])
 with open(sys.argv[4],'x') as f:json.dump(r,f,ensure_ascii=False)
