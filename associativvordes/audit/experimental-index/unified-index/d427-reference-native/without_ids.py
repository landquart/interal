"""Search every named family for cross-language sense-specific PWN pertainyms/derivations. Discovery does not certify a target. No IDS prerequisite."""
from pathlib import Path
import sqlite3,json,zlib,collections,re,time,sys,tarfile,xml.etree.ElementTree as ET
L=('en','de','fr','es','it','ru')
def run(db,folder):
 t=time.monotonic();c=sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma temp_store=memory')
 folder=Path(folder);ili=dict(x.strip().split('\t') for x in open(folder/'cili-map.tsv') if x.strip());xml=ET.parse(tarfile.open(folder/'odenet.txz').extractfile('odenet-1.4/deWordNet.xml'));de={x.get('id'):ili.get(x.get('ili')) for x in xml.iter('Synset')};del xml
 S=collections.defaultdict(set);maps=collections.defaultdict(set);source_ety={}
 for f,blob in c.execute("select id,refs from rg_family where source='wiktionary_non_proto_etymology'"):
  if not blob:continue
  for i,l,w,dl,dw,kind,typ,*_ in json.loads(zlib.decompress(blob)):
   if typ in ('bor','bor+','lbor','slbor','inh','inh+','der','der+','uder') and dw and not dw.startswith('*') and l in L:
    S[(l,w)].add((f,dl,dw))
 # Pointers carry an explicit source/target word index; an English synonym's pointer must not be attributed to other synonyms.
 links=collections.defaultdict(set);terms={}
 for sy,bb in c.execute("select synset,typed_pointers from rg_ss where src='PWN30' and typed_pointers is not null"):
  d=json.loads(zlib.decompress(bb));ws=d['words_in_source_order'];terms[sy]=ws
  for kind,off,pos,idx in d['pointers']:
   if kind not in ('+','\\') or pos not in ('n','v') or idx=='0000':continue
   a,b=int(idx[:2],16),int(idx[2:],16)
   if a and b and a<=len(ws):links[sy].add((ws[a-1].replace('_',' '),kind,off+'-'+pos,b-1))
 for l,w,src,sy,nat in c.execute('select l,w,src,synset,native_ref from rg_wn'):
  if (l,w) not in S:continue
  k=sy if src.startswith('OMW14:') or src=='PWN30' else de.get(sy) if src=='OdeNet14' else nat if src=='RuWordNet-ILI' else None
  if k and k not in links and k.endswith('-a') and k[:-1]+'s' in links:k=k[:-1]+'s'
  if k in links:maps[l,w].add(k)
 G=collections.defaultdict(lambda:collections.defaultdict(set))
 for (l,w),ss in maps.items():
  for sy in ss:
   for f,dl,dw in S[l,w]:G[(f,dl,dw,sy)][l].add(w)
 out=[];ct=collections.Counter()
 for (f,dl,dw,cs),lg in sorted(G.items()):
  if len(lg)<3:continue
  ct['three_shared_child_senses']+=1
  for enword,kind,ps,pi in sorted(links[cs]):
   if ps not in terms or len(terms[ps])<=pi:continue
   if not enword in lg.get('en',set()):continue # explicit English lexical pointer, not semantic pointer shared by synonyms
   if enword==terms[ps][pi] and cs==ps:continue
   enbase=terms[ps][pi].replace('_',' ')
   # Do not project the English morphology onto French/German/etc. Other languages have independent addresses, not verified derivations yet.
   out.append([f,dl,dw,cs,ps,kind,enword,enbase,{l:sorted(ws) for l,ws in lg.items()}])
 ct.update(dict(source_families=c.execute("select count(*) from rg_family where source='wiktionary_non_proto_etymology'").fetchone()[0],language_word_types=len(S),wordnet_mapped=len(maps),pointer_leads=len(out),elapsed=round(time.monotonic()-t,3)))
 print(dict(ct));return out
if __name__=='__main__':
 x=run(*sys.argv[1:3]);f=open(sys.argv[3],'x');json.dump(x,f,ensure_ascii=False)
