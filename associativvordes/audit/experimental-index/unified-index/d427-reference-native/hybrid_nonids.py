"""Independent hybrid screen: >=4 languages with direct target concept and common named donor; <=no requirement of three derivative languages.
Fifth-language derivative does not need a same-language primary: the etymological path can go through an earlier named derived base.
"""
import sqlite3,collections,json,zlib,pathlib,sys,tarfile,xml.etree.ElementTree as ET,csv,time,unicodedata,re
def nm(l,w):
 return unicodedata.normalize('NFC',''.join(x for x in unicodedata.normalize('NFD',w) if x!='\u0304')).lower() if l=='la' else unicodedata.normalize('NFC',w)
def run(db,folder,input_file):
 A=pathlib.Path(folder);d=sqlite3.connect(pathlib.Path(db).resolve().as_uri()+'?immutable=1&mode=ro',uri=True);d.execute('pragma temp_store=memory');t=time.monotonic();S=collections.defaultdict(set)
 for f,blob in d.execute("select id,refs from rg_family where source='wiktionary_non_proto_etymology'"):
  if not blob:continue
  for _,l,w,dl,dw,_,typ,*_ in json.loads(zlib.decompress(blob)):
   if typ in ('der','der+','inh','inh+','lbor','slbor','bor','bor+','uder') and dw and not dw.startswith('*') and dl and 'pro' not in dl:
    S[l,w].add((dl,nm(dl,dw),f))
 M=dict(x.strip().split('\t') for x in open(A/'cili-map.tsv') if x.strip())
 de={z.get('id'):M.get(z.get('ili')) for z in ET.parse(tarfile.open(A/'odenet.txz').extractfile('odenet-1.4/deWordNet.xml')).iter('Synset')}
 G=collections.defaultdict(lambda:collections.defaultdict(set));W=collections.defaultdict(set)
 for l,w,sy,ref,src,pos in d.execute("select l,w,synset,native_ref,src,pos from rg_wn"):
  dst=sy if src.startswith('OMW14:') or src=='PWN30' else ref if src=='RuWordNet-ILI' else de.get(sy) if src=='OdeNet14' else None
  if not dst:continue
  if src=='RuWordNet-ILI' and w.isupper() and (l,w.lower()) in S and d.execute('select 1 from rg_article_ru where w=? and pos=? limit 1',(w.lower(),'noun' if pos.lower()=='n' else 'verb')).fetchone():w=w.lower()
  if (l,w) in S:W[l,w].add(dst)
  if pos.lower() in ('n','v'):
   for dl,dw,f in S.get((l,w),()):G[dl,dw,dst][l].add((w,f))
 direct={k:v for k,v in G.items() if len(v)>=4};target=set(k[2] for k in direct)
 # Genuine, named WFL directed parent -> derivative in donor language; no generated suffix by heuristic.
 lemma={};edges=[]
 for line in open(A/'auxiliary/r20refs/WFL.sql'):
  m=re.match(r'INSERT INTO `(lemmario|wfr_rel)` VALUES \((.*)\);$',line)
  if m:
   for ar in m[2].split('),('):
    a=next(csv.reader([ar],delimiter=',',quotechar="'",escapechar='\\'))
    if m[1]=='lemmario' and len(a)==10 and a[-1]=='B':lemma[a[0]]=nm('la',a[6])
    if m[1]=='wfr_rel' and len(a)==6:edges.append((a[0],a[2],a[3]))
 rev=collections.defaultdict(list)
 for a,b,r in edges:
  if a in lemma and b in lemma and lemma[a]!=lemma[b]:rev[lemma[b]].append((lemma[a],a,b,r))
 out=[];seen=set()
 sswords={};loops=[]
 for sy,blob in d.execute("select synset,typed_pointers from rg_ss where src='PWN30' and typed_pointers is not null"):
  o=json.loads(zlib.decompress(blob));sswords[sy]=[w.replace('_',' ') for w in o['words_in_source_order']]
  for kind,ofs,pos,idx in o['pointers']:
   ps=ofs+'-'+pos
   if ps in target and kind in ('+','\\\\') and idx!='0000':loops.append((sy,ps,kind,int(idx[:2],16)-1,int(idx[2:],16)-1))
 lin=collections.defaultdict(set)
 for sy,ps,kind,i,j in loops:
  if i>=0 and j>=0 and i<len(sswords[sy]) and j<len(sswords.get(ps,[])):lin[sy].add((ps,kind,sswords[sy][i],sswords[ps][j]))
 allh=collections.defaultdict(lambda:collections.defaultdict(set))
 for (l,w),sss in W.items():
  for sy in sss:
   for ps,kind,ew,ep in lin.get(sy,()):
    if l=='en' and w!=ew:continue
    for dl,dw,f in S[l,w]:allh[f,dl,dw,sy,ps,kind,ew,ep][l].add(w)
 for (f,dl,dw,cs,ps,kind,ew,ep),nats in allh.items():
  if ps not in target:continue
  opts=[(dl,nm(dl,dw),'exact_named_donor')];opts.extend(('la',p,'WFL:'+a+':'+b+':'+r) for p,a,b,r in rev.get(nm(dl,dw),()) if dl in ('la','la-med','la-lat'))
  for lang,p,route in opts:
   direct_langs=direct.get((lang,p,ps),{})
   eligible={l:sorted(words) for l,words in nats.items() if len(set(direct_langs)-{l})>=4}
   if not eligible:continue
   k=(lang,p,ps,f,cs,ew,ep,route)
   if k in seen:continue
   seen.add(k);out.append([*k,{l:sorted(v) for l,v in direct_langs.items()},eligible])
 print('four_direct',len(direct),'five_separate_matches',len(out),'candidate_donor_targets',len({tuple(x[:3]) for x in out}),'seconds',round(time.monotonic()-t,3));return out
if __name__=='__main__':json.dump(run(*sys.argv[1:4]),open(sys.argv[4],'x'),ensure_ascii=False)
