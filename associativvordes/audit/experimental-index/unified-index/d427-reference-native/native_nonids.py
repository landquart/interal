"""Direct local N->A derivation + independently identified local N and A synsets, from named family screen. No English lexical edge transferred as proof of a foreign sense."""
from pathlib import Path
import json,sqlite3,time,csv,tarfile,xml.etree.ElementTree as ET,collections,hashlib,zlib,sys
def run(db,data,inputs):
 start=time.perf_counter();C=sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);C.execute('pragma temp_store=memory');A=Path(data)
 G=collections.defaultdict(set);candidates=collections.defaultdict(lambda:collections.defaultdict(set))
 for f,dl,dw,cs,ps,kind,enw,enbase,lang in json.load(open(inputs)):
  if kind!='\\' or not ps.endswith('-n') or enbase==enw:continue
  for l,words in lang.items():
   for w in words:G[(l,w)].add((f,dl,dw,cs,ps,enw,enbase))
 roots=collections.defaultdict(set);phr=collections.defaultdict(set);ili=dict(x.strip().split('\t') for x in open(A/'cili-map.tsv') if x.strip());de={s.get('id'):ili.get(s.get('ili')) for s in ET.parse(tarfile.open(A/'odenet.txz').extractfile('odenet-1.4/deWordNet.xml')).iter('Synset')}
 def maps(src,s,n):return s if src.startswith('OMW14:') or src=='PWN30' else n if src=='RuWordNet-ILI' else de.get(s) if src=='OdeNet14' else None
 need={k[4] for a in G.values() for k in a}
 for l,w,src,s,n in C.execute('select l,w,src,synset,native_ref from rg_wn'):
  k=maps(src,s,n)
  if k in need:roots[(l,w)].add(k)
  if (l,w) in G and k:phr[(l,w)].add(k)
 path=A/'auxiliary/research13/morphynet';counts=collections.Counter()
 for folder,l in [('eng','en'),('deu','de'),('fra','fr'),('spa','es'),('ita','it'),('rus','ru')]:
  z=path/folder/(folder+'.derivational.v1.tsv')
  for i,ln in enumerate(open(z),1):
   row=ln.rstrip('\n').split('\t')
   if len(row)!=6:continue
   pa,ch,pp,cp,af,side=row
   # Source tags, not spelling: adjective genuinely formed from noun.
   if pp!='N' or cp not in ('A','J') or side!='suffix' or not af or (l,ch) not in G or (l,pa) not in roots:continue
   for f,dl,dw,cs,ps,enw,enbase in G[l,ch]:
    if ps not in roots[l,pa] or cs not in phr[l,ch] or (l=='en' and (ch,pa)!=(enw,enbase)):continue
    candidates[(cs,ps,enw,enbase)][l].add((pa,ch,af,i,f))
 counts['screened_distinct_native_sense_pairs']=len(candidates)
 out=[]
 for key,langs in candidates.items():
  if 'en' not in langs or len(langs)<3:continue
  counts['direct_morph_in_three_plus']=counts.get('direct_morph_in_three_plus',0)+1
  out.append([*key,{l:sorted(v) for l,v in langs.items()}])
 print(dict(counts),'seconds',round(time.perf_counter()-start,3));return out
if __name__=='__main__':
 z=run(*sys.argv[1:4]);json.dump(z,open(sys.argv[4],'x'),ensure_ascii=False)
