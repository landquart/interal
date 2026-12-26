"""Global reverse screen: discover from six local directed MorphyNet tables + lexical senses irrespective of any v5 witness class. No approval purely by cross-language WordNet."""
import sqlite3,json,zlib,collections,sys,pathlib,time,tarfile,xml.etree.ElementTree as ET
def run(db,root):
 root=pathlib.Path(root);d=sqlite3.connect(pathlib.Path(db).resolve().as_uri()+'?immutable=1&mode=ro',uri=True);d.execute('pragma temp_store=memory');t=time.perf_counter()
 sens={};ptrs=[]
 for sy,blob in d.execute("select synset,typed_pointers from rg_ss where src='PWN30' and typed_pointers is not null"):
  tt=json.loads(zlib.decompress(blob));words=tt['words_in_source_order'];sens[sy]=[w.replace('_',' ') for w in words]
  for k,off,po,ij in tt['pointers']:
   if k not in ('+','\\') or po not in ('n','v') or ij=='0000':continue
   ci,pi=int(ij[:2],16),int(ij[2:],16)
   if ci and pi and ci<=len(words):ptrs.append((sy,off+'-'+po,k,ci-1,pi-1))
 P=collections.defaultdict(set)
 for cs,ps,k,ci,pi in ptrs:
  if ps in sens and pi<len(sens[ps]):P[(cs,ps)].add((sens[cs][ci],sens[ps][pi],k))
 del ptrs
 M=dict(x.strip().split('\t') for x in open(root/'cili-map.tsv') if x.strip());de={s.get('id'):M.get(s.get('ili')) for s in ET.parse(tarfile.open(root/'odenet.txz').extractfile('odenet-1.4/deWordNet.xml')).iter('Synset')}
 G=collections.defaultdict(lambda:collections.defaultdict(list));stats={}
 for l,lang in [('en','eng'),('fr','fra'),('es','spa'),('it','ita'),('de','deu'),('ru','rus')]:
  wn=collections.defaultdict(set)
  for w,src,sy,p,nat in d.execute('select w,src,synset,pos,native_ref from rg_wn where l=?',(l,)):
   s=sy if src=='PWN30' or src.startswith('OMW14:') else de.get(sy) if src=='OdeNet14' else nat if src=='RuWordNet-ILI' else None
   if not s:continue
   if s not in sens and s.endswith('-a') and s[:-1]+'s' in sens:s=s[:-1]+'s'
   pn=p.lower();pn='a' if pn in ('s','j') else pn;wn[(w,pn)].add(s)
   # RuWordNet-ILI stores citation forms in uppercase; casefold is retrieval only and requires exact nonproper native article/POS.
   if l=='ru' and src=='RuWordNet-ILI' and w.isupper():
    lc=w.lower();po={'a':'adj','v':'verb','n':'noun','r':'adv'}.get(pn)
    if po and d.execute('select 1 from rg_article_ru where w=? and pos=? limit 1',(lc,po)).fetchone():wn[(lc,pn)].add(s)
  seen=n=0
  fp=root/'auxiliary/research13/morphynet'/lang/(lang+'.derivational.v1.tsv')
  for i,ln in enumerate(open(fp),1):
   v=ln.rstrip('\n').split('\t')
   if len(v)!=6:continue
   p,w,pp,cp,aff,side=v;seen+=1;pp=pp.lower();cp=cp.lower();cp='a' if cp in ('j','s') else cp
   if pp not in ('n','v') or not aff or side not in ('prefix','suffix') or p==w:continue
   for cs in wn.get((w,cp),()):
    for ps in wn.get((p,pp),()):
     for ew,ep,k in P.get((cs,ps),()):
      if l=='en' and (ew,ep)!=(w,p):continue
      G[(cs,ps,ew,ep,k)][l].append([p,w,pp,cp,aff,side,i]);n+=1
  stats[l]=(seen,n)
 out=[[*key,v] for key,v in G.items() if len(v)>=3];print(stats,'multi',len(out),'targets',len({r[1] for r in out}),'seconds',round(time.perf_counter()-t,3));return out
if __name__=='__main__':
 out=run(*sys.argv[1:3]);json.dump(out,open(sys.argv[3],'x'),ensure_ascii=False)
